"""
Check the knowledge graph against the SHACL data quality rules.

What it does, step by step:
  1. Loads the data (kg.ttl by default) and the rules (shapes.ttl).
  2. Loads pmo.ttl and alignments.ttl as the ontology, so subclass
     knowledge is used: for example a control valve counts as an actuator.
  3. Runs pyshacl with RDFS inference and prints every problem found,
     grouped by severity (Violation means wrong, Warning means worth a look).
  4. Optionally saves the full report as Turtle with --report.

Run:  python validate.py
      python validate.py --data some_other_data.ttl --report report.ttl
Exit code is 0 when there are no violations (warnings are allowed).
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, Namespace
from rdflib.namespace import RDF, RDFS

HERE = Path(__file__).parent
SH = Namespace("http://www.w3.org/ns/shacl#")


def short(node, graph):
    """Show a readable label when there is one, otherwise the end of the address."""
    for _, _, value in graph.triples((node, RDFS.label, None)):
        return str(value)
    text = str(node)
    return text.split("#")[-1].split("/")[-1]


def main():
    parser = argparse.ArgumentParser(description="Validate PMO data with SHACL.")
    parser.add_argument("--data", default=str(HERE / "kg.ttl"))
    parser.add_argument("--shapes", default=str(HERE / "shapes.ttl"))
    parser.add_argument("--report", help="save the full validation report to this Turtle file")
    args = parser.parse_args()

    data = Graph().parse(args.data)
    shapes = Graph().parse(args.shapes)
    ontology = Graph()
    for name in ("pmo.ttl", "alignments.ttl"):
        ontology.parse(HERE / name)

    conforms, report, _ = validate(
        data,
        shacl_graph=shapes,
        ont_graph=ontology,
        inference="rdfs",
        advanced=True,
        allow_warnings=True,
    )

    results = list(report.subjects(RDF.type, SH.ValidationResult))
    severities = Counter(short(report.value(r, SH.resultSeverity), report) for r in results)
    print(f"Data: {Path(args.data).name}")
    print(f"Conforms (no violations): {conforms}")
    print(f"Results: {len(results)} " + ", ".join(f"{k}: {v}" for k, v in sorted(severities.items())))
    for r in sorted(results, key=lambda r: str(report.value(r, SH.resultSeverity))):
        severity = short(report.value(r, SH.resultSeverity), report)
        focus = short(report.value(r, SH.focusNode), data)
        message = report.value(r, SH.resultMessage)
        print(f"  [{severity}] {focus}: {message}")

    if args.report:
        report.serialize(destination=args.report, format="turtle")
        print(f"Full report saved to {args.report}")

    sys.exit(0 if conforms else 1)


if __name__ == "__main__":
    main()
