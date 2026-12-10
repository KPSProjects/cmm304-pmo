"""
Run the HermiT reasoner over PMO and report what it infers.

This is the automated version of starting the reasoner in Protege, so the
results can be repeated and pasted into the write-ups (Topic 8: Owlready2
comes with HermiT built in).

What it does, step by step:
  1. Loads pmo.ttl, alignments.ttl and the data file (kg.ttl by default)
     with rdflib and merges them into one graph.
  2. Removes the owl:imports lines and declares the few SOSA terms PMO uses,
     so the check works offline without downloading SOSA from w3.org.
  3. Saves the merged graph as N-Triples, because Owlready2 cannot read
     Turtle (Topic 8, slide 22).
  4. Runs HermiT: first a consistency check, then classification of every
     individual and inference of property values.
  5. Prints the members of each defined class and other key inferences.

Run:  python check_reasoning.py
      python check_reasoning.py --data reasoning-demo.ttl
"""

import argparse
import os
import tempfile
import time
from pathlib import Path

import rdflib
from rdflib import OWL, RDF, URIRef
from owlready2 import (
    OwlReadyInconsistentOntologyError,
    default_world,
    get_ontology,
    sync_reasoner,
)

import owlready2  # noqa: E402

# Use a specific Java (for example the one bundled with Protege) when JAVA_EXE is set.
if os.environ.get("JAVA_EXE"):
    owlready2.JAVA_EXE = os.environ["JAVA_EXE"]

HERE = Path(__file__).parent
PMO = "https://kpsprojects.github.io/cmm304-pmo/pmo#"
SOSA = "http://www.w3.org/ns/sosa/"

DEFINED_CLASSES = [
    "EquipmentWithHighPriorityAlarm", "MonitoredEquipment", "CompleteControlLoop", "TemperatureLoop",
    "HighPriorityAlarm", "HighTemperatureReading", "TemperatureSensor",
    "PressureSensor", "FlowSensor", "LevelSensor", "Analyser",
]


def declare_sosa(g):
    """Drop owl:imports and declare the SOSA terms PMO uses, so reasoning works offline."""
    g.remove((None, OWL.imports, None))
    for c in ("Sensor", "Actuator", "Observation", "ObservableProperty", "FeatureOfInterest"):
        g.add((URIRef(SOSA + c), RDF.type, OWL.Class))
    for p in ("observes", "madeBySensor", "observedProperty"):
        g.add((URIRef(SOSA + p), RDF.type, OWL.ObjectProperty))
    for p in ("hasSimpleResult", "resultTime"):
        g.add((URIRef(SOSA + p), RDF.type, OWL.DatatypeProperty))
    return g


def merged_graph(data_file):
    g = rdflib.Graph()
    for name in ("pmo.ttl", "alignments.ttl"):
        g.parse(HERE / name)
    g.parse(data_file)
    return declare_sosa(g)


def name_of(entity):
    labels = getattr(entity, "label", None)
    return str(labels[0]) if labels else entity.name


def main():
    parser = argparse.ArgumentParser(description="Classify PMO data with HermiT.")
    parser.add_argument("--data", default=str(HERE / "kg.ttl"))
    args = parser.parse_args()

    g = merged_graph(args.data)
    with tempfile.NamedTemporaryFile(suffix=".nt", delete=False) as tmp:
        g.serialize(destination=tmp.name, format="nt")
    # Pass an open file: Owlready2 turns file:///C:/... into an invalid path on Windows.
    with open(tmp.name, "rb") as source:
        onto = get_ontology(Path(tmp.name).as_uri()).load(fileobj=source)

    start = time.time()
    try:
        with onto:
            sync_reasoner(infer_property_values=True, debug=0)
    except OwlReadyInconsistentOntologyError:
        print("INCONSISTENT: the reasoner found a contradiction. Open the file in Protege "
              "and use 'Explain inconsistent ontology' to see which statements clash.")
        return
    print(f"Consistent. HermiT finished in {time.time() - start:.1f} seconds.")
    print(f"Unsatisfiable classes: {[c.name for c in default_world.inconsistent_classes()] or 'none'}\n")

    for cls_name in DEFINED_CLASSES:
        cls = default_world[PMO + cls_name]
        members = sorted(name_of(i) for i in cls.instances())
        shown = members if len(members) <= 6 else members[:6] + [f"... and {len(members) - 6} more"]
        print(f"{cls_name} ({len(members)}): {', '.join(shown) if shown else 'none'}")

    equipment = set(default_world[PMO + "Equipment"].instances())
    monitored = set(default_world[PMO + "MonitoredEquipment"].instances())
    loops = set(default_world[PMO + "ControlLoop"].instances())
    complete = set(default_world[PMO + "CompleteControlLoop"].instances())
    print("\nEquipment with no sensor (not provable as monitored):",
          ", ".join(sorted(name_of(e) for e in equipment - monitored)) or "none")
    print("Control loops not provably complete:",
          ", ".join(sorted(name_of(l) for l in loops - complete)) or "none")


if __name__ == "__main__":
    main()
