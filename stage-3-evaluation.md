# Stage 3: Evaluation

| Artefact (in `stage-3/`) | Purpose |
|---|---|
| `queries/cq01.rq` to `cq16.rq`, `cq12-construct.rq` | One SPARQL query per competency question, plus the alarm rule |
| `materialise_inferences.py` → `inferred.ttl` | Everything HermiT infers, kept as a separate graph |
| `run_cqs.py` | Runs every query with and without `inferred.ttl` and writes the results below |
| `quality_metrics.py` | Structural and quality metrics ([output](stage-3/evidence/quality-metrics.txt)) |

## 1. Competency Question Verification

All 16 CQs return correct answers. Running each query with and without the inferred graph isolates what reasoning contributes: CQ1, CQ4, CQ7 and CQ13 return nothing (or false) on asserted data alone. CQ16 joins local manufacturers with Wikidata through a federated query.

<!-- CQ-RESULTS-START -->
| CQ | Question | Answers without reasoning | Answers with reasoning |
|---|---|---|---|
| CQ1 | Types of sensor | 0 | 5 |
| CQ2 | Sensors on Reactor 1 | 9 | 9 |
| CQ3 | Property and unit of a sensor | 1 | 1 |
| CQ4 | Equipment in the reaction area | 0 | 2 |
| CQ5 | Latest value of a tag | 1 | 1 |
| CQ6 | High priority alarms in a time window | 1 | 1 |
| CQ7 | Critical assets | 0 | 1 |
| CQ8 | Can a sensor also be an actuator? | true | true |
| CQ9 | Sensors per process area | 4 | 4 |
| CQ10 | Incomplete control loops | 1 | 1 |
| CQ11 | Equipment with no sensor | 1 | 1 |
| CQ12 | Readings above their high limit | 29 | 29 |
| CQ13 | Is every sensor an instrument? | false | true |
| CQ14 | Maintenance after high priority alarms | 2 | 2 |
| CQ15 | Fault behind each alarm | 4 | 4 |
| CQ16 | Manufacturer country (federated with Wikidata) | 4 | 4 |

```sparql
# Prefixes shared by all queries (CQ16 adds schema: and wdt:)
PREFIX pmo:  <https://kpsprojects.github.io/cmm304-pmo/pmo#>
PREFIX tep:  <https://kpsprojects.github.io/cmm304-pmo/tep#>
PREFIX sosa: <http://www.w3.org/ns/sosa/>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:  <http://www.w3.org/2002/07/owl#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>
```

```sparql
# CQ1 What are the different types of sensor?
SELECT ?sensorType ?label
WHERE {
  ?sensorType rdfs:subClassOf pmo:Sensor ;
              rdfs:label ?label .
}
ORDER BY ?label
```

| sensorType | label |
|---|---|
| Analyser | analyser |
| FlowSensor | flow sensor |
| LevelSensor | level sensor |
| PressureSensor | pressure sensor |
| TemperatureSensor | temperature sensor |

```sparql
# CQ2 Which sensors are attached to Reactor 1?
SELECT ?sensor ?label
WHERE {
  tep:Reactor1 pmo:hasInstrument ?sensor .
  ?sensor a pmo:Sensor ;
          rdfs:label ?label .
}
ORDER BY ?label
```

| sensor | label |
|---|---|
| Reactor1AFeedFlowSensor | Reactor 1 A feed flow sensor |
| Reactor1DFeedFlowSensor | Reactor 1 D feed flow sensor |
| Reactor1EFeedFlowSensor | Reactor 1 E feed flow sensor |
| Reactor1CoolingWaterOutletTemperatureSensor | Reactor 1 cooling water outlet temperature sensor |
| Reactor1FeedAnalyser | Reactor 1 feed analyser |
| Reactor1FeedRateSensor | Reactor 1 feed rate sensor |
| Reactor1LevelSensor | Reactor 1 level sensor |
| Reactor1PressureSensor | Reactor 1 pressure sensor |
| ... 1 more rows | |

```sparql
# CQ3 What property does a given sensor observe, and in which unit?
SELECT ?property ?unit
WHERE {
  tep:Reactor1TemperatureSensor pmo:observes ?p .
  ?p rdfs:label ?property .
  OPTIONAL {
    tep:Reactor1TemperatureSensor pmo:hasTag ?tag .
    ?tag pmo:hasUnit ?u .
    ?u rdfs:label ?unit .
  }
}
```

