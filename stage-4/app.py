"""
PMO web application: browse, edit and reason over the plant knowledge graph.

Pages
  /                      dashboard: plant tree, open alarms, reasoning status
  /equipment/<name>      equipment detail (asserted and inferred facts)
  /instrument/<name>     instrument detail, readings and Wikidata enrichment
  /alarms, /loops        alarm list (acknowledge, delete) and control loops
  /manufacturers         manufacturers enriched live from Wikidata (federation)
  /sparql                read-only SPARQL console with CSV, JSON and XML downloads
  /new/...               forms to create equipment, sensors, readings, maintenance

Every create, update and delete:
  1. is checked against the SHACL shapes first (nothing is written if it fails),
  2. is sent to Fuseki as a single SPARQL Update request (atomic),
  3. triggers a background rebuild of the inferred graph with HermiT.

Run (Fuseki running and loaded):  flask --app app run
"""

import re
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from flask import Flask, Response, abort, flash, jsonify, redirect, render_template, request, url_for
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD

import store

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "stage-3"))
from materialise_inferences import infer  # noqa: E402

PMO = Namespace("https://kpsprojects.github.io/cmm304-pmo/pmo#")
TEP = Namespace("https://kpsprojects.github.io/cmm304-pmo/tep#")
SOSA = Namespace("http://www.w3.org/ns/sosa/")
QUDT = Namespace("http://qudt.org/schema/qudt/")
WIKIDATA = "https://query.wikidata.org/sparql"
SHAPES = Graph().parse(ROOT / "stage-2" / "shapes.ttl")
ONTOLOGY_FILES = Graph()
for _f in ("pmo.ttl", "alignments.ttl"):
    ONTOLOGY_FILES.parse(ROOT / "stage-2" / _f)

EQUIPMENT_CLASSES = ["Reactor", "Separator", "Stripper", "HeatExchanger", "Condenser", "Compressor",
                     "RotatingEquipment", "ProcessVessel", "Equipment"]
PROPERTY_CLASSES = ["Temperature", "Pressure", "Flow", "Level", "Composition", "ObservableProperty"]
MAINTENANCE_CLASSES = ["Inspection", "Calibration", "Repair"]
INFERRED_BADGES = ["EquipmentWithHighPriorityAlarm", "MonitoredEquipment", "CompleteControlLoop", "TemperatureLoop",
                   "HighPriorityAlarm", "HighTemperatureReading", "TemperatureSensor", "PressureSensor",
                   "FlowSensor", "LevelSensor", "Analyser"]
def is_update(text):
    """True when the text is a SPARQL Update rather than a query. The console sends queries
    to Fuseki's query-only endpoint, which cannot run updates anyway; this check just gives
    a clear message instead of a parser error."""
    from rdflib.plugins.sparql.parser import parseQuery, parseUpdate
    try:
        parseQuery(text)
        return False
    except Exception:
        pass
    try:
        parseUpdate(text)
        return True
    except Exception:
        return False

app = Flask(__name__)
app.secret_key = "pmo-coursework"  # only used to sign flash messages


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def name(iri):
    return str(iri).split("#")[-1]


def tep(local):
    if not re.fullmatch(r"[A-Za-z0-9_]+", local or ""):
        abort(404)
    return TEP[local]


def slug(text):
    """'Reactor 1 vibration sensor' becomes 'Reactor1VibrationSensor'."""
    words = re.findall(r"[A-Za-z0-9]+", text)
    return "".join(w[:1].upper() + w[1:] for w in words) or "Item"


def new_iri(text):
    base = slug(text)
    candidate = TEP[base]
    while store.ask(f"ASK {{ {candidate.n3()} ?p ?o }}"):
        candidate = TEP[f"{base}{uuid.uuid4().hex[:4]}"]
    return candidate


def triples_block(graph):
    """Turn an rdflib graph into safely escaped N-Triples for an update (no string pasting)."""
    return "\n".join(f"{s.n3()} {p.n3()} {o.n3()} ." for s, p, o in graph)


def label_of(iri):
    rows = store.select(f"SELECT ?l WHERE {{ {URIRef(iri).n3()} rdfs:label ?l }} LIMIT 1")
    return rows[0]["l"] if rows else name(iri)


def options(cls_query):
    return store.select(cls_query)


def badges(iri):
    """Class memberships held only in the inferred graph."""
    rows = store.select(f"""
        SELECT ?t WHERE {{ GRAPH <{store.INFERRED}> {{ {URIRef(iri).n3()} a ?t }}
                           FILTER(STRSTARTS(STR(?t), STR(pmo:))) }}""")
    found = {name(r["t"]) for r in rows}
    return [b for b in INFERRED_BADGES if b in found]


def check(additions, removals=None, focus=None):
    """SHACL check of a change before it is written. Returns violation messages (empty means OK)."""
    data = store.get_graph(store.DATA)
    for triple in removals or []:
        data.remove(triple)
    for triple in additions:
        data.add(triple)
    nodes = [str(n) for n in (focus or set(additions.subjects()))]
    conforms, report, _ = validate(data, shacl_graph=SHAPES, ont_graph=ONTOLOGY_FILES, inference="rdfs",
                                   advanced=True, allow_warnings=True, focus_nodes=nodes)
    sh = Namespace("http://www.w3.org/ns/shacl#")
    messages = []
    for result in report.subjects(RDF.type, sh.ValidationResult):
        if report.value(result, sh.resultSeverity) == sh.Violation:
            messages.append(str(report.value(result, sh.resultMessage)))
    return sorted(set(messages))


