# Stage 1: Specification

**Ontology:** Process Monitoring Ontology (PMO)
**Domain:** Live monitoring of industrial process plants, inspired by the process monitoring work of Nestling Engineering (named with permission). The ontology models the general domain; no Nestling data is included.
**Reference plant:** Tennessee Eastman Process (TEP), a public benchmark chemical plant (Downs and Vogel, 1993). No client or proprietary data is used.

---

## Abbreviations and Namespace Prefixes

Every shortened term used in this document is listed here before it appears.

| Abbreviation | Full name | Plain meaning |
|---|---|---|
| PMO | Process Monitoring Ontology | The ontology built in this project |
| TEP | Tennessee Eastman Process | A public benchmark model of a chemical plant, used as the data source |
| SCADA | Supervisory Control and Data Acquisition | Software that collects live plant readings and shows them to operators |
| ORSD | Ontology Requirements Specification Document | States what the ontology must cover, for whom and why |
| CQ | Competency Question | A question the finished ontology must be able to answer |
| CLaRO | Controlled language for authoring competency questions | Fixed sentence templates for writing competency questions (Keet, Mahlaza and Antia, 2019) |
| MoSCoW | Must have, Should have, Could have, Won't have | Priority labels for requirements |
| NFR | Non-Functional Requirement | A quality the ontology must have, rather than a question it answers |
| LOT | Linked Open Terms | An ontology engineering methodology designed for industry |
| OWL | Web Ontology Language | The W3C language for writing ontologies with logical rules |
| OWL 2 DL | OWL 2 Description Logic profile | The version of OWL that a reasoner is guaranteed to handle |
| RDF | Resource Description Framework | Stores facts as subject, predicate, object triples |
| RDFS | RDF Schema | Adds classes, subclasses, domain and range to RDF |
| SKOS | Simple Knowledge Organization System | A vocabulary for labels and loose "close match" links between terms |
| IRI | Internationalised Resource Identifier | A web address that uniquely names a thing |
| FAIR | Findable, Accessible, Interoperable, Reusable | Principles for publishing data and ontologies |
| W3C | World Wide Web Consortium | The body that publishes web standards such as RDF and OWL |
| OGC | Open Geospatial Consortium | Standards body that co-published SOSA and SSN with the W3C |
| SOSA | Sensor, Observation, Sample, and Actuator | W3C core ontology for sensors and their readings |
| SSN | Semantic Sensor Network ontology | The full W3C sensor ontology that SOSA belongs to |
| QUDT | Quantities, Units, Dimensions and Types | A standard catalogue of units of measure |
| DUL | DOLCE+DnS Ultralite | A lightweight upper-level ontology (DOLCE: Descriptive Ontology for Linguistic and Cognitive Engineering; DnS: Descriptions and Situations) |
| PROV-O | Provenance Ontology | W3C ontology for recording where data came from |
| ODP | Ontology Design Pattern | A reusable modelling solution, like a software design pattern |
| ISA | International Society of Automation | Publishes industrial automation standards |
| ISA-5.1 | ISA standard 5.1, Instrumentation Symbols and Identification | Defines instrument tag letters, for example T for temperature |
| ISA-95 | ISA standard 95 (also IEC 62264), Enterprise Control System Integration | Defines the plant hierarchy: enterprise, site, area, unit |
| IEC | International Electrotechnical Commission | International standards body |
| IEC 61511 | Functional safety standard for the process industry | Covers safety shutdown systems (out of scope) |
| HAZOP | Hazard and Operability study | A formal safety review (out of scope) |
| PLC | Programmable Logic Controller | The industrial computer that runs control logic (out of scope) |
| XMEAS | TEP measured variable | A numbered sensor reading in TEP, for example XMEAS(9) is reactor temperature |
| XMV | TEP manipulated variable | A numbered valve or setting the controller can change, for example XMV(10) |
| IDV | TEP disturbance variable | A numbered fault scenario, for example IDV(4) |
| CC BY 4.0 | Creative Commons Attribution 4.0 licence | Anyone may reuse the work if they credit the author |

