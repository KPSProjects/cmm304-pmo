# Stage 1: Specification

**Ontology:** Process Monitoring Ontology (PMO)
**Domain:** Live monitoring of industrial process plants, inspired by Nestling Engineering (named with permission); no Nestling data is used.
**Reference plant:** Tennessee Eastman Process (TEP), a public benchmark chemical plant (Downs and Vogel, 1993).

---

## Abbreviations and Namespace Prefixes

Every shortened term used in this project is listed here.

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
| SHACL | Shapes Constraint Language | W3C rules that check data is complete and well formed |
| CSV | Comma-Separated Values | A plain text table format |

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
| dbr: | http://dbpedia.org/resource/ | DBpedia resources |
| wd:, wdt: | http://www.wikidata.org/entity/ and http://www.wikidata.org/prop/direct/ | Wikidata items and properties |

---

## 1. Modelling Strategy

### 1.1 Middle-Out

PMO follows LOT (Poveda-Villalón et al., 2022), working Middle-Out (Uschold and Gruninger, 1996): terms engineers use, such as *reactor*, *sensor* and *alarm*, were fixed first, then generalised and specialised. Top-Down would have forced abstract categories early; Bottom-Up would have copied TEP's numbered-variable quirks.

### 1.2 Operationalisation

1. **Harvesting.** 48 terms from the TEP paper, ISA-5.1 (ISA, 2022) and Ignition documentation, logged in [`term-extraction.csv`](stage-1/term-extraction.csv).
2. **Normalisation.** Only true synonyms merged (*point*, *XMEAS*, *XMV* became **Tag**). A transmitter is the usual form of a **Sensor**, not a synonym; gauges (local display only) and measurement points (locations) were excluded. The alarm sense of *setpoint* became **AlarmLimit**.
3. **Generalisation.** Reactor, Separator and Stripper rose to **ProcessVessel**, **Equipment** and **PhysicalAsset**.
4. **Specialisation.** **Sensor** split by ISA-5.1 letter; **Alarm** by priority.
5. **CQ filter.** Terms serving no CQ, such as *operator shift*, were dropped.

---

## 2. Requirements (ORSD)

Following Suárez-Figueroa, Gómez-Pérez and Villazón-Terrazas (2009).

| Field | Specification |
|---|---|
| Purpose | Vendor-neutral model of plant equipment, instruments, readings and alarms for monitoring software |
| Language | OWL 2 DL, Turtle |
| Users | Control engineers, monitoring developers, maintenance planners |
| Uses | Contextualising readings; alarm triage; configuration checks; maintenance planning |
| In scope | Plant hierarchy, equipment, instruments, tags, readings, alarms, control loops, maintenance, faults, manufacturers |
| Out of scope | Process design, PLC logic, safety systems (IEC 61511), asset criticality, alarm shelving |
| NFRs | Labels and definitions on every term; standard naming; reuse first; versioned IRI and CC BY 4.0 (FAIR: Wilkinson et al., 2016) |

### 2.1 Competency Questions

CQs follow CLaRO templates (Keet, Mahlaza and Antia, 2019), are typed with Keet and Khan's (2025) categories and prioritised with MoSCoW.

| ID | Competency Question | CLaRO style template | Type | Priority |
|---|---|---|---|---|
| CQ1 | What are the different types of sensor? | What are the types of [Sensor]? | Scoping | Must |
| CQ2 | Which sensors are attached to Reactor 1? | Which [Sensor] isAttachedTo [Equipment]? | Relationship | Must |
| CQ3 | What property does a given sensor observe, and in which unit? | Which [ObservableProperty] does [Sensor] observe, in which [Unit]? | Relationship | Must |
| CQ4 | Which equipment belongs to the reaction area, including sub-components? | Which [Equipment] isPartOf [ProcessArea]? | Relationship | Must |
| CQ5 | What is the latest observed value of a given tag? | What is the latest [Observation] of [Tag]? | Relationship | Must |
| CQ6 | Which High priority alarms were raised between two times? | Which [Alarm] hasPriority [High] between [t1] and [t2]? | Relationship | Must |
| CQ7 | Which equipment items have raised a High priority alarm? | Which [Equipment] is an [EquipmentWithHighPriorityAlarm]? | Scoping | Must |
| CQ8 | Are sensors and actuators mutually exclusive? | Are [Sensor] and [Actuator] disjoint? | Constraint check (see below) | Must |
| CQ9 | How many sensors are installed in each process area? | How many [Sensor] are in each [ProcessArea]? | Relationship | Should |
| CQ10 | Which control loops are missing a sensor, controller or actuator? | Which [ControlLoop] has no [Sensor], [Controller] or [Actuator]? | Validating | Should |
| CQ11 | Which equipment items have no sensor attached? | Which [Equipment] has no [Sensor]? | Validating | Should |
| CQ12 | Which observations exceeded the High limit configured for their tag? | Which [Observation] exceeds the [AlarmLimit] of its [Tag]? | Validating | Should |
| CQ13 | Is every sensor necessarily an instrument? | Is each instance of [Sensor] necessarily an instance of [Instrument]? | Metaproperty | Should |
| CQ14 | What maintenance was performed, after a High priority alarm, on the equipment that raised it or instruments serving it? | Which [MaintenanceEvent] was performedOn [Equipment] after its [HighPriorityAlarm]? | Relationship | Could |
| CQ15 | Which fault scenario is associated with a given alarm? | Which [FaultScenario] is associatedWith [Alarm]? | Relationship | Could |
| CQ16 | In which city and country is the manufacturer of a given instrument headquartered? | Where is the headquarters of the [Manufacturer] of [Instrument]? | Relationship (federated) | Could |

