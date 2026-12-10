"""
Mutation tests for the competency question (CQ) checks.

A check that can never fail proves nothing. Each test below makes one deliberate,
realistic fault in a copy of the knowledge graph or ontology, re-runs the affected CQ,
and confirms the expected-answer check in run_cqs.py now reports FAIL (or, for the
federated CQ16, UNAVAILABLE). The source files are never changed.

Run:  python mutation_tests.py
"""

from rdflib import Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD

from run_cqs import HERE, fill_articles, load_graphs, run_local, verdict

PMO = Namespace("https://kpsprojects.github.io/cmm304-pmo/pmo#")
TEP = Namespace("https://kpsprojects.github.io/cmm304-pmo/tep#")


def copy(graph):
    g = type(graph)()
    for t in graph:
        g.add(t)
    return g


def query(n):
    return (HERE / "queries" / f"cq{n:02d}.rq").read_text(encoding="utf-8")


def check(n, graph):
    kind, value, rows = run_local(graph, fill_articles(query(n), graph))
    return verdict(n, kind, value if kind == "ASK" else None, rows)[0]


def remove_disjointness(g):
    for axiom in list(g.subjects(RDF.type, OWL.AllDisjointClasses)):
        for t in list(g.triples((axiom, None, None))):
            g.remove(t)


def drop_sensor_subclass(g):
    g.remove((PMO.Sensor, RDFS.subClassOf, PMO.Instrument))


def maintenance_before_alarm(g):
    m = TEP.Reactor1TemperatureSensorCalibration
    g.remove((m, PMO.performedAt, None))
    g.add((m, PMO.performedAt, Literal("2026-11-20T08:00:00Z", datatype=XSD.dateTime)))


def downgrade_alarm(g):
    for a in list(g.subjects(PMO.hasPriority, PMO.HighPriority)):
        g.remove((a, PMO.hasPriority, PMO.HighPriority))
        g.add((a, PMO.hasPriority, PMO.MediumPriority))


def delete_high_reading(g):
    tag = next(g.subjects(PMO.hasTagName, Literal("Reactor1/Pressure")))
    obs = [o for o in g.subjects(PMO.ofTag, tag)
           if float(g.value(o, URIRef("http://www.w3.org/ns/sosa/hasSimpleResult"))) > 2800]
    for t in list(g.triples((obs[0], None, None))):
        g.remove(t)


def add_missing_actuator(g):
    g.add((TEP.RecycleCompressor1FlowLoop, PMO.loopActuator, TEP.Reactor1CoolingWaterValve))


MUTATIONS = [
    (8, "Remove the Sensor/Actuator/Controller disjointness axiom", remove_disjointness, "FAIL"),
    (13, "Remove 'Sensor subclass of Instrument'", drop_sensor_subclass, "FAIL"),
    (14, "Move a calibration to before the high priority alarm", maintenance_before_alarm, "FAIL"),
    (6, "Downgrade the high priority alarm to medium", downgrade_alarm, "FAIL"),
    (12, "Delete one pressure reading above its high limit", delete_high_reading, "FAIL"),
    (10, "Give the incomplete loop an actuator", add_missing_actuator, "FAIL"),
]


def federation_failure_cases():
    """CQ16 with simulated remote outcomes: no remote data, a wrong country, partial data."""
    local = [["Emerson Electric", "", "", "16"], ["Honeywell", "", "", "8"],
             ["Siemens", "", "", "6"], ["Yokogawa Electric", "", "", "8"]]
    wrong = [r[:] for r in local]
    wrong[2][1:3] = ["Paris", "France"]
    partial = [r[:] for r in local]
    partial[0][1:3] = ["St. Louis", "United States"]
    return [
        ("Wikidata unreachable (SERVICE SILENT returns only local rows)", local, "UNAVAILABLE"),
        ("Wrong headquarters country returned", wrong, "FAIL"),
        ("Only one manufacturer enriched", partial, "PARTIAL"),
    ]


def main():
    asserted, reasoned = load_graphs()
    rows, failures = [], 0
    for n, description, mutate, want in MUTATIONS:
        baseline = check(n, reasoned)
        g = copy(reasoned)
        mutate(g)
        got = check(n, g)
        ok = baseline == "PASS" and got == want
        failures += not ok
        rows.append((f"CQ{n}", description, baseline, got, "detected" if ok else "NOT DETECTED"))
    for description, result_rows, want in federation_failure_cases():
        got = verdict(16, "SELECT", None, result_rows)[0]
        ok = got == want
        failures += not ok
        rows.append(("CQ16", description, "-", got, "detected" if ok else "NOT DETECTED"))
    print("| CQ | Deliberate fault | Before | After | Outcome |")
    print("|---|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(r) + " |")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