def sparkline(values, width=600, height=80):
    """Points for a simple SVG line chart of recent readings."""
    if len(values) < 2:
        return ""
    low, high = min(values), max(values)
    span = (high - low) or 1
    step = width / (len(values) - 1)
    return " ".join(f"{i * step:.1f},{height - (v - low) / span * (height - 8) - 4:.1f}" for i, v in enumerate(values))


def write(statement, success):
    try:
        store.update(statement)
    except Exception as error:
        flash(f"Fuseki rejected the update: {error}", "error")
        return False
    flash(success, "ok")
    reasoning.start()
    return True


# ---------------------------------------------------------------------------
# Reasoning in the background
# ---------------------------------------------------------------------------

class Reasoning:
    """Rebuilds the inferred named graph with HermiT after each edit, without blocking pages."""

    def __init__(self):
        self.lock = threading.Lock()
        self.running = False
        self.pending = False
        self.last = None

    def start(self):
        with self.lock:
            if self.running:
                self.pending = True
                return
            self.running = True
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            started = time.time()
            try:
                asserted = store.get_graph(store.ONTOLOGY) + store.get_graph(store.DATA)
                inferred = infer(asserted)
                store.put_graph(store.INFERRED, inferred)
                self.last = {"ok": True, "triples": len(inferred), "seconds": round(time.time() - started, 1),
                             "at": datetime.now().strftime("%H:%M:%S")}
            except Exception as error:
                self.last = {"ok": False, "error": f"{type(error).__name__}: {error}",
                             "at": datetime.now().strftime("%H:%M:%S")}
            with self.lock:
                if not self.pending:
                    self.running = False
                    return
                self.pending = False


reasoning = Reasoning()


@app.context_processor
def shared():
    def words(local):
        return re.sub(r"(?<!^)(?=[A-Z])", " ", local).capitalize()
    return {"reasoning": reasoning, "name": name, "words": words}


@app.route("/reasoning/status")
def reasoning_status():
    return jsonify({"running": reasoning.running, "last": reasoning.last})


@app.post("/reasoning/rebuild")
def reasoning_rebuild():
    reasoning.start()
    flash("Reasoner started. Inferred facts refresh in about 15 seconds.", "ok")
    return redirect(request.referrer or url_for("dashboard"))


# ---------------------------------------------------------------------------
# Read pages
# ---------------------------------------------------------------------------

@app.route("/")
def dashboard():
    if not store.available():
        return render_template("offline.html", fuseki=store.FUSEKI, reachable=False)
    if not store.has_data():
        return render_template("offline.html", fuseki=store.FUSEKI, reachable=True)
    counts = store.select("""
        SELECT (COUNT(DISTINCT ?e) AS ?equipment) (COUNT(DISTINCT ?s) AS ?sensors)
               (COUNT(DISTINCT ?o) AS ?readings) (COUNT(DISTINCT ?a) AS ?alarms)
        WHERE { { ?e a/rdfs:subClassOf* pmo:Equipment } UNION { ?s a/rdfs:subClassOf* pmo:Sensor } UNION
                { ?o a pmo:Observation } UNION { ?a a pmo:Alarm } }""")[0]
    tree = store.select(f"""
        SELECT ?area ?areaLabel ?e ?eLabel ?parent ?highAlarm ?monitored
        WHERE {{
            ?area a pmo:ProcessArea ; rdfs:label ?areaLabel .
            ?e a/rdfs:subClassOf* pmo:Equipment ; rdfs:label ?eLabel ; pmo:isPartOf ?area .
            GRAPH <{store.DATA}> {{ ?e pmo:isPartOf ?parent }}
            OPTIONAL {{ GRAPH <{store.INFERRED}> {{ ?e a ?c FILTER(?c = pmo:EquipmentWithHighPriorityAlarm) }} }}
            OPTIONAL {{ GRAPH <{store.INFERRED}> {{ ?e a ?m FILTER(?m = pmo:MonitoredEquipment) }} }}
            BIND (BOUND(?c) AS ?highAlarm) BIND (BOUND(?m) AS ?monitored)
        }} ORDER BY ?areaLabel ?eLabel""")
    areas = {}
    for row in tree:
        areas.setdefault(row["areaLabel"], []).append(row)
    alarms = store.select("""
        SELECT ?a ?label ?time ?priority ?e ?eLabel WHERE {
            ?a a pmo:Alarm ; rdfs:label ?label ; pmo:raisedAt ?time ; pmo:hasPriority/rdfs:label ?priority ;
               pmo:raisedOn ?e . ?e rdfs:label ?eLabel .
            FILTER NOT EXISTS { ?a pmo:isAcknowledged true }
        } ORDER BY DESC(?time)""")
    return render_template("dashboard.html", counts=counts, areas=areas, alarms=alarms)


