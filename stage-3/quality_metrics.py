"""
Compute structural and quality metrics for PMO.

Structural metrics follow the OntoMetrics definitions (schema metrics):
  attribute richness     = datatype properties / classes
  inheritance richness   = subclass links / classes
  relationship richness  = object properties / (object properties + subclass links)
Quality checks report coverage, understandability and succinctness.

Run:  python quality_metrics.py
"""

import csv
from pathlib import Path

from rdflib import Graph, OWL, RDF, RDFS, URIRef, BNode
from rdflib.namespace import DCTERMS, SKOS

HERE = Path(__file__).parent
ROOT = HERE.parent
PMO = "https://kpsprojects.github.io/cmm304-pmo/pmo#"


def ours(graph, kind):
    """PMO's own terms of one kind, leaving out deprecated ones so they do not inflate the metrics."""
    return {s for s in graph.subjects(RDF.type, kind) if isinstance(s, URIRef) and str(s).startswith(PMO)
            and (s, OWL.deprecated, None) not in graph}


def deprecated(graph):
    """Deprecated PMO terms, each with the term that replaces it (dcterms:isReplacedBy)."""
    found = []
    for s in sorted(graph.subjects(OWL.deprecated, None)):
        if str(s).startswith(PMO):
            replacement = graph.value(s, DCTERMS.isReplacedBy)
            new = str(replacement).split("#")[1] if replacement else "no replacement recorded"
            found.append(f"{str(s).split('#')[1]} (replaced by {new})")
    return found


def main():
    onto = Graph().parse(ROOT / "stage-2" / "pmo.ttl")
    kg = Graph().parse(ROOT / "stage-2" / "kg.ttl")
    inferred = Graph().parse(HERE / "inferred.ttl")

    classes = ours(onto, OWL.Class)
    object_props = ours(onto, OWL.ObjectProperty)
    data_props = ours(onto, OWL.DatatypeProperty)
    subclass_links = [(s, o) for s, o in onto.subject_objects(RDFS.subClassOf)
                      if s in classes and isinstance(o, URIRef)]
    defined = {s for s in classes if (s, OWL.equivalentClass, None) in onto}
    logical_axioms = sum(1 for s, p, o in onto
                         if p in (RDFS.subClassOf, OWL.equivalentClass, OWL.disjointWith, RDFS.domain,
                                  RDFS.range, OWL.inverseOf, OWL.propertyChainAxiom, RDFS.subPropertyOf,
                                  OWL.hasKey)
                         or (p == RDF.type and o in (OWL.TransitiveProperty, OWL.SymmetricProperty,
                                                     OWL.AsymmetricProperty, OWL.FunctionalProperty,
                                                     OWL.InverseFunctionalProperty, OWL.AllDisjointClasses,
                                                     OWL.AllDifferent)))

    terms = classes | object_props | data_props
    labelled = {t for t in terms if (t, RDFS.label, None) in onto}
    defined_text = {t for t in terms if (t, SKOS.definition, None) in onto}

    used = set(kg.predicates()) | set(kg.objects(None, RDF.type)) | set(inferred.objects(None, RDF.type)) \
        | set(inferred.predicates()) | set(onto.objects(None, RDF.type))
    referenced_in_axioms = {o for s, p, o in onto if isinstance(o, URIRef) and p not in (RDFS.isDefinedBy,)
                            and (s not in terms or s != o)}
    unused_classes = sorted(c.split("#")[1] for c in classes if c not in used)
    unused_props = sorted(p.split("#")[1] for p in object_props | data_props if p not in used)

    with open(ROOT / "stage-1" / "term-extraction.csv", newline="", encoding="utf-8") as f:
        harvested = list(csv.DictReader(f))
    excluded = [r for r in harvested if r["decision"].startswith("excluded")]

    lines = [
        "Structural metrics (OntoMetrics definitions)",
        f"  active classes: {len(classes)} ({len(defined)} defined, {len(classes) - len(defined)} primitive)",
        f"  deprecated classes: {len(deprecated(onto))}: {', '.join(deprecated(onto)) or 'none'}",
        "  (deprecated terms are excluded from every metric and check below)",
        f"  object properties: {len(object_props)}; datatype properties: {len(data_props)}",
        f"  logical axioms (approx.): {logical_axioms}",
        f"  attribute richness: {len(data_props) / len(classes):.2f}",
        f"  inheritance richness: {len(subclass_links) / len(classes):.2f}",
        f"  relationship richness: {len(object_props) / (len(object_props) + len(subclass_links)):.2f}",
        "",
        "Knowledge graph",
        f"  asserted triples: {len(kg)}; inferred triples: {len(inferred)}",
        f"  individuals: {len(set(kg.subjects(RDF.type, OWL.NamedIndividual)))}",
        "",
        "Quality checks",
        f"  coverage: {len(harvested) - len(excluded)} of {len(harvested)} harvested terms modelled "
        f"({len(excluded)} excluded by scope)",
        f"  understandability: {len(labelled)}/{len(terms)} active terms labelled, "
        f"{len(defined_text)}/{len(terms)} with a written definition",
        f"  succinctness: classes never instantiated or inferred: {', '.join(unused_classes) or 'none'}",
        f"  succinctness: properties never used in the data: {', '.join(unused_props) or 'none'}",
    ]
    output = "\n".join(lines)
    print(output)
    (HERE / "evidence").mkdir(exist_ok=True)
    (HERE / "evidence" / "quality-metrics.txt").write_text(output + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