| Prefix | Namespace | What it is |
|---|---|---|
| pmo: | (this ontology, IRI set in Stage 2) | Terms defined by PMO |
| rdf:, rdfs:, owl:, xsd: | W3C core namespaces | RDF, RDF Schema, OWL and XML Schema datatypes |
| sosa: | http://www.w3.org/ns/sosa/ | SOSA sensor ontology |
| qudt:, unit: | http://qudt.org/schema/qudt/ and http://qudt.org/vocab/unit/ | QUDT schema and units, for example unit:DEG_C is degrees Celsius |
| dul: | http://www.ontologydesignpatterns.org/ont/dul/DUL.owl# | DUL upper ontology |
| prov: | http://www.w3.org/ns/prov# | PROV-O provenance ontology |
| dcterms: | http://purl.org/dc/terms/ | Dublin Core metadata terms |
| skos: | http://www.w3.org/2004/02/skos/core# | SKOS vocabulary |
| schema: | https://schema.org/ | Schema.org vocabulary |
| wd: | http://www.wikidata.org/entity/ | Wikidata items |

---

## 1. Modelling and Knowledge Acquisition Strategy

### 1.1 Approach: Middle-Out

PMO follows the Specification, Conceptualisation, Formalisation, Implementation and Evaluation lifecycle, organised on LOT, an industrial ontology engineering methodology (Poveda-Villalón et al., 2022), using a Middle-Out approach (Uschold and Gruninger, 1996). Engineers who monitor process plants reason with mid-level terms such as *reactor*, *transmitter* and *alarm*. Starting at this level produced stable core concepts early, which were then generalised upward for interoperability and specialised downward for precision. A pure Top-Down approach would have forced abstract categories before the domain was understood, while a pure Bottom-Up approach would have produced a model shaped by one dataset's quirks, such as TEP's numbered variables.

### 1.2 Operationalisation

1. **Term harvesting (bottom-up evidence).** Candidate terms were extracted from the TEP specification, the ISA-5.1 instrument letter codes and the Ignition SCADA tag and alarm documentation. All 48 terms are logged with their source and decision in [`stage-1/term-extraction.csv`](stage-1/term-extraction.csv).
2. **Normalisation.** Synonyms were merged under one preferred label, with the rest kept as `skos:altLabel`. For example, *transmitter*, *gauge* and *measurement point* became **Sensor**, and *point*, *XMEAS* and *XMV* became **Tag**. The word *setpoint* had two meanings (alarm threshold and control target), so the alarm sense was renamed **AlarmLimit**.
3. **Upward generalisation.** Reactor, Separator and Stripper were generalised to **ProcessVessel**, then **Equipment** and **PhysicalAsset**, which aligns with `sosa:FeatureOfInterest`.
4. **Downward specialisation.** **Sensor** was decomposed using the ISA-5.1 first letter (T, P, F, L, A) into five sensor types. **Alarm** was decomposed by priority using a value partition.
5. **Competency question filter.** Every concept had to serve at least one Competency Question. Terms serving none, such as *operator shift* and *agitator speed*, were excluded.

---

## 2. Ontology Requirements Specification Document (ORSD)

Structured following Suárez-Figueroa, Gómez-Pérez and Villazón-Terrazas (2009).

| Field | Specification |
|---|---|
| Purpose | A shared, machine-readable model of a process plant's equipment, instrumentation, observations and alarms, so monitoring software can query, validate and reason over plant data independently of the SCADA vendor. |
| Implementation language | OWL 2 DL, serialised as Turtle |
| Intended end users | Control and process engineers; monitoring software developers; maintenance planners; control room operators (indirectly, through applications) |
| Intended uses | Contextualising a live reading; alarm triage; checking instrument configuration integrity; maintenance planning; enriching vendor information |
| In scope | Plant hierarchy, equipment, instruments, tags, observations, alarm limits, alarms, control loops, maintenance events, fault scenarios, manufacturers |
| Out of scope | Reaction chemistry, PLC logic and loop tuning, safety instrumented systems and HAZOP, staff rostering, alarm shelving workflow, any client data |
| Non-functional requirements | NFR1: every term has an English `rdfs:label` and `skos:definition`; NFR2: classes in UpperCamelCase, properties in lowerCamelCase; NFR3: reuse W3C standards before creating terms; NFR4: versioned IRI and CC BY 4.0 licence (FAIR); NFR5: tag names follow ISA-5.1 conventions |

Exclusions are deliberate. Chemistry and loop tuning belong to process design rather than monitoring, and safety systems follow separate standards (IEC 61511) that would double the scope without serving any intended use.

### 2.1 Competency Questions

CQs follow the CLaRO controlled language templates (Keet, Mahlaza and Antia, 2019) and are classified using the categories of Keet and Khan (2025): Scoping, Relationship, Validation and Metaproperty. Priorities use MoSCoW; **Must** questions define the minimum viable ontology.