| property | unit |
|---|---|
| Reactor 1 temperature | degree Celsius |

```sparql
# CQ4 Which equipment belongs to the reaction area, including sub-components?
# Relies on isPartOf being transitive: no property path is used.
SELECT DISTINCT ?equipment
WHERE {
  ?e pmo:isPartOf tep:ReactionArea ;
     a pmo:Equipment ;
     rdfs:label ?equipment .
}
ORDER BY ?equipment
```

| equipment |
|---|
| Reactor 1 |
| Reactor 1 internal cooling bundle |

```sparql
# CQ5 What is the latest observed value of a given tag?
SELECT ?time ?value ?unit
WHERE {
  ?tag pmo:hasTagName "Reactor1/Temperature" ;
       pmo:hasUnit/rdfs:label ?unit .
  ?obs pmo:ofTag ?tag ;
       sosa:hasSimpleResult ?value ;
       sosa:resultTime ?time .
}
ORDER BY DESC(?time)
LIMIT 1
```

| time | value | unit |
|---|---|---|
| 2026-11-20T10:00:00+00:00 | 120.26 | degree Celsius |

```sparql
# CQ6 Which high priority alarms were raised between two times?
SELECT ?alarm ?raisedAt ?equipment
WHERE {
  ?a pmo:hasPriority pmo:HighPriority ;
     pmo:raisedAt ?raisedAt ;
     pmo:raisedOn/rdfs:label ?equipment ;
     rdfs:label ?alarm .
  FILTER (?raisedAt >= "2026-11-20T08:30:00Z"^^xsd:dateTime &&
          ?raisedAt <  "2026-11-20T09:30:00Z"^^xsd:dateTime)
}
ORDER BY ?raisedAt
```

| alarm | raisedAt | equipment |
|---|---|---|
| Reactor 1 temperature high high limit alarm at 08:39 | 2026-11-20T08:39:00+00:00 | Reactor 1 |

```sparql
# CQ7 Which equipment items are critical assets?
# No individual is ever asserted as a CriticalAsset: answers come only from reasoning.
SELECT ?asset
WHERE {
  ?a a pmo:CriticalAsset ;
     rdfs:label ?asset .
}
```

| asset |
|---|
| Reactor 1 |

```sparql
# CQ8 Can an instrument be both a sensor and an actuator?
# True means the ontology declares them disjoint, so the answer to the CQ is "no".
ASK {
  ?axiom a owl:AllDisjointClasses ;
         owl:members/rdf:rest*/rdf:first pmo:Sensor , pmo:Actuator .
}
```

| ASK result |
|---|
| true |

```sparql
# CQ9 How many sensors are installed in each process area?
SELECT ?area (COUNT(DISTINCT ?sensor) AS ?sensors)
WHERE {
  ?a a pmo:ProcessArea ;
     rdfs:label ?area .
  ?equipment pmo:isPartOf+ ?a ;
             pmo:hasInstrument ?sensor .
  ?sensor a pmo:Sensor .
}
GROUP BY ?area
ORDER BY DESC(?sensors)
```

| area | sensors |
|---|---|
| reaction area | 9 |
| separation area | 7 |
| stripping area | 6 |
| recycle area | 2 |

```sparql
# CQ10 Which control loops are missing a sensor, controller or actuator?
SELECT ?loop ?missing
WHERE {
  ?l a pmo:ControlLoop ;
     rdfs:label ?loop .
  {
    FILTER NOT EXISTS { ?l pmo:loopSensor ?s }
    BIND ("sensor" AS ?missing)
  } UNION {
    FILTER NOT EXISTS { ?l pmo:loopController ?c }
    BIND ("controller" AS ?missing)
  } UNION {
    FILTER NOT EXISTS { ?l pmo:loopActuator ?act }
    BIND ("actuator" AS ?missing)
  }
}
```

| loop | missing |
|---|---|
| Recycle compressor 1 flow loop | actuator |

```sparql
# CQ11 Which equipment items have no sensor attached?
SELECT DISTINCT ?equipment
WHERE {
  ?e a/rdfs:subClassOf* pmo:Equipment ;
     rdfs:label ?equipment .
  MINUS {
    ?e pmo:hasInstrument ?s .
    ?s a pmo:Sensor .
  }
}
ORDER BY ?equipment
```

| equipment |
|---|
| Reactor 1 internal cooling bundle |

