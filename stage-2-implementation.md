# Stage 2: Implementation

## 1. Construction

FAIR metadata in [`pmo.ttl`](stage-2/pmo.ttl) (OWL 2 DL):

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

HermiT: graph consistent ([output](stage-2/evidence/reasoning-kg.txt)):

| Defined class | Inferred members |
|---|---|
| EquipmentWithHighPriorityAlarm | Reactor 1 |
| CompleteControlLoop | 6 of 7 (recycle loop: no actuator) |
| MonitoredEquipment | 5 of 6 (cooling bundle unsensed) |
| HighTemperatureReading | 7 fault readings |
| Sensor subtypes | 23 of 24 |

![Inferred hierarchy](images/stage2-inferred-hierarchy.png)

`reasoning_tests.py` checks six expected outcomes ([output](stage-2/evidence/reasoning-tests.txt)); two controllers on a loop merge rather than clash (no unique name assumption), so SHACL guards loops.

## 3. Alignment

| Target | Justification |
|---|---|
| SOSA (Haller et al., 2019) | W3C and OGC sensing standard, light enough to import |
| DUL (Ontology Design Patterns, n.d.) | SSN's own upper ontology, kept in a separate module (Haller et al., 2019) |
| PROV-O (Lebo, Sahoo and McGuinness, 2013) | Records maintenance as a provenance activity |
| QUDT (QUDT.org, n.d.) | Shared unit identifiers; too large to import |
| schema.org (Schema.org, n.d.) | The common web vocabulary for organisations |
| DBpedia | Public identifiers for equipment and manufacturers |

Subclass links let standards-aware tools query PMO data (`sosa:Observation` queries find PMO readings); with them loaded, HermiT and the CQ checks found no unintended classifications. SKOS mappings are annotations without entailments: `exactMatch` for the same concept, `closeMatch` for near equivalents, `relatedMatch` for an association, such as TemperatureSensor and Thermometer. `owl:sameAs` is valid because each manufacturer and its DBpedia resource denote the same company; importing DBpedia data would add entailments needing verification. Only SOSA and QUDT links are in `pmo.ttl`, so it is reusable alone.

## 4. Population

[`kg.ttl`](stage-2/kg.ttl) is built by `populate.py` (rdflib):

| Data | Provenance |
|---|---|
| Units, 31 variables, base-case values, fault IDV(4) | TEP paper (Downs and Vogel, 1993) |
| Control loops | Reconstructed; the paper leaves control open |
| Readings | Simulated, with an IDV(4) episode |
| Alarm limits, maintenance, manufacturers | Illustrative |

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

Haller, A. et al. (2019) 'The modular SSN ontology: a joint W3C and OGC standard specifying the semantics of sensors, observations, sampling, and actuation', *Semantic Web*, 10(1), pp. 9-32. doi:10.3233/SW-180320.

Lebo, T., Sahoo, S. and McGuinness, D. (eds.) (2013) *PROV-O: the PROV ontology*. W3C Recommendation, 30 April. Available at: https://www.w3.org/TR/prov-o/ (Accessed: 10 December 2026).

Ontology Design Patterns (no date) *DOLCE+DnS Ultralite (DUL)*. Available at: http://www.ontologydesignpatterns.org/ont/dul/DUL.owl (Accessed: 10 December 2026).

QUDT.org (no date) *QUDT: Quantities, Units, Dimensions and Types*. Available at: https://qudt.org/ (Accessed: 10 December 2026).

Schema.org (no date) *Organization: a Schema.org type*. Available at: https://schema.org/Organization (Accessed: 10 December 2026).