| ID | Competency Question | CLaRO style template | Type | Priority |
|---|---|---|---|---|
| CQ1 | What are the different types of sensor? | What are the types of [Sensor]? | Scoping | Must |
| CQ2 | Which sensors are attached to Reactor 1? | Which [Sensor] isAttachedTo [Equipment]? | Relationship | Must |
| CQ3 | What property does a given sensor observe, and in which unit? | Which [ObservableProperty] does [Sensor] observe, in which [Unit]? | Relationship | Must |
| CQ4 | Which equipment belongs to the reaction area, including sub-components? | Which [Equipment] isPartOf [ProcessArea]? | Relationship | Must |
| CQ5 | What is the latest observed value of a given tag? | What is the latest [Observation] of [Tag]? | Relationship | Must |
| CQ6 | Which High priority alarms were raised between two times? | Which [Alarm] hasPriority [High] between [t1] and [t2]? | Relationship | Must |
| CQ7 | Which equipment items are critical assets? | Which [Equipment] is a [CriticalAsset]? | Scoping | Must |
| CQ8 | Can an instrument be both a sensor and an actuator? | Can a [Sensor] also be an [Actuator]? | Validation | Must |
| CQ9 | How many sensors are installed in each process area? | How many [Sensor] are in each [ProcessArea]? | Relationship | Should |
| CQ10 | Which control loops are missing a sensor, controller or actuator? | Is it true that exactly 1 [Controller] belongs to each [ControlLoop]? | Validation | Should |
| CQ11 | Which equipment items have no sensor attached? | Which [Equipment] has no [Sensor]? | Validation | Should |
| CQ12 | Which observations exceeded the High limit configured for their tag? | Which [Observation] exceeds the [AlarmLimit] of its [Tag]? | Validation | Should |
| CQ13 | Is every sensor necessarily an instrument? | Is each instance of [Sensor] necessarily an instance of [Instrument]? | Metaproperty | Should |
| CQ14 | What maintenance was performed on equipment that raised a High priority alarm? | Which [MaintenanceEvent] was performedOn [Equipment] with a [HighPriorityAlarm]? | Relationship | Could |
| CQ15 | Which fault scenario is associated with a given alarm? | Which [FaultScenario] is associatedWith [Alarm]? | Relationship | Could |
| CQ16 | In which country is the manufacturer of a given instrument headquartered? | In which [Country] is the [Manufacturer] of [Instrument]? | Relationship (federated) | Could |

CQ7 can only be answered through reasoning, because no individual is asserted as a CriticalAsset. CQ11 tests the open-world assumption: OWL cannot infer that a sensor is absent, so this CQ is answered by SPARQL `FILTER NOT EXISTS` and checked with SHACL in Stage 3.

---

## 3. Conceptual Model and Knowledge Acquisition

### 3.1 Glossary of Terms: Classes

