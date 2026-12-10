"""
Connection to the Fuseki triplestore.

Fuseki exposes three addresses for the "pmo" dataset (see fuseki/config.ttl):
  /pmo/query   SPARQL queries (read)
  /pmo/update  SPARQL updates (write, sent with POST)
  /pmo/data    Graph Store Protocol (load or download a whole named graph)

Queries and updates go through SPARQLWrapper (Topic 8). Whole graphs are
moved with plain HTTP requests, as the Graph Store Protocol defines.

The dataset holds three named graphs:
  ONTOLOGY  pmo.ttl and alignments.ttl (never changed by the app)
  DATA      the plant individuals; every create, update and delete goes here
  INFERRED  triples added by the reasoner; wiped and rebuilt after each edit
Fuseki's union default graph lets queries read all three at once.
"""

import os
import re

import requests
from rdflib import Graph
from SPARQLWrapper import JSON, POST, SPARQLWrapper

FUSEKI = os.environ.get("FUSEKI_URL", "http://localhost:3030/pmo").rstrip("/")
BASE = "https://kpsprojects.github.io/cmm304-pmo/graph/"
ONTOLOGY = BASE + "ontology"
DATA = BASE + "data"
INFERRED = BASE + "inferred"

PREFIXES = """
PREFIX pmo:  <https://kpsprojects.github.io/cmm304-pmo/pmo#>
PREFIX tep:  <https://kpsprojects.github.io/cmm304-pmo/tep#>
PREFIX sosa: <http://www.w3.org/ns/sosa/>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>
PREFIX qudt: <http://qudt.org/schema/qudt/>
"""
TIMEOUT = 20


def _reader():
    sparql = SPARQLWrapper(FUSEKI + "/query")
    sparql.setTimeout(TIMEOUT)
    return sparql


def select(query):
    """Run a SELECT query and return a list of plain dictionaries.

    The outer SELECT is made DISTINCT: a pattern such as ?x a/rdfs:subClassOf* pmo:Equipment
    matches once per class the resource belongs to, which would repeat rows in the pages.
    """
    sparql = _reader()
    query = re.sub(r"^(\s*)SELECT(?!\s+DISTINCT)", r"\1SELECT DISTINCT", query, count=1, flags=re.I)
    sparql.setQuery(PREFIXES + query)
    sparql.setReturnFormat(JSON)
    data = sparql.query().convert()
    return [{k: v["value"] for k, v in row.items()} for row in data["results"]["bindings"]]


def ask(query):
    sparql = _reader()
    sparql.setQuery(PREFIXES + query)
    sparql.setReturnFormat(JSON)
    return bool(sparql.query().convert()["boolean"])


def graph_query(query):
    """Run a CONSTRUCT or DESCRIBE query and return an rdflib Graph."""
    sparql = _reader()
    sparql.setQuery(PREFIXES + query)
    result = sparql.queryAndConvert()
    return result if isinstance(result, Graph) else Graph()


def raw_query(query, accept):
    """Pass a query straight through and return the response text (for the console downloads)."""
    response = requests.post(FUSEKI + "/query", data={"query": query},
                             headers={"Accept": accept}, timeout=TIMEOUT)
    response.raise_for_status()
    return response.text


def update(statement):
    """Run a SPARQL Update. One request is one atomic transaction in Fuseki."""
    sparql = SPARQLWrapper(FUSEKI + "/update")
    sparql.setTimeout(TIMEOUT)
    sparql.setMethod(POST)
    sparql.setQuery(PREFIXES + statement)
    sparql.query()


def get_graph(graph_iri):
    response = requests.get(FUSEKI + "/data", params={"graph": graph_iri},
                            headers={"Accept": "text/turtle"}, timeout=60)
    response.raise_for_status()
    return Graph().parse(data=response.text, format="turtle")


def put_graph(graph_iri, graph):
    """Replace a whole named graph (Graph Store Protocol PUT)."""
    response = requests.put(FUSEKI + "/data", params={"graph": graph_iri},
                            data=graph.serialize(format="turtle").encode("utf-8"),
                            headers={"Content-Type": "text/turtle; charset=utf-8"}, timeout=120)
    response.raise_for_status()


def available():
    """True when Fuseki answers at all (the dataset may still be empty)."""
    try:
        ask("ASK {}")
        return True
    except Exception:
        return False


def has_data():
    """True when the dataset holds at least one triple."""
    try:
        return ask("ASK { ?s ?p ?o }")
    except Exception:
        return False