@app.route("/equipment/<local>")
def equipment(local):
    e = tep(local)
    if not store.ask(f"ASK {{ {e.n3()} a/rdfs:subClassOf* pmo:Equipment }}"):
        abort(404)
    info = store.select(f"""
        SELECT ?label ?type ?typeLabel WHERE {{
            {e.n3()} rdfs:label ?label .
            GRAPH <{store.DATA}> {{ {e.n3()} a ?type }} ?type rdfs:label ?typeLabel .
        }}""")
    part_of = store.select(f"""
        SELECT ?p ?label ?asserted WHERE {{ {e.n3()} pmo:isPartOf ?p . ?p rdfs:label ?label .
            OPTIONAL {{ GRAPH <{store.DATA}> {{ {e.n3()} pmo:isPartOf ?p }} BIND (true AS ?d) }}
            BIND (BOUND(?d) AS ?asserted) }}""")
    sensors = store.select(f"""
        SELECT ?s ?label ?property ?tagName ?unit (MAX(?t) AS ?latest) WHERE {{
            {e.n3()} pmo:hasInstrument ?s . ?s a/rdfs:subClassOf* pmo:Sensor ; rdfs:label ?label ;
               pmo:observes/rdfs:label ?property ; pmo:hasTag ?tag .
            ?tag pmo:hasTagName ?tagName ; pmo:hasUnit/rdfs:label ?unit .
            OPTIONAL {{ ?o sosa:madeBySensor ?s ; sosa:resultTime ?t }}
        }} GROUP BY ?s ?label ?property ?tagName ?unit ORDER BY ?label""")
    sensors = [row for row in sensors if row.get("s")]  # an aggregate with no matches returns one empty row
    for row in sensors:
        if row.get("latest"):
            value = store.select(f"""SELECT ?v WHERE {{ ?o sosa:madeBySensor <{row['s']}> ;
                sosa:resultTime "{row['latest']}"^^xsd:dateTime ; sosa:hasSimpleResult ?v }} LIMIT 1""")
            row["value"] = value[0]["v"] if value else ""
    actuators = store.select(f"""SELECT ?a ?label WHERE {{ ?a pmo:actsOn {e.n3()} ; rdfs:label ?label }}""")
    connected = store.select(f"""
        SELECT ?c ?label ?asserted WHERE {{ {e.n3()} pmo:isConnectedTo ?c . ?c rdfs:label ?label .
            OPTIONAL {{ GRAPH <{store.DATA}> {{ {e.n3()} pmo:isConnectedTo ?c }} BIND (true AS ?d) }}
            BIND (BOUND(?d) AS ?asserted) }}""")
    alarms = store.select(f"""
        SELECT ?a ?label ?time ?priority ?ack WHERE {{ {e.n3()} pmo:hasAlarm ?a . ?a rdfs:label ?label ;
            pmo:raisedAt ?time ; pmo:hasPriority/rdfs:label ?priority .
            OPTIONAL {{ ?a pmo:isAcknowledged ?ack }} }} ORDER BY DESC(?time)""")
    maintenance = store.select(f"""
        SELECT ?m ?label ?at WHERE {{ ?m pmo:performedOn ?x ; rdfs:label ?label ; pmo:performedAt ?at .
            FILTER (?x = {e.n3()} || EXISTS {{ {e.n3()} pmo:hasInstrument ?x }} || EXISTS {{ ?x pmo:actsOn {e.n3()} }})
        }} ORDER BY DESC(?at)""")
    described = store.graph_query(f"DESCRIBE {e.n3()}")
    described.bind("pmo", PMO)
    described.bind("tep", TEP)
    return render_template("equipment.html", local=local, iri=str(e), info=info, part_of=part_of, sensors=sensors,
                           actuators=actuators, connected=connected, alarms=alarms, maintenance=maintenance,
                           badges=badges(e), turtle=described.serialize(format="turtle"))


def wikidata_details(articles):
    """Federated query: local manufacturers joined with Wikidata through their Wikipedia article.
    Headquarters is Wikidata P159 (headquarters location); its country is P17 of that place,
    not P17 of the company. VALUES keeps the remote call to only these articles."""
    if not articles:
        return {}
    values = " ".join(URIRef(a).n3() for a in articles)
    try:
        rows = store.select(f"""
            PREFIX schema: <http://schema.org/>
            PREFIX wdt: <http://www.wikidata.org/prop/direct/>
            SELECT ?article ?item ?headquarters ?country ?founded ?website WHERE {{
                {{ ?m a pmo:Manufacturer ; rdfs:seeAlso ?article . VALUES ?article {{ {values} }} }}
                # The remote call is wrapped in a sub-query so Jena sends it once, as written,
                # rather than pushing each local ?article into it (which clashes with VALUES).
                OPTIONAL {{ {{ SELECT ?article ?item ?headquarters ?country ?founded ?website WHERE {{
                    SERVICE SILENT <{WIKIDATA}> {{
                        VALUES ?article {{ {values} }}
                        ?article schema:about ?item .
                        OPTIONAL {{ ?item wdt:P159 ?hq . ?hq rdfs:label ?headquarters FILTER(LANG(?headquarters) = "en")
                                   OPTIONAL {{ ?hq wdt:P17 ?c . ?c rdfs:label ?country FILTER(LANG(?country) = "en") }} }}
                        OPTIONAL {{ ?item wdt:P571 ?founded }}
                        OPTIONAL {{ ?item wdt:P856 ?website }}
                    }}
                }} }} }}
            }}""")
    except Exception:
        return {}
    details = {}
    for row in rows:
        entry = details.setdefault(row["article"], {"item": row.get("item"), "headquarters": row.get("headquarters"),
                                                    "country": row.get("country"),
                                                    "founded": (row.get("founded") or "")[:4],
                                                    "website": row.get("website")})
        entry["country"] = entry["country"] or row.get("country")
        entry["headquarters"] = entry["headquarters"] or row.get("headquarters")
    return details