| Class | Definition | Parent | Alignment |
|---|---|---|---|
| PhysicalAsset | A tangible object installed and operated within a plant. | (top) | dul:PhysicalObject |
| Plant | An industrial site made up of process areas. | (top) | ISA-95 Site |
| ProcessArea | A functionally grouped section of a plant. | (top) | ISA-95 Area |
| Equipment | A physical asset that holds, transforms or moves process material. | PhysicalAsset | sosa:FeatureOfInterest |
| ProcessVessel | Equipment that contains material during processing. | Equipment | |
| Reactor | A vessel in which the main chemical reaction takes place. | ProcessVessel | Wikidata: chemical reactor |
| Separator | A vessel that splits a vapour and liquid mixture. | ProcessVessel | |
| Stripper | A column that removes light components from the product stream. | ProcessVessel | |
| HeatExchanger | Equipment that transfers heat between two fluids. | Equipment | Wikidata: heat exchanger |
| Condenser | A heat exchanger that turns vapour into liquid. | HeatExchanger | |
| RotatingEquipment | Equipment with a driven rotating element. | Equipment | |
| Compressor | Rotating equipment that raises gas pressure. | RotatingEquipment | Wikidata: gas compressor |
| Instrument | A device that measures, controls or acts on a process variable. | PhysicalAsset | |
| Sensor | An instrument that observes a property and publishes its value. Alt label: transmitter. | Instrument | sosa:Sensor |
| TemperatureSensor | A sensor that observes some temperature (defined class). | Sensor | |
| PressureSensor | A sensor that observes some pressure (defined class). | Sensor | |
| FlowSensor | A sensor that observes some flow (defined class). | Sensor | |
| LevelSensor | A sensor that observes some level (defined class). | Sensor | |
| Analyser | A sensor that observes some composition (defined class). | Sensor | |
| Actuator | An instrument that changes the process. Alt label: final control element. | Instrument | sosa:Actuator |
| ControlValve | An actuator that adjusts flow by changing its opening. | Actuator | Wikidata: control valve |
| Controller | An instrument that compares a measurement to a setpoint and drives an actuator. | Instrument | |
| ObservableProperty | A measurable quality of equipment or material. | (top) | sosa:ObservableProperty |
| Temperature, Pressure, Flow, Level, Composition | Kinds of observable property. | ObservableProperty | QUDT quantity kinds |
| Tag | A named data point in a SCADA or control system that publishes one instrument value. Alt label: point. | (top) | |
| Observation | One reading of a tag: value, time and sensor. | (top) | sosa:Observation |
| AlarmLimit | A configured threshold on a tag that raises an alarm when crossed. | (top) | |
| Alarm | An event raised on equipment when an observation crosses an alarm limit. | (top) | |
| HighPriorityAlarm | An alarm whose priority is High (defined class). | Alarm | |
| AlarmPriority | Closed value partition: HighPriority, MediumPriority, LowPriority. | (top) | |
| LimitType | Closed value partition: HighHighLimit, HighLimit, LowLimit, LowLowLimit. | (top) | |
| ControlLoop | A sensor, controller and actuator working together to hold a property at a setpoint. | (top) | |
| CompleteControlLoop | A control loop with exactly one controller and at least one sensor and actuator (defined class). | ControlLoop | |
| MonitoredEquipment | Equipment with at least one attached sensor (defined class). | Equipment | |
| CriticalAsset | Equipment that has raised at least one High priority alarm (defined class). | Equipment | |
| MaintenanceEvent | Work carried out on a physical asset. | (top) | prov:Activity |
| Inspection, Calibration, Repair | Kinds of maintenance event. | MaintenanceEvent | |
| FaultScenario | A defined abnormal plant condition (TEP IDV disturbance). | (top) | |
| Manufacturer | An organisation that makes instruments or equipment. | (top) | schema:Organization |

**Disjointness:** Equipment and Instrument are disjoint; Sensor, Actuator and Controller are pairwise disjoint; the ProcessVessel subclasses are pairwise disjoint.

### 3.2 Data Dictionary: Object Properties

| Property | Domain | Range | Characteristics | Inverse |
|---|---|---|---|---|
| isPartOf | (open) | (open) | Transitive | hasPart |
| hasInstrument | Equipment | Instrument | | isAttachedTo |
| isConnectedTo | Equipment | Equipment | Symmetric (pipework connection) | itself |
| observes | Sensor | ObservableProperty | subPropertyOf sosa:observes | |
| hasTag | Instrument | Tag | | isTagOf (functional) |
| ofTag | Observation | Tag | Functional | |
| madeBySensor | Observation | Sensor | reused from SOSA | |
| hasUnit | Tag | qudt:Unit | Functional | |
| hasAlarmLimit | Tag | AlarmLimit | | |
| hasLimitType | AlarmLimit | LimitType | Functional | |
| raisedOn | Alarm | Equipment | Functional | hasAlarm |
| triggeredBy | Alarm | Observation | Functional | |
| hasPriority | Alarm | AlarmPriority | Functional | |
| loopSensor, loopController, loopActuator | ControlLoop | Sensor, Controller, Actuator | | |
| controlsProperty | ControlLoop | ObservableProperty | | |
| actsOn | Actuator | Equipment | | |
| performedOn | MaintenanceEvent | PhysicalAsset | | |
| manufacturedBy | Instrument | Manufacturer | | |
| associatedWithFault | Alarm | FaultScenario | | |
| monitorsProperty | Equipment | ObservableProperty | Property chain: hasInstrument o observes | |

`isPartOf` is deliberately left without domain and range so it can link equipment to areas, areas to the plant and components to equipment.

### 3.3 Data Dictionary: Data Properties

