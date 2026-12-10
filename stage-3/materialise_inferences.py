"""
Save everything the reasoner infers as a separate RDF file.

Why: a triplestore such as Fuseki does not run HermiT. Keeping the
inferred triples in their own file (and their own named graph in
Fuseki) lets every query run with and without reasoning, and shows
exactly what reasoning added. The web application calls infer()
after every edit to rebuild that graph.

What infer() does, step by step:
  1. Declares the SOSA terms PMO uses, so it works offline.
  2. Runs HermiT through Owlready2 to classify individuals and infer
     property values (inverse, transitive, symmetric, chains).
  3. Applies RDFS rules with owlrl so every individual also gets its
     superclasses (for example a control valve is also an actuator).
  4. Keeps only new triples about PMO classes and plant individuals.

Run:  python materialise_inferences.py    (writes inferred.ttl)
"""

import sys
import tempfile
from pathlib import Path

import owlrl
from owlready2 import World, sync_reasoner
from rdflib import BNode, Graph, Literal, OWL, RDF, RDFS

HERE = Path(__file__).parent
STAGE2 = HERE.parent / "stage-2"
sys.path.insert(0, str(STAGE2))
from check_reasoning import declare_sosa, merged_graph  # noqa: E402

PMO = "https://kpsprojects.github.io/cmm304-pmo/pmo#"
TEP = "https://kpsprojects.github.io/cmm304-pmo/tep#"
SKIP_OBJECTS = (OWL.Thing, RDFS.Resource, OWL.NamedIndividual, OWL.Class, RDFS.Class)


def useful(s, p, o):
    """Keep inferred triples that say something about PMO terms or plant individuals."""
    if isinstance(s, BNode) or isinstance(o, BNode) or s == o:
        return False
    if not (str(s).startswith(PMO) or str(s).startswith(TEP)):
        return False
    if o in SKIP_OBJECTS or p == RDFS.subPropertyOf:
        return False
    return not str(p).startswith(str(OWL)) or p == OWL.sameAs


def infer(asserted):
    """Return a graph holding only what HermiT and RDFS rules add to the asserted graph."""
    asserted = declare_sosa(asserted)
    world = World()
    with tempfile.NamedTemporaryFile(suffix=".nt", delete=False) as tmp:
        asserted.serialize(destination=tmp.name, format="nt")
    # Pass an open file: Owlready2 turns file:///C:/... into an invalid path on Windows.
    with open(tmp.name, "rb") as source:
        onto = world.get_ontology(Path(tmp.name).as_uri()).load(fileobj=source)
    with onto:
        sync_reasoner(world, infer_property_values=True, debug=0)

    combined = Graph()
    for triple in world.as_rdflib_graph():
        combined.add(triple)
    for triple in asserted:
        combined.add(triple)
    owlrl.DeductiveClosure(owlrl.RDFS_Semantics, axiomatic_triples=False,
                           datatype_axioms=False).expand(combined)
    world.close()

    inferred = Graph()
    inferred.bind("pmo", PMO)
    inferred.bind("tep", TEP)
    for s, p, o in combined:
        if (s, p, o) in asserted:
            continue
        if isinstance(o, Literal) and p != RDF.type and (s, p, None) in asserted:
            continue  # same value in a different literal form
        if useful(s, p, o):
            inferred.add((s, p, o))
    return inferred


def main():
    inferred = infer(merged_graph(STAGE2 / "kg.ttl"))
    out = HERE / "inferred.ttl"
    inferred.serialize(destination=out, format="turtle")
    types = len(list(inferred.triples((None, RDF.type, None))))
    print(f"Wrote {out}: {len(inferred)} inferred triples ({types} class memberships)")


if __name__ == "__main__":
    main()