@app.route("/instrument/<local>")
def instrument(local):
    i = tep(local)
    if not store.ask(f"ASK {{ {i.n3()} a/rdfs:subClassOf* pmo:Instrument }}"):
        abort(404)
    info = store.select(f"""
        SELECT ?label ?type ?typeLabel ?equipment ?equipmentLabel ?property ?tagName ?unit
               ?m ?manufacturer ?article WHERE {{
            {i.n3()} rdfs:label ?label .
            GRAPH <{store.DATA}> {{ {i.n3()} a ?type }} ?type rdfs:label ?typeLabel .
            OPTIONAL {{ {i.n3()} pmo:isAttachedTo|pmo:actsOn ?equipment . ?equipment rdfs:label ?equipmentLabel }}
            OPTIONAL {{ {i.n3()} pmo:observes/rdfs:label ?property }}
            OPTIONAL {{ {i.n3()} pmo:hasTag ?tag . ?tag pmo:hasTagName ?tagName ; pmo:hasUnit/rdfs:label ?unit }}
            OPTIONAL {{ GRAPH <{store.DATA}> {{ {i.n3()} pmo:manufacturedBy ?m }}
                       ?m rdfs:label ?manufacturer ; rdfs:seeAlso ?article }}
        }} LIMIT 1""")
    if not info:
        abort(404)
    info = info[0]
    readings = store.select(f"""
        SELECT ?t ?v ?high WHERE {{ ?o sosa:madeBySensor {i.n3()} ; sosa:resultTime ?t ; sosa:hasSimpleResult ?v .
            OPTIONAL {{ GRAPH <{store.INFERRED}> {{ ?o a ?h FILTER(?h = pmo:HighTemperatureReading) }} }}
            BIND (BOUND(?h) AS ?high) }}
        ORDER BY DESC(?t) LIMIT 40""")
    readings.reverse()
    spark = sparkline([float(r["v"]) for r in readings])
    limits = store.select(f"""
        SELECT ?type ?value WHERE {{ {i.n3()} pmo:hasTag/pmo:hasAlarmLimit ?l .
            ?l pmo:hasLimitType/rdfs:label ?type ; pmo:limitValue ?value }} ORDER BY DESC(?value)""")
    loops = store.select(f"""
        SELECT ?l ?label ?complete WHERE {{ ?l pmo:loopSensor|pmo:loopActuator|pmo:loopController {i.n3()} ;
            rdfs:label ?label .
            OPTIONAL {{ GRAPH <{store.INFERRED}> {{ ?l a ?k FILTER(?k = pmo:CompleteControlLoop) }} }}
            BIND (BOUND(?k) AS ?complete) }}""")
    wiki = wikidata_details([info["article"]]).get(info.get("article")) if info.get("article") else None
    return render_template("instrument.html", local=local, iri=str(i), info=info, readings=readings, limits=limits,
                           loops=loops, badges=badges(i), wiki=wiki, spark=spark,
                           is_sensor=store.ask(f"ASK {{ {i.n3()} a/rdfs:subClassOf* pmo:Sensor }}"))


@app.route("/alarms")
def alarms():
    priority = request.args.get("priority", "")
    status = request.args.get("status", "")
    filters = ""
    if priority in ("HighPriority", "MediumPriority", "LowPriority"):
        filters += f"FILTER (?p = pmo:{priority})\n"
    if status == "open":
        filters += "FILTER NOT EXISTS { ?a pmo:isAcknowledged true }\n"
    rows = store.select(f"""
        SELECT ?a ?label ?time ?priority ?e ?eLabel ?ack ?fault WHERE {{
            ?a a pmo:Alarm ; rdfs:label ?label ; pmo:raisedAt ?time ; pmo:hasPriority ?p ; pmo:raisedOn ?e .
            ?p rdfs:label ?priority . ?e rdfs:label ?eLabel .
            OPTIONAL {{ ?a pmo:isAcknowledged ?ack }}
            OPTIONAL {{ ?a pmo:associatedWithFault/rdfs:label ?fault }}
            {filters}
        }} ORDER BY DESC(?time)""")
    return render_template("alarms.html", alarms=rows, priority=priority, status=status)


@app.route("/loops")
def loops():
    rows = store.select(f"""
        SELECT ?l ?label ?setpoint ?sensor ?controller ?actuator ?complete WHERE {{
            ?l a pmo:ControlLoop ; rdfs:label ?label .
            OPTIONAL {{ GRAPH <{store.INFERRED}> {{ ?l a ?k FILTER(?k = pmo:CompleteControlLoop) }} }}
            BIND (BOUND(?k) AS ?complete)
            OPTIONAL {{ ?l pmo:hasSetpoint ?setpoint }}
            OPTIONAL {{ ?l pmo:loopSensor/rdfs:label ?sensor }}
            OPTIONAL {{ ?l pmo:loopController/rdfs:label ?controller }}
            OPTIONAL {{ ?l pmo:loopActuator/rdfs:label ?actuator }}
        }} ORDER BY ?label""")
    return render_template("loops.html", loops=rows)


@app.route("/manufacturers")
def manufacturers():
    rows = store.select("""
        SELECT ?m ?label ?article (COUNT(DISTINCT ?i) AS ?instruments) WHERE {
            ?m a pmo:Manufacturer ; rdfs:label ?label ; rdfs:seeAlso ?article .
            OPTIONAL { ?i pmo:manufacturedBy ?m }
        } GROUP BY ?m ?label ?article ORDER BY ?label""")
    started = time.time()
    details = wikidata_details([r["article"] for r in rows])
    return render_template("manufacturers.html", rows=rows, details=details,
                           seconds=round(time.time() - started, 1))


# ---------------------------------------------------------------------------
# Create, update and delete
# ---------------------------------------------------------------------------

