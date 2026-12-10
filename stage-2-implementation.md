# Stage 2: Formalisation, Implementation and Population

Abbreviations are listed in [Stage 1](stage-1-specification.md#abbreviations-and-namespace-prefixes). New here: **SHACL** (Shapes Constraint Language, W3C rules that check data completeness), **ETL** (Extract, Transform, Load), **CSV** (Comma-Separated Values).

| Artefact (in `stage-2/`) | Purpose |
|---|---|
| `pmo.ttl` | Ontology: 47 classes (13 defined), 25 object and 7 datatype properties |
| `alignments.ttl` | Mappings to external ontologies and DBpedia |
| `data/*.csv`, `generate_readings.py`, `populate.py` | Source data and ETL script producing `kg.ttl` |
| `kg.ttl` | Knowledge graph: 1,133 individuals, 8,677 triples |
| `shapes.ttl`, `validate.py` | SHACL data quality rules (results in Stage 3) |
| `check_reasoning.py` | Repeatable HermiT classification via Owlready2 |
| `reasoning-demo.ttl`, `inconsistency-demo.ttl` | Small files used for the screenshots below |

## 1. Ontology Construction

PMO is written in OWL 2 DL and imports SOSA. Every term has an English label and definition, with synonyms from Stage 1 as alternative labels. Header metadata supports FAIR publication:

| Requirement | Implementation |
|---|---|
| Identity and versioning | Ontology IRI, `owl:versionIRI`, `owl:versionInfo` 0.2.0, `owl:priorVersion` |
| Authorship and licence | `dcterms:creator`, `dcterms:created`, `dcterms:license` CC BY 4.0 |
| Provenance | `dcterms:source` for TEP, ISA-5.1 and ISA-95 |
| Findability | `vann:preferredNamespacePrefix`; HTML documentation in [`docs/`](docs/pmo/index.html) for GitHub Pages |

## 2. Axiomatisation and Reasoning

| Construct | PMO axiom | Evidence |
|---|---|---|
| Transitive, inverse | `isPartOf`; `hasInstrument` / `isAttachedTo` | [Reactor 1](images/stage2-reactor1-inferences.png) |
| Symmetric | `isConnectedTo` | [Condenser 1](images/stage2-symmetric.png) |
| Asymmetric, inverse functional, key | `hasInstrument`; `hasTag`; Tag key `hasTagName` | `pmo.ttl` |
| Subproperty, property chain | `observes` ⊑ `sosa:observes`; `hasInstrument o observes → monitorsProperty` | [sensor](images/stage2-sensor-classified.png) |
| Existential | `TemperatureSensor ≡ Sensor and (observes some Temperature)` | [sensor](images/stage2-sensor-classified.png) |
| hasValue, enumeration | `HighPriorityAlarm ≡ Alarm and (hasPriority value HighPriority)`; `AlarmPriority ≡ {High, Medium, Low}` | [alarm](images/stage2-alarm-priority.png) |
| Qualified cardinality | `CompleteControlLoop`: exactly 1 controller, min 1 sensor and actuator | [loop](images/stage2-control-loop.png), [query](images/stage2-dl-query-complete-loops.png) |
| Universal | `TemperatureLoop ⊑ loopSensor only TemperatureSensor` | [loop](images/stage2-control-loop.png) |
| Datatype restriction | `HighTemperatureReading`: temperature with value > 130.0 | [reading](images/stage2-high-reading.png) |
| Nested existential | `CriticalAsset ≡ Equipment and (hasAlarm some HighPriorityAlarm)` | [query](images/stage2-dl-query-critical-assets.png) |
| Disjointness | Sensor, Actuator, Controller; Equipment and Instrument | [explanation](images/stage2-inconsistency-explanation.png) |

HermiT classifies the full graph as consistent in about 12 seconds ([output](stage-2/evidence/reasoning-kg.txt)):

| Defined class | Inferred members |
|---|---|
| CriticalAsset | Reactor 1 |
| CompleteControlLoop | 6 of 7 loops (recycle compressor loop lacks an actuator) |
| MonitoredEquipment | 5 of 6 (cooling bundle has no sensor) |
| HighTemperatureReading | 7 readings during the fault |
| Sensor subtypes | 23 of 24 sensors (power is not one of the five property types) |

![Inferred hierarchy](images/stage2-inferred-hierarchy.png)

Consistency checking caught two problems. The deliberate Sensor and Actuator clash is explained by its three conflicting axioms (above). Unplanned, HermiT rejected `xsd:date`, which is outside the OWL 2 datatype map, so `performedAt` uses `xsd:dateTime`.

## 3. External Alignment

| Target | Mapping | Strategy and reason |
|---|---|---|
| SOSA/SSN | `rdfs:subClassOf` for Sensor, Actuator, Observation, ObservableProperty, Equipment | Import: shared W3C sensor semantics |
| DUL | PhysicalAsset, Alarm, MaintenanceEvent, Manufacturer | Link: upper-level grounding, matching SSN's own alignment |
| PROV-O, schema.org | MaintenanceEvent ⊑ `prov:Activity`; Manufacturer ⊑ `schema:Organization` | Link: provenance and web interoperability |
| DBpedia | 14 SKOS mappings, for example Reactor `closeMatch` Chemical reactor | Annotate: meanings overlap but are not identical, so no reasoning impact |
| DBpedia, Wikipedia | Manufacturer `owl:sameAs` DBpedia resource | Entry point for Wikidata federation in Stage 4 |

## 4. Knowledge Graph Population

Plant structure, variables and normal values come from the TEP paper, held in CSV files. `generate_readings.py` simulates two hours of 3-minute readings with an IDV(4) cooling water fault; `populate.py` converts everything to RDF with rdflib. Replacing `readings.csv` with real TEP data and rerunning rebuilds the graph unchanged.

| Individuals | Count |
|---|---|
| Plant, areas, equipment | 11 |
| Sensors, valves, controllers, tags | 69 |
| Control loops, alarm limits | 21 |
| Observations, alarms | 988 |
| Faults, maintenance, manufacturers | 12 |
| Observable properties, units | 32 |

Rebuild commands are in the [readme](readme.md).
