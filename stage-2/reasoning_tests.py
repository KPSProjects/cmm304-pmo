"""
Positive and negative reasoning tests with HermiT.

Each test adds a few triples to the ontology (pmo.ttl and alignments.ttl, no knowledge
graph data), runs HermiT through Owlready2 in a fresh world, and checks the outcome.
The tests show what OWL reasoning does and does not establish:

  1. Schema necessity: "Sensor and not Instrument" is unsatisfiable, so EVERY possible
     sensor is an instrument (CQ13), not just the sensors in the data.
  2. Disjointness: an individual typed as both Sensor and Actuator is inconsistent (CQ8).
  3. Complete loop (positive): a loop with one controller, a sensor and an actuator is
     classified CompleteControlLoop.
  4. Open world (negative): a loop with no recorded actuator is NOT classified as complete,
     and is not proven incomplete either; absence of data is not proof of absence
     (that check is done by SPARQL CQ10 and SHACL).
  5. Functional property without distinct names: two controllers on one loop are inferred
     to be the SAME controller rather than causing an error (no unique name assumption).
  6. Functional property with distinct names: once the two controllers are declared
     different, the same data is inconsistent.

Run:  python reasoning_tests.py
"""

import os
import tempfile
from pathlib import Path

import rdflib
from rdflib import OWL, RDF, BNode, Namespace
from rdflib.collection import Collection
from owlready2 import OwlReadyInconsistentOntologyError, World, sync_reasoner

import owlready2

from check_reasoning import declare_sosa

if os.environ.get("JAVA_EXE"):
    owlready2.JAVA_EXE = os.environ["JAVA_EXE"]

HERE = Path(__file__).parent
PMO = Namespace("https://kpsprojects.github.io/cmm304-pmo/pmo#")
T = Namespace("https://kpsprojects.github.io/cmm304-pmo/test#")


def base():
    g = rdflib.Graph()
    for name in ("pmo.ttl", "alignments.ttl"):
        g.parse(HERE / name)
    return declare_sosa(g)


def individual(g, iri, *classes):
    g.add((iri, RDF.type, OWL.NamedIndividual))
    for c in classes:
        g.add((iri, RDF.type, c))


def reason(g):
    """Return (world, consistent) after running HermiT on graph g."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "test.nt"
        g.serialize(path, format="nt", encoding="utf-8")
        world = World()
        with open(path, "rb") as source:  # an open file works on Windows; a file URI does not
            world.get_ontology(path.as_uri()).load(fileobj=source)
        try:
            sync_reasoner(world, infer_property_values=True, debug=0)
            return world, True
        except OwlReadyInconsistentOntologyError:
            return world, False


def loop(g, name, controllers, sensor=True, actuator=True):
    l = T[name]
    individual(g, l, PMO.ControlLoop)
    for c in controllers:
        individual(g, T[c], PMO.Controller)
        g.add((l, PMO.loopController, T[c]))
    if sensor:
        individual(g, T[name + "Sensor"], PMO.Sensor)
        g.add((l, PMO.loopSensor, T[name + "Sensor"]))
    if actuator:
        individual(g, T[name + "Valve"], PMO.Actuator)
        g.add((l, PMO.loopActuator, T[name + "Valve"]))
    return l


def types_of(world, iri):
    return {c.name for c in world[str(iri)].is_a if hasattr(c, "name")}


def test_sensor_necessarily_instrument():
    g = base()
    g.add((T.SensorNotInstrument, RDF.type, OWL.Class))
    comp, inter = BNode(), BNode()
    g.add((comp, RDF.type, OWL.Class))
    g.add((comp, OWL.complementOf, PMO.Instrument))
    g.add((inter, RDF.type, OWL.Class))
    lst = BNode()
    Collection(g, lst, [PMO.Sensor, comp])
    g.add((inter, OWL.intersectionOf, lst))
    g.add((T.SensorNotInstrument, OWL.equivalentClass, inter))
    world, consistent = reason(g)
    unsat = {c.name for c in world.inconsistent_classes()}
    return consistent and "SensorNotInstrument" in unsat, f"unsatisfiable classes: {sorted(unsat)}"


def test_sensor_and_actuator_inconsistent():
    g = base()
    individual(g, T.Device, PMO.Sensor, PMO.Actuator)
    _, consistent = reason(g)
    return not consistent, "inconsistent" if not consistent else "consistent (unexpected)"


def test_complete_loop_classified():
    g = base()
    loop(g, "GoodLoop", ["C1"])
    world, consistent = reason(g)
    t = types_of(world, T.GoodLoop)
    return consistent and "CompleteControlLoop" in t, f"types: {sorted(t)}"


def test_missing_actuator_not_classified():
    g = base()
    loop(g, "OpenLoop", ["C2"], actuator=False)
    world, consistent = reason(g)
    t = types_of(world, T.OpenLoop)
    return consistent and "CompleteControlLoop" not in t, f"types: {sorted(t)}"


def test_two_controllers_merged():
    """If HermiT treats CA and CB as one controller, a tag stated only for CB also belongs to CA."""
    g = base()
    loop(g, "TwinLoop", ["CA", "CB"])
    individual(g, T.TagB, PMO.Tag)
    g.add((T.CB, PMO.hasTag, T.TagB))
    world, consistent = reason(g)
    tags = {t.name for t in world[str(T.CA)].hasTag}
    return consistent and "TagB" in tags, f"consistent={consistent}; tags inferred for CA: {sorted(tags)}"


def test_two_distinct_controllers_inconsistent():
    g = base()
    loop(g, "TwinLoop", ["CA", "CB"])
    g.add((T.CA, OWL.differentFrom, T.CB))
    _, consistent = reason(g)
    return not consistent, "inconsistent" if not consistent else "consistent (unexpected)"


TESTS = [
    ("Sensor and not Instrument is unsatisfiable (CQ13)", test_sensor_necessarily_instrument),
    ("Individual that is both Sensor and Actuator is inconsistent (CQ8)", test_sensor_and_actuator_inconsistent),
    ("Loop with controller, sensor and actuator is a CompleteControlLoop", test_complete_loop_classified),
    ("Loop with no recorded actuator is not classified complete (open world)", test_missing_actuator_not_classified),
    ("Two unnamed-distinct controllers on one loop are merged, not rejected", test_two_controllers_merged),
    ("Two controllers declared different on one loop are inconsistent", test_two_distinct_controllers_inconsistent),
]


def main():
    failures = 0
    print("| Reasoning test | Result | Evidence |")
    print("|---|---|---|")
    for title, test in TESTS:
        ok, evidence = test()
        failures += not ok
        print(f"| {title} | {'PASS' if ok else 'FAIL'} | {evidence} |")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
