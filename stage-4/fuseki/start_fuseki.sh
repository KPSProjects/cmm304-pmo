#!/bin/sh
# Starts Apache Jena Fuseki 4.10 with the PMO configuration (config.ttl). Needs Java 11 or later.
cd "$(dirname "$0")"
export FUSEKI_HOME="$(pwd)/apache-jena-fuseki-4.10.0"
export FUSEKI_BASE="$(pwd)/run"
# useragent/pmo-useragent.jar gives federated (SERVICE) calls a descriptive User-Agent:
# Wikidata refuses the default "Java-http-client" name.
java -cp "$FUSEKI_HOME/fuseki-server.jar:$(pwd)/useragent/pmo-useragent.jar" org.apache.jena.fuseki.cmd.FusekiCmd --config=config.ttl