| Property | Domain | Datatype | Characteristics | Example |
|---|---|---|---|---|
| hasTagName | Tag | xsd:string | Functional | "Reactor1/Temperature" |
| sourceVariableId | Tag | xsd:string | Functional | "XMEAS(9)" |
| sosa:hasSimpleResult | Observation | xsd:decimal | reused from SOSA | 120.4 |
| sosa:resultTime | Observation | xsd:dateTime | reused from SOSA | 2026-11-20T10:00:00Z |
| limitValue | AlarmLimit | xsd:decimal | Functional | 130.0 |
| hasSetpoint | ControlLoop | xsd:decimal | Functional | 120.4 |
| raisedAt | Alarm | xsd:dateTime | Functional | 2026-11-20T10:02:00Z |
| isAcknowledged | Alarm | xsd:boolean | Functional | false |
| performedAt | MaintenanceEvent | xsd:dateTime | Functional | 2026-11-21T09:00:00Z |

### 3.4 Key Individuals and Groupings (sample)

| Individual | Type | Notes |
|---|---|---|
| TennesseeEastmanPlant | Plant | Reference plant |
| ReactionArea, SeparationArea, RecycleArea, StrippingArea | ProcessArea | Each isPartOf TennesseeEastmanPlant |
| Reactor1, Condenser1, Separator1, RecycleCompressor1, ProductStripper1 | Reactor, Condenser, Separator, Compressor, Stripper | The five TEP unit operations |
| Reactor1TemperatureSensor | Sensor | Observes reactor temperature; tag "Reactor1/Temperature", source XMEAS(9), unit degrees Celsius |
| Reactor1PressureSensor | Sensor | Observes reactor pressure; tag "Reactor1/Pressure", source XMEAS(7), unit kilopascals |
| Reactor1LevelSensor | Sensor | Observes reactor level; tag "Reactor1/Level", source XMEAS(8), unit percent |
| Reactor1CoolingWaterValve | ControlValve | Adjusts reactor cooling water flow; source XMV(10) |
| Reactor1TemperatureController | Controller | Holds reactor temperature at its setpoint |
| Reactor1TemperatureLoop | ControlLoop | Links the temperature sensor, controller and cooling water valve |
| HighPriority, MediumPriority, LowPriority | AlarmPriority | Closed set |
| HighHighLimit, HighLimit, LowLimit, LowLowLimit | LimitType | Closed set |
| ReactorCoolingWaterFault | FaultScenario | TEP IDV(4): a step change in reactor cooling water inlet temperature |

Tag names follow the folder and tag path style used by SCADA systems such as Ignition, so they read naturally to engineers.

### 3.5 Conceptual Diagram

Solid triangles show subclass relations; labelled arrows show object properties; attributes are listed inside each class.

```mermaid
classDiagram
    direction LR
    PhysicalAsset <|-- Equipment
    PhysicalAsset <|-- Instrument
    Equipment <|-- ProcessVessel
    Equipment <|-- HeatExchanger
    Equipment <|-- RotatingEquipment
    ProcessVessel <|-- Reactor
    ProcessVessel <|-- Separator
    ProcessVessel <|-- Stripper
    HeatExchanger <|-- Condenser
    RotatingEquipment <|-- Compressor
    Instrument <|-- Sensor
    Instrument <|-- Actuator
    Instrument <|-- Controller
    Actuator <|-- ControlValve
    Alarm <|-- HighPriorityAlarm
    MaintenanceEvent <|-- Calibration

    ProcessArea --> Plant : isPartOf
    Equipment --> ProcessArea : isPartOf
    Equipment --> Instrument : hasInstrument
    Sensor --> ObservableProperty : observes
    Instrument --> Tag : hasTag
    Instrument --> Manufacturer : manufacturedBy
    Tag --> AlarmLimit : hasAlarmLimit
    Observation --> Tag : ofTag
    Observation --> Sensor : madeBySensor
    Alarm --> Equipment : raisedOn
    Alarm --> Observation : triggeredBy
    Alarm --> AlarmPriority : hasPriority
    Alarm --> FaultScenario : associatedWithFault
    ControlLoop --> Sensor : loopSensor
    ControlLoop --> Controller : loopController
    ControlLoop --> Actuator : loopActuator
    MaintenanceEvent --> PhysicalAsset : performedOn

    class Tag {
        hasTagName : string
        sourceVariableId : string
        hasUnit : qudt Unit
    }
    class Observation {
        hasSimpleResult : decimal
        resultTime : dateTime
    }
    class AlarmLimit {
        limitValue : decimal
        hasLimitType : LimitType
    }
    class Alarm {
        raisedAt : dateTime
        isAcknowledged : boolean
    }
    class ControlLoop {
        hasSetpoint : decimal
    }
    class MaintenanceEvent {
        performedAt : dateTime
    }
```

