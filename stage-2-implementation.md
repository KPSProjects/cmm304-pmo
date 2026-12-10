# Stage 2: Implementation

## 1. Construction

[`pmo.ttl`](stage-2/pmo.ttl) is OWL 2 DL and imports SOSA. FAIR metadata:

| Aim | Annotation |
|---|---|
| Versioning | `owl:versionIRI`, `owl:versionInfo` 0.3.0, `owl:priorVersion` |
| Licence, authorship | `dcterms:license` CC BY 4.0, `dcterms:creator` |
| Provenance | `dcterms:source` for TEP, ISA-5.1, ISA-95 |
| Findability | `vann:preferredNamespacePrefix`; [HTML documentation](docs/pmo/index.html) |

## 2. Axioms and Reasoning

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
| Nested existential | `EquipmentWithHighPriorityAlarm ≡ Equipment and (hasAlarm some HighPriorityAlarm)` | [query](images/stage2-dl-query-high-priority-alarm.png) |
| Disjointness | Sensor, Actuator, Controller; Equipment and Instrument | [explanation](images/stage2-inconsistency-explanation.png) |

HermiT finds the full graph consistent ([output](stage-2/evidence/reasoning-kg.txt)):

| Defined class | Inferred members |
|---|---|
| EquipmentWithHighPriorityAlarm | Reactor 1 |
| CompleteControlLoop | 6 of 7 (recycle loop lacks an actuator) |
| MonitoredEquipment | 5 of 6 (cooling bundle unsensed) |
| HighTemperatureReading | 7 fault readings |
| Sensor subtypes | 23 of 24 (power has no subtype) |

![Inferred hierarchy](images/stage2-inferred-hierarchy.png)

`reasoning_tests.py` checks six expected outcomes ([output](stage-2/evidence/reasoning-tests.txt)). Two are negative: a loop missing its actuator is not classified complete (open world), and two controllers on one loop are merged, not flagged (no unique name assumption). SHACL therefore guards loops.

## 3. Alignment

[`alignments.ttl`](stage-2/alignments.ttl) holds subclass links to DUL, PROV-O and schema.org, which the reasoner uses, and 14 SKOS mappings to DBpedia, which it ignores. Manufacturers are `owl:sameAs` DBpedia resources, but CQ16 federates through their `rdfs:seeAlso` Wikipedia articles.

## 4. Population

`populate.py` converts CSV files into [`kg.ttl`](stage-2/kg.ttl) with rdflib. Provenance varies:

| Data | Provenance |
|---|---|
| Units, 31 variables, base-case values, fault IDV(4) | TEP paper (Downs and Vogel, 1993) |
| Control loops | Reconstructed: the paper leaves control design open |
| Readings | Simulated at TEP's 3-minute interval, with an IDV(4) episode |
| Alarm limits, maintenance, manufacturers | Illustrative |
| Manufacturer headquarters | Wikidata, at query time |

| Individuals | Count |
|---|---|
| Plant, areas, equipment | 11 |
| Sensors, valves, controllers, tags | 69 |
| Control loops, alarm limits | 21 |
| Observations, alarms | 988 |
| Faults, maintenance, manufacturers | 12 |
| Observable properties, units | 32 |

## References

Downs, J.J. and Vogel, E.F. (1993) 'A plant-wide industrial process control problem', *Computers & Chemical Engineering*, 17(3), pp. 245-255. doi:10.1016/0098-1354(93)80018-I.