def form_lists():
    return {
        "areas": options("SELECT ?x ?label WHERE { ?x a pmo:ProcessArea ; rdfs:label ?label } ORDER BY ?label"),
        "equipment": options("SELECT ?x ?label WHERE { ?x a/rdfs:subClassOf* pmo:Equipment ; rdfs:label ?label } ORDER BY ?label"),
        "assets": options("SELECT ?x ?label WHERE { ?x a/rdfs:subClassOf* pmo:PhysicalAsset ; rdfs:label ?label } ORDER BY ?label"),
        "units": options("SELECT ?x ?label WHERE { ?x a qudt:Unit ; rdfs:label ?label } ORDER BY ?label"),
        "manufacturers": options("SELECT ?x ?label WHERE { ?x a pmo:Manufacturer ; rdfs:label ?label } ORDER BY ?label"),
        "sensors": options("""SELECT ?x ?label ?tag WHERE { ?x a/rdfs:subClassOf* pmo:Sensor ; rdfs:label ?label ;
                              pmo:hasTag/pmo:hasTagName ?tag } ORDER BY ?label"""),
        "equipment_classes": EQUIPMENT_CLASSES, "property_classes": PROPERTY_CLASSES,
        "maintenance_classes": MAINTENANCE_CLASSES,
    }


def known(iri, cls):
    """Only accept IRIs from the form that really are individuals of the expected class."""
    if not iri or not (iri.startswith(str(TEP)) or iri.startswith("http://qudt.org/")):
        abort(400)
    if not store.ask(f"ASK {{ {URIRef(iri).n3()} a/rdfs:subClassOf* {cls} }}"):
        abort(400)
    return URIRef(iri)


@app.route("/new/equipment", methods=["GET", "POST"])
def new_equipment():
    if request.method == "POST":
        label = request.form.get("label", "").strip()
        cls = request.form.get("cls")
        if cls not in EQUIPMENT_CLASSES:
            abort(400)
        parent = known(request.form.get("part_of"), "pmo:ProcessArea") if request.form.get("part_of") else None
        e = new_iri(label)
        g = Graph()
        g.add((e, RDF.type, OWL.NamedIndividual))
        g.add((e, RDF.type, PMO[cls]))
        if label:
            g.add((e, RDFS.label, Literal(label, lang="en")))
        if parent:
            g.add((e, PMO.isPartOf, parent))
        problems = check(g, focus=[e])
        if problems:
            return render_template("form_equipment.html", problems=problems, form=request.form, **form_lists())
        if write(f"INSERT DATA {{ GRAPH <{store.DATA}> {{ {triples_block(g)} }} }}", f"Created {label}."):
            return redirect(url_for("equipment", local=name(e)))
    return render_template("form_equipment.html", form={}, **form_lists())


@app.route("/equipment/<local>/edit", methods=["GET", "POST"])
def edit_equipment(local):
    e = tep(local)
    current = store.select(f"""SELECT ?label ?part WHERE {{ GRAPH <{store.DATA}> {{
        {e.n3()} rdfs:label ?label . OPTIONAL {{ {e.n3()} pmo:isPartOf ?part }} }} }} LIMIT 1""")
    if not current:
        abort(404)
    if request.method == "POST":
        label = request.form.get("label", "").strip()
        parent = known(request.form.get("part_of"), "pmo:ProcessArea")
        add, remove = Graph(), Graph()
        data = store.get_graph(store.DATA)
        for triple in data.triples((e, RDFS.label, None)):
            remove.add(triple)
        for triple in data.triples((e, PMO.isPartOf, None)):
            remove.add(triple)
        if label:
            add.add((e, RDFS.label, Literal(label, lang="en")))
        add.add((e, PMO.isPartOf, parent))
        problems = check(add, remove, focus=[e])
        if problems:
            return render_template("form_equipment.html", problems=problems, form=request.form, edit=local,
                                   **form_lists())
        statement = f"""
            WITH <{store.DATA}>
            DELETE {{ ?e rdfs:label ?oldLabel . ?e pmo:isPartOf ?oldParent }}
            INSERT {{ ?e rdfs:label {Literal(label, lang='en').n3()} . ?e pmo:isPartOf {parent.n3()} }}
            WHERE {{ BIND({e.n3()} AS ?e)
                     OPTIONAL {{ ?e rdfs:label ?oldLabel }} OPTIONAL {{ ?e pmo:isPartOf ?oldParent }} }}"""
        if write(statement, f"Updated {label}."):
            return redirect(url_for("equipment", local=local))
    form = {"label": current[0]["label"], "part_of": current[0].get("part", "")}
    return render_template("form_equipment.html", form=form, edit=local, **form_lists())


@app.post("/equipment/<local>/delete")
def delete_equipment(local):
    e = tep(local)
    blockers = store.select(f"""SELECT DISTINCT ?label WHERE {{
        {{ ?x pmo:isPartOf {e.n3()} }} UNION {{ {e.n3()} pmo:hasInstrument ?x }} UNION {{ ?x pmo:actsOn {e.n3()} }}
        UNION {{ ?x pmo:raisedOn {e.n3()} }} UNION {{ ?x pmo:performedOn {e.n3()} }}
        GRAPH <{store.DATA}> {{ ?x rdfs:label ?label }} }}""")
    if blockers:
        flash("Cannot delete: still referenced by " + ", ".join(b["label"] for b in blockers[:6]), "error")
        return redirect(url_for("equipment", local=local))
    label = label_of(e)
    statement = f"""DELETE WHERE {{ GRAPH <{store.DATA}> {{ {e.n3()} ?p ?o }} }} ;
                    DELETE WHERE {{ GRAPH <{store.DATA}> {{ ?s ?p {e.n3()} }} }} ;
                    DELETE WHERE {{ GRAPH <{store.INFERRED}> {{ {e.n3()} ?p ?o }} }}"""
    write(statement, f"Deleted {label}.")
    return redirect(url_for("dashboard"))