Keet and Khan treat disjointness questions such as CQ8 as constraint checks, not CQs; it stays because monitoring software relies on it. OWL cannot infer absence, so CQ11 uses SPARQL and SHACL.

---

## 3. Conceptual Model

### 3.1 Glossary of Terms: Classes

| Class | Definition | Parent | Alignment |
|---|---|---|---|
| PhysicalAsset | A tangible object installed and operated within a plant. | (top) | dul:PhysicalObject |
| Plant | An industrial site made up of process areas. | (top) | ISA-95 Site |
| ProcessArea | A functionally grouped section of a plant. | (top) | ISA-95 Area |
| Equipment | A physical asset that holds, transforms or moves process material. | PhysicalAsset | sosa:FeatureOfInterest |
| ProcessVessel | Equipment that contains material during processing. | Equipment | |
| Reactor | A vessel in which the main chemical reaction takes place. | ProcessVessel | DBpedia: Chemical reactor (close) |
| Separator | A vessel that splits a vapour and liquid mixture. | ProcessVessel | |
| Stripper | A column that removes light components from the product stream. | ProcessVessel | |
| HeatExchanger | Equipment that transfers heat between two fluids. | Equipment | DBpedia: Heat exchanger (exact) |
| Condenser | A heat exchanger that turns vapour into liquid. | HeatExchanger | |
| RotatingEquipment | Equipment with a driven rotating element. | Equipment | |
| Compressor | Rotating equipment that raises gas pressure. | RotatingEquipment | DBpedia: Gas compressor (close) |
| Instrument | A device that measures, controls or acts on a process variable. | PhysicalAsset | |
| Sensor | An instrument that observes a property and publishes its value to the control system. Usually a transmitter; gauges and measurement points are excluded. | Instrument | sosa:Sensor |
| TemperatureSensor | A sensor that observes some temperature (defined class). | Sensor | |
| PressureSensor | A sensor that observes some pressure (defined class). | Sensor | |
| FlowSensor | A sensor that observes some flow (defined class). | Sensor | |
| LevelSensor | A sensor that observes some level (defined class). | Sensor | |
| Analyser | A sensor that observes some composition (defined class). | Sensor | |
| Actuator | An instrument that changes the process. Alt label: final control element. | Instrument | sosa:Actuator |
| ControlValve | An actuator that adjusts flow by changing its opening. | Actuator | DBpedia: Control valve (exact) |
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
| EquipmentWithHighPriorityAlarm | Equipment that has raised at least one High priority alarm (defined class). Replaces CriticalAsset, deprecated in 0.3.0. | Equipment | |
| MaintenanceEvent | Work carried out on a physical asset. | (top) | prov:Activity |
| Inspection, Calibration, Repair | Kinds of maintenance event. | MaintenanceEvent | |
| FaultScenario | A defined abnormal plant condition (TEP IDV disturbance). | (top) | |
| Manufacturer | An organisation that makes instruments or equipment. | (top) | schema:Organization |

**Disjointness:** Equipment and Instrument are disjoint; Sensor, Actuator and Controller are pairwise disjoint; the ProcessVessel subclasses are pairwise disjoint.

### 3.2 Data Dictionary: Object Properties

| Property | Domain | Range | Characteristics | Inverse |
|---|---|---|---|---|
| isPartOf | PhysicalAsset or ProcessArea or Plant | same union | Transitive | hasPart |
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

`isPartOf` first had no domain or range; OOPS! pitfalls P11 and P29 led to one shared union (Stage 3).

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

### 3.4 Key Individuals (sample)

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

Tag names follow SCADA folder paths, as in Ignition.

### 3.5 Conceptual Diagram

Triangles mark subclasses; labelled arrows are object properties.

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

Source: [`stage-1/conceptual-model.mmd`](stage-1/conceptual-model.mmd).

---

## 4. Design Patterns and Reuse

### 4.1 Design Patterns

| Pattern | Applied to | Serves |
|---|---|---|
| Part-Whole (transitive) | isPartOf across components, equipment, areas, plant | CQ4 |
| Observation (SOSA) | Sensor, Observation, ObservableProperty | CQ3, CQ5, CQ12 |
| N-ary Relation | Observation links sensor, tag, value and time | CQ5, CQ12 |
| Value Partition | AlarmPriority, LimitType | CQ6, CQ7 |
| Defined Class | EquipmentWithHighPriorityAlarm, sensor types, CompleteControlLoop | CQ1, CQ7, CQ10 |