```sparql
# CQ12 Which observations exceeded the high limit configured for their tag?
SELECT ?tagName ?time ?value ?limit
WHERE {
  ?obs pmo:ofTag ?tag ;
       sosa:hasSimpleResult ?value ;
       sosa:resultTime ?time .
  ?tag pmo:hasTagName ?tagName ;
       pmo:hasAlarmLimit ?l .
  ?l pmo:hasLimitType pmo:HighLimit ;
     pmo:limitValue ?limit .
  FILTER (?value > ?limit)
}
ORDER BY ?tagName ?time
```

| tagName | time | value | limit |
|---|---|---|---|
| Reactor1/CoolingWaterOutletTemperature | 2026-11-20T08:42:00+00:00 | 98.14 | 98.0 |
| Reactor1/CoolingWaterOutletTemperature | 2026-11-20T08:45:00+00:00 | 98.37 | 98.0 |
| Reactor1/CoolingWaterOutletTemperature | 2026-11-20T08:48:00+00:00 | 98.57 | 98.0 |
| Reactor1/CoolingWaterOutletTemperature | 2026-11-20T08:51:00+00:00 | 98.98 | 98.0 |
| Reactor1/CoolingWaterOutletTemperature | 2026-11-20T08:54:00+00:00 | 98.91 | 98.0 |
| Reactor1/CoolingWaterOutletTemperature | 2026-11-20T08:57:00+00:00 | 98.98 | 98.0 |
| Reactor1/CoolingWaterOutletTemperature | 2026-11-20T09:00:00+00:00 | 98.79 | 98.0 |
| Reactor1/CoolingWaterOutletTemperature | 2026-11-20T09:03:00+00:00 | 99.31 | 98.0 |
| ... 21 more rows | | | |

```sparql
# CQ13 Is every sensor necessarily an instrument?
# True when no sensor exists that is not also typed as an instrument.
ASK {
  FILTER NOT EXISTS {
    ?s a pmo:Sensor .
    FILTER NOT EXISTS { ?s a pmo:Instrument }
  }
}
```

| ASK result |
|---|
| true |

```sparql
# CQ14 What maintenance was performed on equipment that raised a high priority alarm,
# including work on its instruments and on the valves that act on it?
SELECT DISTINCT ?equipment ?maintenance ?performedAt
WHERE {
  ?alarm pmo:hasPriority pmo:HighPriority ;
         pmo:raisedOn ?e .
  ?e rdfs:label ?equipment .
  { ?m pmo:performedOn ?e }
  UNION
  { ?e pmo:hasInstrument ?i . ?m pmo:performedOn ?i }
  UNION
  { ?i pmo:actsOn ?e . ?m pmo:performedOn ?i }
  ?m rdfs:label ?maintenance .
  OPTIONAL { ?m pmo:performedAt ?performedAt }
}
ORDER BY ?performedAt
```

| equipment | maintenance | performedAt |
|---|---|---|
| Reactor 1 | Reactor 1 cooling water valve inspection | 2026-11-20T10:30:00+00:00 |
| Reactor 1 | Reactor 1 temperature sensor calibration | 2026-11-20T11:00:00+00:00 |

```sparql
# CQ15 Which fault scenario is associated with each alarm?
SELECT ?alarm ?fault
WHERE {
  ?a a pmo:Alarm ;
     rdfs:label ?alarm .
  OPTIONAL { ?a pmo:associatedWithFault/rdfs:label ?f }
  BIND (COALESCE(?f, "none recorded") AS ?fault)
}
ORDER BY ?alarm
```

| alarm | fault |
|---|---|
| Reactor 1 cooling water outlet temperature high limit alarm at 08:42 | Reactor cooling water inlet temperature step, IDV(4) |
| Reactor 1 pressure high limit alarm at 08:42 | Reactor cooling water inlet temperature step, IDV(4) |
| Reactor 1 temperature high high limit alarm at 08:39 | Reactor cooling water inlet temperature step, IDV(4) |
| Reactor 1 temperature high limit alarm at 08:33 | Reactor cooling water inlet temperature step, IDV(4) |