@app.route("/new/sensor", methods=["GET", "POST"])
def new_sensor():
    if request.method == "POST":
        f = request.form
        label = f.get("label", "").strip()
        prop_label = f.get("property", "").strip()
        prop_cls = f.get("property_cls")
        if prop_cls not in PROPERTY_CLASSES:
            abort(400)
        equipment_iri = known(f.get("equipment"), "pmo:Equipment")
        unit = known(f.get("unit"), "qudt:Unit") if f.get("unit") else None
        maker = known(f.get("manufacturer"), "pmo:Manufacturer") if f.get("manufacturer") else None
        s, p, t = new_iri(label), new_iri(prop_label), new_iri(prop_label + " tag")
        g = Graph()
        for node, cls, text in ((s, PMO.Sensor, label), (p, PMO[prop_cls], prop_label),
                                (t, PMO.Tag, prop_label + " tag")):
            g.add((node, RDF.type, OWL.NamedIndividual))
            g.add((node, RDF.type, cls))
            if text:
                g.add((node, RDFS.label, Literal(text, lang="en")))
        g.add((equipment_iri, PMO.hasInstrument, s))
        g.add((s, PMO.observes, p))
        g.add((s, PMO.hasTag, t))
        g.add((t, PMO.hasTagName, Literal(f.get("tag_name", "").strip())))
        if unit:
            g.add((t, PMO.hasUnit, unit))
        if maker:
            g.add((s, PMO.manufacturedBy, maker))
        problems = check(g, focus=[s, t])
        if problems:
            return render_template("form_sensor.html", problems=problems, form=f, **form_lists())
        if write(f"INSERT DATA {{ GRAPH <{store.DATA}> {{ {triples_block(g)} }} }}", f"Created {label}."):
            return redirect(url_for("instrument", local=name(s)))
    return render_template("form_sensor.html", form={}, **form_lists())


@app.post("/instrument/<local>/delete")
def delete_sensor(local):
    s = tep(local)
    if not store.ask(f"ASK {{ {s.n3()} a/rdfs:subClassOf* pmo:Sensor }}"):
        abort(400)
    loops_using = store.select(f"""SELECT DISTINCT ?label WHERE {{ GRAPH <{store.DATA}> {{
        ?l pmo:loopSensor {s.n3()} ; rdfs:label ?label }} }}""")
    if loops_using:
        flash("Cannot delete: this sensor measures the controlled property of "
              + ", ".join(r["label"] for r in loops_using) + ". Change the loop first.", "error")
        return redirect(url_for("instrument", local=local))
    label = label_of(s)
    # One request, run atomically: the sensor's alarms, readings, tag limits, tag and property go with it.
    statement = f"""
        WITH <{store.DATA}> DELETE {{ ?a ?p ?o }} WHERE {{ ?obs sosa:madeBySensor {s.n3()} . ?a pmo:triggeredBy ?obs ; ?p ?o }} ;
        WITH <{store.DATA}> DELETE {{ ?obs ?p ?o }} WHERE {{ ?obs sosa:madeBySensor {s.n3()} ; ?p ?o }} ;
        WITH <{store.DATA}> DELETE {{ ?l ?p ?o }} WHERE {{ {s.n3()} pmo:hasTag/pmo:hasAlarmLimit ?l . ?l ?p ?o }} ;
        WITH <{store.DATA}> DELETE {{ ?t ?p ?o }} WHERE {{ {s.n3()} pmo:hasTag ?t . ?t ?p ?o }} ;
        WITH <{store.DATA}> DELETE {{ ?prop ?p ?o }} WHERE {{ {s.n3()} pmo:observes ?prop . ?prop ?p ?o
             FILTER NOT EXISTS {{ ?other pmo:observes ?prop FILTER(?other != {s.n3()}) }} }} ;
        DELETE WHERE {{ GRAPH <{store.DATA}> {{ {s.n3()} ?p ?o }} }} ;
        DELETE WHERE {{ GRAPH <{store.DATA}> {{ ?x ?p {s.n3()} }} }} ;
        DELETE WHERE {{ GRAPH <{store.INFERRED}> {{ {s.n3()} ?p ?o }} }}"""
    write(statement, f"Deleted {label} with its tag, readings and alarms.")
    return redirect(url_for("dashboard"))


