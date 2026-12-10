"""
Run every competency question (CQ) query and write the results into
stage-3-evaluation.md.

What it does, step by step:
  1. Builds two graphs with rdflib:
       asserted: pmo.ttl + alignments.ttl + kg.ttl (what the files state)
       reasoned: the same plus inferred.ttl (what HermiT adds)
  2. Runs each query in queries/ against both graphs and counts the answers,
     to show which CQs depend on reasoning.
  3. Fills the {{ARTICLES}} placeholder in the federated query (CQ16) from the
     local graph, then sends it; this part needs internet access.
  4. Writes the queries, result tables and comparison between the
     CQ-RESULTS markers in stage-3-evaluation.md.

With --endpoint, the federated query (CQ16) is sent to a running Fuseki
dataset through SPARQLWrapper (Topic 8), which calls Wikidata for it; all
other queries still run locally so the comparison is kept.

Run:  python run_cqs.py
      python run_cqs.py --endpoint http://localhost:3030/pmo/query
"""

import argparse
import re
from pathlib import Path

from rdflib import Graph, Literal, URIRef

HERE = Path(__file__).parent
ROOT = HERE.parent
STAGE2 = ROOT / "stage-2"
REPORT = ROOT / "stage-3-evaluation.md"
START, END = "<!-- CQ-RESULTS-START -->", "<!-- CQ-RESULTS-END -->"
MAX_ROWS = 8

TITLES = {
    1: "Types of sensor", 2: "Sensors on Reactor 1", 3: "Property and unit of a sensor",
    4: "Equipment in the reaction area", 5: "Latest value of a tag",
    6: "High priority alarms in a time window", 7: "Critical assets",
    8: "Can a sensor also be an actuator?", 9: "Sensors per process area",
    10: "Incomplete control loops", 11: "Equipment with no sensor",
    12: "Readings above their high limit", 13: "Is every sensor an instrument?",
    14: "Maintenance after high priority alarms", 15: "Fault behind each alarm",
    16: "Manufacturer country (federated with Wikidata)",
}


def load_graphs():
    asserted = Graph()
    for f in ("pmo.ttl", "alignments.ttl", "kg.ttl"):
        asserted.parse(STAGE2 / f)
    reasoned = Graph()
    for triple in asserted:
        reasoned.add(triple)
    reasoned.parse(HERE / "inferred.ttl")
    return asserted, reasoned


def fill_articles(query, graph):
    if "{{ARTICLES}}" not in query:
        return query
    articles = sorted({str(o) for o in graph.objects(None, URIRef("http://www.w3.org/2000/01/rdf-schema#seeAlso"))
                       if "wikipedia.org" in str(o)})
    return query.replace("{{ARTICLES}}", " ".join(f"<{a}>" for a in articles))


def show(value):
    if value is None:
        return ""
    if isinstance(value, URIRef):
        return str(value).split("#")[-1].split("/")[-1]
    if isinstance(value, Literal):
        return str(value)
    return str(value)


def run_local(graph, query):
    result = graph.query(query)
    if result.type == "ASK":
        return "ASK", bool(result.askAnswer), []
    if result.type == "CONSTRUCT":
        return "CONSTRUCT", len(result.graph), []
    variables = [str(v) for v in result.vars]
    rows = [[show(row[v]) for v in variables] for row in result]
    return "SELECT", variables, rows


def run_endpoint(endpoint, query):
    from SPARQLWrapper import JSON, SPARQLWrapper
    sparql = SPARQLWrapper(endpoint)
    sparql.setQuery(query)
    sparql.setReturnFormat(JSON)
    data = sparql.query().convert()
    if "boolean" in data:
        return "ASK", data["boolean"], []
    variables = data["head"]["vars"]
    rows = [[show(URIRef(b[v]["value"]) if b.get(v, {}).get("type") == "uri" else b.get(v, {}).get("value"))
             for v in variables] for b in data["results"]["bindings"]]
    return "SELECT", variables, rows


def table(variables, rows):
    if not rows:
        return "| Result |\n|---|\n| none |"
    lines = ["| " + " | ".join(variables) + " |", "|" + "---|" * len(variables)]
    for r in rows[:MAX_ROWS]:
        lines.append("| " + " | ".join(r) + " |")
    if len(rows) > MAX_ROWS:
        lines.append(f"| ... {len(rows) - MAX_ROWS} more rows |" + " |" * (len(variables) - 1))
    return "\n".join(lines)


def count(kind, value, rows):
    return str(value).lower() if kind == "ASK" else str(len(rows))


def strip_prefixes(query):
    return "\n".join(l for l in query.splitlines() if not l.startswith("PREFIX")).strip()


def main():
    parser = argparse.ArgumentParser(description="Run the CQ queries.")
    parser.add_argument("--endpoint", help="Fuseki query endpoint used for the federated query (CQ16)")
    args = parser.parse_args()

    asserted, reasoned = load_graphs()

    sections, comparison = [], []
    for n in range(1, 17):
        query = (HERE / "queries" / f"cq{n:02d}.rq").read_text(encoding="utf-8")
        query = fill_articles(query, asserted)
        try:
            if args.endpoint and "SERVICE" in query:
                kind_a, value_a, rows_a = run_local(asserted, query)
                kind, value, rows = run_endpoint(args.endpoint, query)
                before = count(kind_a, value_a, rows_a)
            else:
                kind_a, value_a, rows_a = run_local(asserted, query)
                kind, value, rows = run_local(reasoned, query)
                before = count(kind_a, value_a, rows_a)
            after = count(kind, value, rows)
            body = f"| ASK result |\n|---|\n| {str(value).lower()} |" if kind == "ASK" else table(value, rows)
        except Exception as error:  # network or endpoint problems
            before = after = "error"
            body = f"| Not run |\n|---|\n| {type(error).__name__}: needs internet access to Wikidata |"
        comparison.append(f"| CQ{n} | {TITLES[n]} | {before} | {after} |")
        sections.append(f"```sparql\n{strip_prefixes(query)}\n```\n\n{body}\n")
        print(f"CQ{n:>2}: asserted {before:>5}  reasoned {after:>5}")

    prefixes = "\n".join(l for l in (HERE / "queries" / "cq01.rq").read_text().splitlines() if l.startswith("PREFIX"))
    block = "\n".join([
        START,
        "| CQ | Question | Answers without reasoning | Answers with reasoning |",
        "|---|---|---|---|",
        *comparison,
        "",
        f"```sparql\n# Prefixes shared by all queries (CQ16 adds schema: and wdt:)\n{prefixes}\n```",
        "",
        *sections,
        END,
    ])
    text = REPORT.read_text(encoding="utf-8")
    if START in text:
        text = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda m: block, text, flags=re.S)
    else:
        text = text.rstrip() + "\n\n" + block + "\n"
    REPORT.write_text(text, encoding="utf-8")
    print(f"Results written to {REPORT}")


if __name__ == "__main__":
    main()
