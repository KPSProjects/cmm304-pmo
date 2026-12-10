"""
Integration tests for the PMO web application against a REAL Fuseki triplestore.

They use the separate in-memory dataset "pmo-test" (see fuseki/config.ttl), reloaded from
the source files before the tests start, so the demonstration dataset "pmo" is never
changed. Tests marked "federation" need internet access to Wikidata; when Wikidata cannot
be reached they check that the page reports the data as unavailable instead of empty.

Run (Fuseki running):  cd stage-4  then  python -m pytest -v tests
"""

import os
import sys
from pathlib import Path

import pytest

os.environ["FUSEKI_URL"] = os.environ.get("PMO_TEST_FUSEKI_URL", "http://localhost:3030/pmo-test")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import store  # noqa: E402
import load_data  # noqa: E402
import app as webapp  # noqa: E402

TEP = "https://kpsprojects.github.io/cmm304-pmo/tep#"


@pytest.fixture(scope="session", autouse=True)
def fresh_dataset():
    if not store.available():
        pytest.skip("Fuseki is not running with the pmo-test dataset")
    load_data.main()


@pytest.fixture()
def client(monkeypatch):
    # Background reasoning is tested on its own below; switch it off for the other tests
    # so each test sees only its own change.
    monkeypatch.setattr(webapp.reasoning, "start", lambda: None)
    webapp.app.config["TESTING"] = True
    return webapp.app.test_client()


def in_data(pattern):
    return store.ask(f"ASK {{ GRAPH <{store.DATA}> {{ {pattern} }} }}")


# --- Create, read, update, delete -------------------------------------------------

def test_create_valid_equipment(client):
    r = client.post("/new/equipment", data={"label": "Test pump 1", "cls": "Compressor",
                                            "part_of": TEP + "RecycleArea"})
    assert r.status_code == 302
    assert in_data(f'?e rdfs:label "Test pump 1"@en ; a pmo:Compressor ; pmo:isPartOf <{TEP}RecycleArea>')
    assert client.get(r.headers["Location"]).status_code == 200


def test_create_valid_sensor(client):
    r = client.post("/new/sensor", data={"label": "Test pump 1 temperature sensor", "equipment": TEP + "Reactor1",
                                         "property": "Test pump 1 temperature", "property_cls": "Temperature",
                                         "tag_name": "TestPump1/Temperature", "unit": "http://qudt.org/vocab/unit/DEG_C"})
    assert r.status_code == 302
    assert in_data('?t pmo:hasTagName "TestPump1/Temperature" . ?s pmo:hasTag ?t')


def test_reject_invalid_sensor(client):
    """A sensor with no tag name breaks the SHACL shapes: nothing may be saved."""
    r = client.post("/new/sensor", data={"label": "Broken sensor", "equipment": TEP + "Reactor1",
                                         "property": "Broken property", "property_cls": "Pressure", "tag_name": ""})
    assert r.status_code == 200 and b'class="problems"' in r.data
    assert not in_data('?s rdfs:label "Broken sensor"@en')


def test_update_equipment(client):
    r = client.post("/equipment/Separator1/edit", data={"label": "Separator 1 renamed", "cls": "Separator",
                                                         "part_of": TEP + "SeparationArea"})
    assert r.status_code == 302
    assert in_data(f'<{TEP}Separator1> rdfs:label "Separator 1 renamed"@en')
    assert not in_data(f'<{TEP}Separator1> rdfs:label "Separator 1"@en')


def test_reject_delete_of_referenced_equipment(client):
    client.post("/equipment/Reactor1/delete")
    assert in_data(f"<{TEP}Reactor1> a ?type")


def test_reject_delete_of_sensor_used_by_a_loop(client):
    client.post("/instrument/Reactor1TemperatureSensor/delete")
    assert in_data(f"<{TEP}Reactor1TemperatureLoop> pmo:loopSensor <{TEP}Reactor1TemperatureSensor>")