@app.route("/instrument/<local>/edit", methods=["GET", "POST"])
def edit_sensor(local):
    s = tep(local)
    current = store.select(f"""SELECT ?label ?tag ?tagName ?unit ?m WHERE {{ GRAPH <{store.DATA}> {{
        {s.n3()} a/rdfs:subClassOf* pmo:Sensor ; rdfs:label ?label ; pmo:hasTag ?tag . ?tag pmo:hasTagName ?tagName .
        OPTIONAL {{ ?tag pmo:hasUnit ?unit }} OPTIONAL {{ {s.n3()} pmo:manufacturedBy ?m }} }} }} LIMIT 1""")
    if not current:
        abort(404)
    tag = URIRef(current[0]["tag"])
    if request.method == "POST":
        f = request.form
        label = f.get("label", "").strip()
        unit = known(f.get("unit"), "qudt:Unit")
        maker = known(f.get("manufacturer"), "pmo:Manufacturer") if f.get("manufacturer") else None
        data = store.get_graph(store.DATA)
        remove, add = Graph(), Graph()
        for pattern in ((s, RDFS.label, None), (s, PMO.manufacturedBy, None),
                        (tag, PMO.hasTagName, None), (tag, PMO.hasUnit, None)):
            for triple in data.triples(pattern):
                remove.add(triple)
        if label:
            add.add((s, RDFS.label, Literal(label, lang="en")))
        add.add((tag, PMO.hasTagName, Literal(f.get("tag_name", "").strip())))
        add.add((tag, PMO.hasUnit, unit))
        if maker:
            add.add((s, PMO.manufacturedBy, maker))
        problems = check(add, remove, focus=[s, tag])
        if problems:
            return render_template("form_sensor.html", problems=problems, form=f, edit=local, **form_lists())
        statement = f"""
            WITH <{store.DATA}>
            DELETE {{ {triples_block(remove)} }}
            INSERT {{ {triples_block(add)} }}
            WHERE {{ }}"""
        if write(statement, f"Updated {label}."):
            return redirect(url_for("instrument", local=local))
    c = current[0]
    form = {"label": c["label"], "tag_name": c["tagName"], "unit": c.get("unit", ""), "manufacturer": c.get("m", "")}
    return render_template("form_sensor.html", form=form, edit=local, **form_lists())