```sparql
# CQ16 In which country is the manufacturer of each instrument type headquartered?
# Federated: local manufacturers are joined with Wikidata through their English Wikipedia article.
# VALUES limits the remote call to the articles found locally (W3C Federated Query guidance);
# run_cqs.py fills in the VALUES list below from the local graph before sending the query.
SELECT ?manufacturer ?country (COUNT(DISTINCT ?instrument) AS ?instruments)
WHERE {
  {
    ?instrument pmo:manufacturedBy ?m .
    ?m a pmo:Manufacturer ;
       rdfs:label ?manufacturer ;
       rdfs:seeAlso ?article .
  }
  # The remote call sits in its own sub-query so the engine sends it once, as written,
  # instead of pushing each local ?article into it (which clashes with VALUES).
  OPTIONAL {
    { SELECT ?article ?country WHERE {
        SERVICE SILENT <https://query.wikidata.org/sparql> {
          VALUES ?article { <https://en.wikipedia.org/wiki/Emerson_Electric> <https://en.wikipedia.org/wiki/Honeywell> <https://en.wikipedia.org/wiki/Siemens> <https://en.wikipedia.org/wiki/Yokogawa_Electric> }
          ?article schema:about ?item .
          ?item wdt:P17 ?c .
          ?c rdfs:label ?country .
          FILTER (LANG(?country) = "en")
        }
    } }
  }
}
GROUP BY ?manufacturer ?country
ORDER BY ?manufacturer
```

| manufacturer | country | instruments |
|---|---|---|
| Emerson Electric | United States | 16 |
| Honeywell | United States | 8 |
| Siemens | Germany | 6 |
| Yokogawa Electric | Japan | 8 |

<!-- CQ-RESULTS-END -->

## 2. Quality Dimensions

| Dimension | Method | Result |
|---|---|---|
| Accuracy | Definitions checked against ISA-5.1, ISA-95, SOSA and the TEP paper | 31 tags map one to one to TEP variables |
| Coverage | Harvested terms modelled; CQs answered | 43 of 48 terms (5 excluded by scope); 16 of 16 CQs |
| Coherency | HermiT consistency and satisfiability | Consistent, no unsatisfiable classes; deliberate clash detected ([Stage 2](stage-2-implementation.md)) |
| Validity | SHACL closed-world rules | Knowledge graph: 0 violations, 1 intended warning. Broken file: 9 of 9 errors caught, while HermiT finds it consistent ([output](stage-2/evidence/shacl-broken-demo.txt)) |
| Succinctness | Unused classes and properties | None unused |
| Understandability | Labels and definitions | 79 of 79 terms labelled and defined |

| OntoMetrics schema metric | Value | Meaning for PMO |
|---|---|---|
| Attribute richness | 0.15 | Low by design: values sit on observations (SOSA pattern), not on classes |
| Inheritance richness | 0.57 | Shallow, focused hierarchy |
| Relationship richness | 0.48 | Half of all relations are non-hierarchical, suiting a connected plant graph |

The OntoMetrics service was offline, so these use its definitions in `quality_metrics.py`.

The validity results show why both formalisms are needed: OWL's open-world assumption treats missing data as unknown, so only SHACL catches incomplete records.

## 3. Pitfall Detection and Refactoring

<!-- OOPS-START -->
OOPS! scanned PMO with SOSA imported and reported 74 cases ([first scan](images/stage3-oops-before.png), [second scan](images/stage3-oops-second-scan.png), [final scan](images/stage3-oops-after.png)). Only 28 concern PMO's own terms; the rest are inside SOSA and outside this project's control.

| Pitfall | PMO cases | Decision | Refactoring (version 0.2.0) |
|---|---|---|---|
| P11 Missing domain or range (Important) | 5 | Fixed | Domains and ranges added to `isAttachedTo`, `isTagOf`, `hasAlarm`; union classes for `isPartOf` and `hasPart` |
| P29 Wrong transitive relationship (Critical) | 1 | Fixed | Introduced by the first P11 fix: `isPartOf` had different domain and range unions; both now use the same union |
| P04 Unconnected elements (Minor) | 2 | Fixed | `Plant` and `ProcessArea` now connected through the `isPartOf` range |
| P08 Missing annotations (Minor) | 1 | Fixed | Definition added to `qudt:Unit` |
| P13 Inverses not declared (Minor) | 16 | Justified | No CQ needs them; SPARQL inverse paths (`^`) cover navigation, keeping PMO succinct |
| P32 Same label (Minor) | 4 | Justified | PMO Sensor, Actuator, Observation and ObservableProperty deliberately specialise their SOSA namesakes |
| P30 Equivalent classes (Important) | 0 | Not applicable | Reported for SOSA's Sample and Sampling |

The second scan showed that the first P11 fix created a critical pitfall, so evaluation was repeated until only justified or external cases remained. Reasoning results were unchanged after both refactorings.
<!-- OOPS-END -->