Patterns come from Gangemi and Presutti (2009). N-ary Relation matters most: a reading has four participants, which one triple cannot express.

### 4.2 Reuse and Alignment

| Resource | Role in PMO | Strategy |
|---|---|---|
| SOSA (Haller et al., 2019) | Sensor backbone | Imported and subclassed |
| QUDT (QUDT.org, n.d.) | Units | Unit IRIs reused, not imported |
| DUL (Ontology Design Patterns, n.d.) | Upper level | Subclassed |
| PROV-O (Lebo, Sahoo and McGuinness, 2013), Dublin Core | Provenance, metadata | MaintenanceEvent subclasses `prov:Activity`; header metadata |
| ISA-95 (IEC, 2013) | Plant, Area | `dcterms:source`; no official OWL exists |
| schema.org | Manufacturer | Subclassed |
| DBpedia | Equipment, manufacturers | SKOS matches; `owl:sameAs` |
| Wikidata | Headquarters | Federated query (CQ16) |

OWL axioms link only where meanings agree; SKOS where they merely overlap, since `owl:equivalentClass` to external terms could import unintended inferences.

---

## References

Downs, J.J. and Vogel, E.F. (1993) 'A plant-wide industrial process control problem', *Computers & Chemical Engineering*, 17(3), pp. 245-255. doi:10.1016/0098-1354(93)80018-I.

Gangemi, A. and Presutti, V. (2009) 'Ontology design patterns', in Staab, S. and Studer, R. (eds.) *Handbook on Ontologies*. 2nd edn. Berlin: Springer, pp. 221-243. doi:10.1007/978-3-540-92673-3_10.

Haller, A. et al. (2019) 'The modular SSN ontology: a joint W3C and OGC standard specifying the semantics of sensors, observations, sampling, and actuation', *Semantic Web*, 10(1), pp. 9-32. doi:10.3233/SW-180320.

International Electrotechnical Commission (IEC) (2013) *IEC 62264-1: Enterprise-control system integration, Part 1: Models and terminology*. Geneva: IEC.

International Electrotechnical Commission (IEC) (2016) *IEC 61511-1: Functional safety, Safety instrumented systems for the process industry sector, Part 1: Framework, definitions, system, hardware and application programming requirements*. 2nd edn. Geneva: IEC.

International Society of Automation (ISA) (2022) *ANSI/ISA-5.1-2022 Instrumentation Symbols and Identification*. Research Triangle Park, NC: ISA.

Keet, C.M. and Khan, Z.C. (2025) 'Characterising competency questions for ontologies', in *Proceedings of the Joint Ontology Workshops (JOWO) 2025*. CEUR Workshop Proceedings, 4176. Available at: https://ceur-ws.org/Vol-4176/caos-9.pdf (Accessed: 10 December 2026).

Keet, C.M., Mahlaza, Z. and Antia, M.J. (2019) 'CLaRO: a controlled language for authoring competency questions', in *Metadata and Semantic Research (MTSR 2019)*. Communications in Computer and Information Science 1057. Cham: Springer, pp. 3-15. doi:10.1007/978-3-030-36599-8_1.

Lebo, T., Sahoo, S. and McGuinness, D. (eds.) (2013) *PROV-O: the PROV ontology*. W3C Recommendation, 30 April. Available at: https://www.w3.org/TR/prov-o/ (Accessed: 10 December 2026).

Ontology Design Patterns (no date) *DOLCE+DnS Ultralite (DUL)*. Available at: http://www.ontologydesignpatterns.org/ont/dul/DUL.owl (Accessed: 10 December 2026).

Poveda-Villalón, M., Fernández-Izquierdo, A., Fernández-López, M. and García-Castro, R. (2022) 'LOT: an industrial oriented ontology engineering framework', *Engineering Applications of Artificial Intelligence*, 111, 104755. doi:10.1016/j.engappai.2022.104755.

QUDT.org (no date) *QUDT: Quantities, Units, Dimensions and Types*. Available at: https://qudt.org/ (Accessed: 10 December 2026).

Suárez-Figueroa, M.C., Gómez-Pérez, A. and Villazón-Terrazas, B. (2009) 'How to write and use the Ontology Requirements Specification Document', in *On the Move to Meaningful Internet Systems: OTM 2009*. Lecture Notes in Computer Science 5871. Berlin: Springer, pp. 966-982. doi:10.1007/978-3-642-05151-7_16.

Uschold, M. and Gruninger, M. (1996) 'Ontologies: principles, methods and applications', *The Knowledge Engineering Review*, 11(2), pp. 93-136. doi:10.1017/S0269888900007797.

Wilkinson, M.D. et al. (2016) 'The FAIR Guiding Principles for scientific data management and stewardship', *Scientific Data*, 3, 160018. doi:10.1038/sdata.2016.18.
