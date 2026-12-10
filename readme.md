# Process Monitoring Ontology (PMO)

CMM304 Knowledge Modelling and Reasoning coursework.

Repository: https://github.com/KPSProjects/cmm304-pmo (mark the `main` branch). Ontology documentation: https://kpsprojects.github.io/cmm304-pmo/pmo

PMO is an OWL 2 ontology and knowledge graph for live monitoring of industrial process plants: equipment, instruments, SCADA tags, observations, alarms, control loops and maintenance. It is populated with the public Tennessee Eastman Process benchmark plant and served through a Flask web application backed by Apache Jena Fuseki.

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
python validate.py            # SHACL data quality report
```

To use a real Tennessee Eastman Process dataset, save it as a CSV with columns `timestamp,tag_name,value` and run `python populate.py --readings your_file.csv`.

To browse in Protégé: File → Open → `stage-2/kg.ttl` (loads the alignments, PMO and SOSA automatically; needs internet for SOSA), then Reasoner → HermiT → Start reasoner.

To regenerate the documentation from the repository root:

```
python -m pylode stage-2/pmo.ttl -o docs/pmo/index.html
copy stage-2\pmo.ttl docs\pmo.ttl
```

## Stage 3: run the competency questions

```
cd stage-3
python materialise_inferences.py   # writes inferred.ttl (HermiT and RDFS inferences)
python run_cqs.py                  # runs the 16 CQ queries and updates stage-3-evaluation.md
python quality_metrics.py          # structural and quality metrics
```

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

If Java is not on the path, set `JAVA_EXE` to a Java executable before starting the app (the Windows scripts use the Java bundled with Protégé when it is found). Running `python load_data.py` again resets the dataset to its original state.

## Licence

Ontology and data: CC BY 4.0. Code: MIT.
