# Process Monitoring Ontology (PMO)

CMM304 Knowledge Modelling and Reasoning coursework.

Repository: https://github.com/KPSProjects/cmm304-pmo. Ontology documentation: https://kpsprojects.github.io/cmm304-pmo/pmo

PMO is an OWL 2 ontology and knowledge graph for monitoring industrial process plants, populated from the public Tennessee Eastman Process and served by a Flask application over Apache Jena Fuseki.

## Repository structure

| Path | Contents |
|---|---|
| `stage-1-specification.md`, `stage-1/` | Requirements, competency questions, glossary, conceptual model |
| `stage-2-implementation.md`, `stage-2/` | Ontology, alignments, SHACL shapes, data, population and reasoning scripts |
| `stage-3-evaluation.md`, `stage-3/` | Competency question queries and quality evaluation |
| `stage-4-webapp.md`, `stage-4/` | Flask web application |
| `reflective-statement.md` | Reflection |
| `docs/` | Ontology documentation published with GitHub Pages |
| `images/` | Screenshots |

## Prerequisites

- Python 3.11 or later
- Java 11 or later (used by Fuseki and by the HermiT reasoner in Owlready2; Protégé ships its own)
- Protégé 5.6 (optional, for browsing the ontology)

```
pip install -r requirements.txt
```

## Stage 2: build and check the knowledge graph

Run from the `stage-2` folder:

```
cd stage-2
python generate_readings.py   # writes data/readings.csv and data/alarm_journal.csv
python populate.py            # writes kg.ttl from data/*.csv
python check_reasoning.py     # HermiT consistency check and inferred classes
python reasoning_tests.py     # six expected HermiT outcomes, including two negative tests
python validate.py            # SHACL data quality report
```

To use a real Tennessee Eastman Process dataset, save it as a CSV with columns `timestamp,tag_name,value` and run `python populate.py --readings your_file.csv`.

To browse in Protégé: File → Open → `stage-2/kg.ttl` (loads the alignments, PMO and SOSA automatically; `catalog-v001.xml` points Protégé at the local files; needs internet for SOSA), then Reasoner → HermiT → Start reasoner. The Stage 2 screenshots use the DL Query and Individuals by class tabs.

The small demo files reproduce the evidence in `stage-2/evidence/`:
```
python check_reasoning.py --data inconsistency-demo.ttl    # the deliberate Sensor and Actuator clash
python validate.py --data shacl-broken-demo.ttl            # nine SHACL violations that HermiT does not detect
```
`reasoning-demo.ttl` is a small set of individuals for checking each OWL rule in Protégé; its comments list the expected inferences.

To regenerate the documentation from the repository root:

```
python -m pylode stage-2/pmo.ttl -o docs/pmo/index.html
copy stage-2\pmo.ttl docs\pmo.ttl
python -c "from rdflib import Graph; Graph().parse('stage-2/pmo.ttl').serialize('docs/pmo.owl', format='xml')"
```

The version history is recorded in the ontology header (`skos:changeNote`); deprecated terms carry `owl:deprecated` and `dcterms:isReplacedBy`.

## Stage 3: run the competency questions

```
cd stage-3
python materialise_inferences.py   # writes inferred.ttl (HermiT and RDFS inferences)
python run_cqs.py                  # runs the 16 CQs, checks each against expected_results.py, updates stage-3-evaluation.md
python mutation_tests.py           # injects nine faults and confirms each check detects its fault
python quality_metrics.py          # structural and quality metrics
```

`queries/cq12-construct.rq` is the CQ12 alarm rule written as a CONSTRUCT query; run it in the Fuseki query page (http://localhost:3030) to see the alarms it would build.

`run_cqs.py` exits with an error if any CQ fails. CQ16 reports UNAVAILABLE, never PASS, when Wikidata returns nothing.

CQ16 is federated with Wikidata. With Fuseki running (below), run `python run_cqs.py --endpoint http://localhost:3030/pmo/query` to fill in its live answer.

## Stage 4: start the triplestore and the web application

1. Download Apache Jena Fuseki 4.10.0 (https://archive.apache.org/dist/jena/binaries/apache-jena-fuseki-4.10.0.zip) and unzip it into `stage-4/fuseki/`, giving `stage-4/fuseki/apache-jena-fuseki-4.10.0/fuseki-server.jar`. Fuseki 4.10 runs on Java 11 or later.
2. Start Fuseki with the PMO configuration and leave it running:
   ```
   stage-4\fuseki\start_fuseki.bat        (Windows)
   sh stage-4/fuseki/start_fuseki.sh      (macOS or Linux)
   ```
   The dataset is served at http://localhost:3030/pmo (query, update and data endpoints).
   The script also loads `stage-4/fuseki/useragent/pmo-useragent.jar` (source alongside it), a small Jena add-on that gives federated SERVICE calls a descriptive User-Agent. Wikidata rejects Jena's default "Java-http-client" name with HTTP 403, which would leave CQ16 and the Manufacturers page without remote data.
3. Load the ontology, data and inferred graphs:
   ```
   cd stage-4
   python load_data.py
   ```
4. Start the application and open http://127.0.0.1:5000:
   ```
   run_app.bat                   (Windows)
   python -m flask --app app run (macOS or Linux, from stage-4)
   ```

5. Run the integration tests (Fuseki must be running; they use the separate in-memory dataset `pmo-test`, so the `pmo` dataset is never touched):
   ```
   cd stage-4
   python -m pytest tests -v
   ```
   The federation test is skipped, not passed, when Wikidata cannot be reached.

The User-Agent add-on is prebuilt. To rebuild it from its source with a Java Development Kit (11 or later), from `stage-4/fuseki/useragent`:
```
javac --release 11 -cp ../apache-jena-fuseki-4.10.0/fuseki-server.jar -d build src/pmo/ServiceUserAgent.java
xcopy /E /I src\META-INF build\META-INF          (Windows; cp -r src/META-INF build/ on macOS or Linux)
jar cf pmo-useragent.jar -C build .
```

If Java is not on the path, set `JAVA_EXE` to a Java executable before starting Fuseki, the reasoning scripts or the app (Protégé's bundled Java works). Running `python load_data.py` again resets the dataset to its original state.

## Licence

Ontology and data: CC BY 4.0 ([LICENSE-ontology](LICENSE-ontology)). Code: MIT ([LICENSE](LICENSE)). Tennessee Eastman Process values are cited from Downs and Vogel (1993), not relicensed.