The Mermaid source renders natively on GitHub and is also kept in [`stage-1/conceptual-model.mmd`](stage-1/conceptual-model.mmd).

---

## 4. Design Patterns and Reuse

### 4.1 Ontology Design Patterns

| Pattern | Applied to | Serves |
|---|---|---|
| Part-Whole (transitive) | isPartOf across components, equipment, areas, plant | CQ4 |
| Observation (SOSA) | Sensor, Observation, ObservableProperty | CQ3, CQ5, CQ12 |
| N-ary Relation | Observation links sensor, tag, value and time | CQ5, CQ12 |
| Value Partition (enumeration) | AlarmPriority, LimitType | CQ6, CQ7 |
| Defined Class (classification by restriction) | CriticalAsset, sensor types, CompleteControlLoop | CQ1, CQ7, CQ10 |

Patterns were selected from the ODP catalogue (Gangemi and Presutti, 2009). The N-ary Relation pattern matters most: a reading has four participants, which a single triple cannot express.

### 4.2 Reuse and Alignment Strategy

| Resource | Role in PMO | Strategy |
|---|---|---|
| SOSA/SSN (Haller et al., 2019) | Sensor, observation and actuator backbone | `owl:imports` SOSA; PMO classes are `rdfs:subClassOf` SOSA classes |
| QUDT | Units of measure | Reuse unit IRIs directly without importing the full ontology |
| DOLCE Ultralite (DUL) | Upper-level grounding | Inherited through the official SSN to DUL alignment module |
| PROV-O and Dublin Core | Provenance and metadata | Ontology header annotations; MaintenanceEvent aligned to prov:Activity |
| ISA-95 (IEC 62264) | Plant and Area hierarchy | `skos:closeMatch`, since no official OWL version exists |
| schema.org | Manufacturer | `rdfs:subClassOf schema:Organization` |
| Wikidata | Equipment types and manufacturers | `skos:exactMatch` on classes; `owl:sameAs` on manufacturer individuals to enable federated queries (CQ16) |

Strict OWL axioms are used only where meanings truly agree, such as subclassing SOSA. Looser SKOS mappings are used where meanings only overlap, avoiding `owl:equivalentClass` to external terms, which could trigger unintended inferences. All mappings sit in a separate alignment file so the core ontology stays lightweight and reusable on its own.

---

## References

Downs, J.J. and Vogel, E.F. (1993) 'A plant-wide industrial process control problem', *Computers & Chemical Engineering*, 17(3), pp. 245-255.

Gangemi, A. and Presutti, V. (2009) 'Ontology design patterns', in Staab, S. and Studer, R. (eds.) *Handbook on Ontologies*. 2nd edition. Berlin: Springer, pp. 221-243.

Haller, A. et al. (2019) 'The modular SSN ontology: a joint W3C and OGC standard specifying the semantics of sensors, observations, sampling, and actuation', *Semantic Web*, 10(1), pp. 9-32.

International Electrotechnical Commission (2013) *IEC 62264-1: Enterprise-control system integration, Part 1*. Geneva: IEC.

International Society of Automation (2022) *ANSI/ISA-5.1-2022 Instrumentation Symbols and Identification*. Research Triangle Park: ISA.

Keet, C.M. and Khan, Z.C. (2025) 'Characterising competency questions for ontologies', in *Proceedings of the Joint Ontology Workshops 2025*. CEUR Workshop Proceedings, 4176. Available at: https://ceur-ws.org/Vol-4176/caos-9.pdf

Keet, C.M., Mahlaza, Z. and Antia, M.J. (2019) 'CLaRO: a controlled language for authoring competency questions', in *Metadata and Semantic Research 2019*. Cham: Springer, pp. 3-15.

Poveda-Villalón, M., Fernández-Izquierdo, A., Fernández-López, M. and García-Castro, R. (2022) 'LOT: an industrial oriented ontology engineering framework', *Engineering Applications of Artificial Intelligence*, 111, p. 104755.

Suárez-Figueroa, M.C., Gómez-Pérez, A. and Villazón-Terrazas, B. (2009) 'How to write and use the Ontology Requirements Specification Document', in *On the Move to Meaningful Internet Systems 2009*. Lecture Notes in Computer Science 5871. Berlin: Springer, pp. 966-982.

Uschold, M. and Gruninger, M. (1996) 'Ontologies: principles, methods and applications', *The Knowledge Engineering Review*, 11(2), pp. 93-136.