@app.route("/new/reading", methods=["GET", "POST"])
def new_reading():
    if request.method == "POST":
        f = request.form
        s = known(f.get("sensor"), "pmo:Sensor")
        try:
            value = Decimal(f.get("value", ""))
            when = datetime.strptime(f.get("time", ""), "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc)
        except (InvalidOperation, ValueError):
            flash("Enter a number for the value and a valid date and time.", "error")
            return render_template("form_reading.html", form=f, **form_lists())
        stamp = when.strftime("%Y-%m-%dT%H:%M:%SZ")
        meta = store.select(f"""SELECT ?tag ?tagName ?prop ?propLabel WHERE {{ {s.n3()} pmo:hasTag ?tag ;
            pmo:observes ?prop . ?tag pmo:hasTagName ?tagName . ?prop rdfs:label ?propLabel }} LIMIT 1""")[0]
        o = TEP[f"Reading{slug(meta['tagName'])}{when.strftime('%Y%m%dT%H%M')}"]
        g = Graph()
        g.add((o, RDF.type, OWL.NamedIndividual))
        g.add((o, RDF.type, PMO.Observation))
        g.add((o, RDFS.label, Literal(f"{meta['propLabel']} reading at {when.strftime('%Y-%m-%d %H:%M')}", lang="en")))
        g.add((o, SOSA.madeBySensor, s))
        g.add((o, SOSA.observedProperty, URIRef(meta["prop"])))
        g.add((o, PMO.ofTag, URIRef(meta["tag"])))
        g.add((o, SOSA.hasSimpleResult, Literal(value, datatype=XSD.decimal)))
        g.add((o, SOSA.resultTime, Literal(stamp, datatype=XSD.dateTime)))
        problems = check(g, focus=[o])
        if problems:
            return render_template("form_reading.html", problems=problems, form=f, **form_lists())
        # Insert the reading, then apply the CQ12 alarm rule to it, in one atomic request.
        statement = f"""
            INSERT DATA {{ GRAPH <{store.DATA}> {{ {triples_block(g)} }} }} ;
            INSERT {{ GRAPH <{store.DATA}> {{
                ?alarm a owl:NamedIndividual , pmo:Alarm ; rdfs:label ?alarmLabel ; pmo:raisedOn ?equipment ;
                       pmo:triggeredBy ?obs ; pmo:hasPriority ?priority ; pmo:raisedAt ?time ;
                       pmo:isAcknowledged false }} }}
            WHERE {{
                BIND({o.n3()} AS ?obs)
                ?obs pmo:ofTag ?tag ; sosa:hasSimpleResult ?value ; sosa:resultTime ?time ;
                     sosa:madeBySensor ?sensor ; sosa:observedProperty/rdfs:label ?propLabel .
                ?equipment pmo:hasInstrument ?sensor .
                ?tag pmo:hasAlarmLimit ?l . ?l pmo:hasLimitType ?type ; pmo:limitValue ?limit .
                ?type rdfs:label ?typeLabel .
                FILTER ((?type IN (pmo:HighLimit, pmo:HighHighLimit) && ?value > ?limit) ||
                        (?type IN (pmo:LowLimit, pmo:LowLowLimit) && ?value < ?limit))
                BIND (IF(?type IN (pmo:HighHighLimit, pmo:LowLowLimit), pmo:HighPriority, pmo:MediumPriority) AS ?priority)
                BIND (IRI(CONCAT(STR(?obs), "Alarm", STRAFTER(STR(?type), "#"))) AS ?alarm)
                BIND (CONCAT(?propLabel, " ", ?typeLabel, " alarm at ", SUBSTR(STR(?time), 12, 5)) AS ?alarmLabel)
            }}"""
        if write(statement, f"Reading {value} recorded."):
            raised = store.select(f"SELECT ?a WHERE {{ ?a pmo:triggeredBy {o.n3()} }}")
            if raised:
                flash(f"{len(raised)} alarm(s) raised by this reading.", "error")
            return redirect(url_for("instrument", local=name(s)))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M")
    return render_template("form_reading.html", form={"time": now, "sensor": request.args.get("sensor", "")},
                           **form_lists())


@app.post("/alarm/<local>/acknowledge")
def acknowledge(local):
    a = tep(local)
    statement = f"""
        WITH <{store.DATA}>
        DELETE {{ ?a pmo:isAcknowledged ?old }}
        INSERT {{ ?a pmo:isAcknowledged true }}
        WHERE {{ BIND({a.n3()} AS ?a) ?a a pmo:Alarm . OPTIONAL {{ ?a pmo:isAcknowledged ?old }} }}"""
    write(statement, "Alarm acknowledged.")
    return redirect(request.referrer or url_for("alarms"))


@app.post("/alarm/<local>/delete")
def delete_alarm(local):
    a = tep(local)
    write(f"""DELETE WHERE {{ GRAPH <{store.DATA}> {{ {a.n3()} ?p ?o }} }} ;
              DELETE WHERE {{ GRAPH <{store.INFERRED}> {{ {a.n3()} ?p ?o }} }}""", "Alarm deleted.")
    return redirect(request.referrer or url_for("alarms"))


@app.route("/new/maintenance", methods=["GET", "POST"])
def new_maintenance():
    if request.method == "POST":
        f = request.form
        cls = f.get("cls")
        if cls not in MAINTENANCE_CLASSES:
            abort(400)
        asset = known(f.get("asset"), "pmo:PhysicalAsset")
        try:
            when = datetime.strptime(f.get("time", ""), "%Y-%m-%dT%H:%M")
        except ValueError:
            flash("Enter a valid date and time.", "error")
            return render_template("form_maintenance.html", form=f, **form_lists())
        label = f"{label_of(asset)} {cls.lower()}"
        m = new_iri(label)
        g = Graph()
        g.add((m, RDF.type, OWL.NamedIndividual))
        g.add((m, RDF.type, PMO[cls]))
        g.add((m, RDFS.label, Literal(label, lang="en")))
        g.add((m, PMO.performedOn, asset))
        g.add((m, PMO.performedAt, Literal(when.strftime("%Y-%m-%dT%H:%M:00Z"), datatype=XSD.dateTime)))
        problems = check(g, focus=[m])
        if problems:
            return render_template("form_maintenance.html", problems=problems, form=f, **form_lists())
        write(f"INSERT DATA {{ GRAPH <{store.DATA}> {{ {triples_block(g)} }} }}", f"Recorded {label}.")
        return redirect(url_for("dashboard"))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M")
    return render_template("form_maintenance.html", form={"time": now, "asset": request.args.get("asset", "")},
                           **form_lists())


@app.post("/maintenance/<local>/delete")
def delete_maintenance(local):
    m = tep(local)
    write(f"""DELETE WHERE {{ GRAPH <{store.DATA}> {{ {m.n3()} ?p ?o }} }} ;
              DELETE WHERE {{ GRAPH <{store.INFERRED}> {{ {m.n3()} ?p ?o }} }}""", "Maintenance record deleted.")
    return redirect(request.referrer or url_for("dashboard"))


# ---------------------------------------------------------------------------
# SPARQL console
# ---------------------------------------------------------------------------

def example_queries():
    folder = ROOT / "stage-3" / "queries"
    articles = " ".join(URIRef(r["a"]).n3() for r in store.select(
        "SELECT DISTINCT ?a WHERE { ?m a pmo:Manufacturer ; rdfs:seeAlso ?a }"))
    examples = []
    for path in sorted(folder.glob("cq??.rq")):
        text = path.read_text(encoding="utf-8").replace("{{ARTICLES}}", articles)
        title = text.splitlines()[[i for i, l in enumerate(text.splitlines()) if l.startswith("#")][0]]
        examples.append({"title": title.lstrip("# "), "query": text})
    return examples


FORMATS = {"csv": ("text/csv", "csv"), "json": ("application/sparql-results+json", "json"),
           "xml": ("application/sparql-results+xml", "xml")}


@app.route("/sparql", methods=["GET", "POST"])
def sparql():
    query = request.form.get("query", "")
    result, error = None, None
    if query:
        if is_update(query):
            error = "The console is read-only: use the forms to change data."
        else:
            try:
                from SPARQLWrapper import JSON, SPARQLWrapper
                wrapper = SPARQLWrapper(store.FUSEKI + "/query")
                wrapper.setTimeout(60)
                wrapper.setQuery(query)
                wrapper.setReturnFormat(JSON)
                data = wrapper.query().convert()
                if "boolean" in data:
                    result = {"ask": data["boolean"]}
                else:
                    result = {"vars": data["head"]["vars"],
                              "rows": [[row.get(v, {}).get("value", "") for v in data["head"]["vars"]]
                                       for row in data["results"]["bindings"]]}
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
    return render_template("sparql.html", query=query, result=result, error=error, examples=example_queries())


@app.post("/sparql/download/<fmt>")
def sparql_download(fmt):
    if fmt not in FORMATS:
        abort(404)
    query = request.form.get("query", "")
    if is_update(query):
        abort(400)
    mime, ext = FORMATS[fmt]
    body = store.raw_query(query, mime)
    return Response(body, mimetype=mime, headers={"Content-Disposition": f"attachment; filename=results.{ext}"})


@app.errorhandler(404)
def not_found(_):
    return render_template("message.html", title="Not found", text="That item does not exist."), 404


@app.errorhandler(400)
def bad_request(_):
    return render_template("message.html", title="Invalid request",
                           text="The form sent a value that is not in the knowledge graph."), 400


if __name__ == "__main__":
    app.run()
