"""
Load PMO into Fuseki as three named graphs.

  ontology  stage-2/pmo.ttl + stage-2/alignments.ttl
  data      stage-2/kg.ttl
  inferred  stage-3/inferred.ttl (run stage-3/materialise_inferences.py first)

Each graph is replaced completely, so running this again resets the
dataset to the original state.

Run (with Fuseki running):  python load_data.py
"""

from pathlib import Path

from rdflib import Graph, OWL

import store

ROOT = Path(__file__).parent.parent


def load(files):
    g = Graph()
    for f in files:
        g.parse(ROOT / f)
    g.remove((None, OWL.imports, None))  # Fuseki does not follow imports; the graphs are loaded directly
    return g


def main():
    plan = [
        (store.ONTOLOGY, ["stage-2/pmo.ttl", "stage-2/alignments.ttl"]),
        (store.DATA, ["stage-2/kg.ttl"]),
        (store.INFERRED, ["stage-3/inferred.ttl"]),
    ]
    for graph_iri, files in plan:
        g = load(files)
        store.put_graph(graph_iri, g)
        print(f"Loaded {len(g):>5} triples into {graph_iri}")
    print("Done. Check with:", store.FUSEKI + "/query")


if __name__ == "__main__":
    main()