def test_delete_sensor_leaves_no_dangling_references(client):
    s = f"<{TEP}Reactor1FeedRateSensor>"
    client.post("/instrument/Reactor1FeedRateSensor/delete")
    assert not in_data(f"{s} ?p ?o")
    assert not in_data(f"?x ?p {s}")
    assert not in_data(f"?obs sosa:madeBySensor {s}")
    # Every remaining observation still points at an existing tag.
    assert not in_data("?obs pmo:ofTag ?tag FILTER NOT EXISTS { ?tag a pmo:Tag }")


# --- Rules, acknowledgement and reasoning -----------------------------------------

def test_reading_above_limit_raises_alarm(client):
    client.post("/new/reading", data={"sensor": TEP + "Reactor1PressureSensor", "value": "2960",
                                      "time": "2026-11-21T10:00"})
    # Dates are compared by value: TDB2 stores date-times in a normalised form, so an exact
    # "...Z" literal in a triple pattern would not match.
    assert in_data('?a a pmo:Alarm ; pmo:raisedOn ?e ; pmo:hasPriority pmo:HighPriority ; pmo:raisedAt ?t '
                   'FILTER (?t = "2026-11-21T10:00:00Z"^^xsd:dateTime)')


def test_acknowledge_alarm(client):
    row = store.select(f"""SELECT ?a WHERE {{ GRAPH <{store.DATA}> {{ ?a a pmo:Alarm ; pmo:raisedAt ?t
                           FILTER (?t = "2026-11-21T10:00:00Z"^^xsd:dateTime) }} }} LIMIT 1""")[0]
    local = row["a"].split("#")[-1]
    client.post(f"/alarm/{local}/acknowledge")
    assert in_data(f"<{row['a']}> pmo:isAcknowledged true")


def test_reasoning_rebuild_updates_inferred_graph():
    """Run the background reasoner once, synchronously, and check new inferences appear."""
    webapp.reasoning.running = True
    webapp.reasoning._run()
    assert webapp.reasoning.last["ok"], webapp.reasoning.last
    inferred = f"GRAPH <{store.INFERRED}>"
    assert store.ask(f"ASK {{ {inferred} {{ <{TEP}Reactor1> a pmo:MonitoredEquipment }} }}")
    assert store.ask(f"ASK {{ {inferred} {{ ?l a pmo:CompleteControlLoop }} }}")


# --- SPARQL console ---------------------------------------------------------------

def test_console_rejects_updates(client):
    r = client.post("/sparql", data={"query": "DELETE WHERE { ?s ?p ?o }"})
    assert b"read-only" in r.data
    assert in_data(f"<{TEP}Reactor1> a ?type")


def test_console_runs_competency_question(client):
    query = (Path(__file__).resolve().parents[2] / "stage-3" / "queries" / "cq02.rq").read_text()
    r = client.post("/sparql", data={"query": query})
    assert r.status_code == 200 and b"Reactor 1 temperature sensor" in r.data


@pytest.mark.parametrize("fmt", ["csv", "json", "xml"])
def test_console_downloads(client, fmt):
    r = client.post(f"/sparql/download/{fmt}", data={"query": "PREFIX pmo: <https://kpsprojects.github.io/cmm304-pmo/pmo#> "
                                                                        "SELECT ?s WHERE { ?s a pmo:Plant }"})
    assert r.status_code == 200 and len(r.data) > 0


def test_console_download_refuses_update(client):
    r = client.post("/sparql/download/csv", data={"query": "DROP ALL"})
    assert r.status_code == 400


# --- Federation -------------------------------------------------------------------

def test_manufacturers_page_federation(client):
    r = client.get("/manufacturers")
    assert r.status_code == 200
    page = r.data.decode()
    if "Wikidata did not respond" in page:
        pytest.skip("Wikidata unreachable: page correctly reports remote data as unavailable")
    for city_country in ("Germany", "Japan", "United States"):
        assert city_country in page


def test_unit_is_update():
    assert webapp.is_update("INSERT DATA { <http://a> <http://b> <http://c> }")
    assert not webapp.is_update("SELECT ?create WHERE { ?create ?p ?o }")
