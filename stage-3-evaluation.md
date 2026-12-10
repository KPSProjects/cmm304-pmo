# Stage 3: Evaluation

## 1. Competency Questions

`run_cqs.py` runs each [query](stage-3/queries/) with and without HermiT's inferences, checking it against an independently derived answer (`expected_results.py`) from source data, design or Wikidata. CQ1, CQ4 and CQ7 need reasoning. CQ16 passes only if Wikidata returns every expected country; local rows alone are UNAVAILABLE.

<!-- CQ-RESULTS-START -->
| CQ | Question | Answers without reasoning | Answers with reasoning | Expected answer from | Check |
|---|---|---|---|---|---|
| CQ1 | Types of sensor | 0 | 5 | design | PASS |
| CQ2 | Sensors on Reactor 1 | 9 | 9 | data | PASS |
| CQ3 | Property and unit of a sensor | 1 | 1 | data | PASS |
| CQ4 | Equipment in the reaction area | 0 | 2 | data | PASS |
| CQ5 | Latest value of a tag | 1 | 1 | data | PASS |
| CQ6 | High priority alarms in a time window | 1 | 1 | data | PASS |
| CQ7 | Equipment with a high priority alarm | 0 | 1 | data | PASS |
| CQ8 | Are sensors and actuators mutually exclusive? | true | true | design | PASS |
| CQ9 | Sensors per process area | 4 | 4 | data | PASS |
| CQ10 | Incomplete control loops | 1 | 1 | data | PASS |
| CQ11 | Equipment with no sensor | 1 | 1 | data | PASS |
| CQ12 | Readings above their high limit | 29 | 29 | data | PASS |
| CQ13 | Is every sensor an instrument? | true | true | design | PASS |
| CQ14 | Maintenance after a high priority alarm | 2 | 2 | data | PASS |
| CQ15 | Fault behind each alarm | 4 | 4 | data | PASS |
| CQ16 | Manufacturer headquarters (federated with Wikidata) | 4 | 4 | external | PASS |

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
# CQ7 Which equipment items have raised a high priority alarm?
# No individual is ever asserted as an EquipmentWithHighPriorityAlarm: answers come only from reasoning.
SELECT ?asset
WHERE {
  ?a a pmo:EquipmentWithHighPriorityAlarm ;
     rdfs:label ?asset .
}
```

| asset |
|---|
| Reactor 1 |

```sparql
# CQ8 Are sensors and actuators mutually exclusive (can no instrument be both)?
# True means the ontology declares Sensor and Actuator disjoint, so no instrument can be both.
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
# Schema-level test: true when the ontology states Sensor is a subclass of Instrument,
# directly or through intermediate classes. This holds for every possible sensor, not
# only the sensors in the data; HermiT confirms "Sensor and not Instrument" is unsatisfiable.
ASK { pmo:Sensor rdfs:subClassOf+ pmo:Instrument }
```

| ASK result |
|---|
| true |

```sparql
# CQ14 What maintenance was performed, after a high priority alarm, on the equipment
# that raised it, including work on its instruments and on the valves that act on it?
SELECT DISTINCT ?equipment ?alarmRaisedAt ?maintenance ?performedAt
WHERE {
  ?alarm pmo:hasPriority pmo:HighPriority ;
         pmo:raisedOn ?e ;
         pmo:raisedAt ?alarmRaisedAt .
  ?e rdfs:label ?equipment .
  { ?m pmo:performedOn ?e }
  UNION
  { ?e pmo:hasInstrument ?i . ?m pmo:performedOn ?i }
  UNION
  { ?i pmo:actsOn ?e . ?m pmo:performedOn ?i }
  ?m rdfs:label ?maintenance ;
     pmo:performedAt ?performedAt .
  FILTER (?performedAt > ?alarmRaisedAt)
}
ORDER BY ?performedAt
```

| equipment | alarmRaisedAt | maintenance | performedAt |
|---|---|---|---|
| Reactor 1 | 2026-11-20T08:39:00+00:00 | Reactor 1 cooling water valve inspection | 2026-11-20T10:30:00+00:00 |
| Reactor 1 | 2026-11-20T08:39:00+00:00 | Reactor 1 temperature sensor calibration | 2026-11-20T11:00:00+00:00 |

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
# CQ16 In which city and country is the manufacturer of each instrument type headquartered?
# Federated: local manufacturers are joined with Wikidata through their English Wikipedia article.
# Wikidata P159 (headquarters location) gives the headquarters city or town; P17 of that place
# gives its country. P17 on the company itself is not used: it means the country the
# organisation is associated with, which need not be where its headquarters is.
# run_cqs.py fills in the VALUES list below from the local graph before sending the query.
SELECT ?manufacturer ?headquarters ?country (COUNT(DISTINCT ?instrument) AS ?instruments)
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
    { SELECT ?article ?headquarters ?country WHERE {
        SERVICE SILENT <https://query.wikidata.org/sparql> {
          VALUES ?article { <https://en.wikipedia.org/wiki/Emerson_Electric> <https://en.wikipedia.org/wiki/Honeywell> <https://en.wikipedia.org/wiki/Siemens> <https://en.wikipedia.org/wiki/Yokogawa_Electric> }
          ?article schema:about ?item .
          ?item wdt:P159 ?hq .
          ?hq rdfs:label ?headquarters .
          FILTER (LANG(?headquarters) = "en")
          OPTIONAL { ?hq wdt:P17 ?c . ?c rdfs:label ?country . FILTER (LANG(?country) = "en") }
        }
    } }
  }
}
GROUP BY ?manufacturer ?headquarters ?country
ORDER BY ?manufacturer
```

| manufacturer | headquarters | country | instruments |
|---|---|---|---|
| Emerson Electric | St. Louis | United States | 16 |
| Honeywell | Charlotte | United States | 8 |
| Siemens | Munich | Germany | 6 |
| Yokogawa Electric | Tokyo | Japan | 8 |

PASS: 4 of 4 manufacturers enriched

<!-- CQ-RESULTS-END -->

A check that cannot fail proves nothing, so `mutation_tests.py` injects nine faults, such as deleting the disjointness axiom or simulating a Wikidata outage; all are detected ([output](stage-3/evidence/mutation-tests.txt)). Limitations: expected answers and queries share an author, so a shared misreading would pass; simulated readings show the queries work, not real plant behaviour.

## 2. Quality Dimensions

| Dimension | Method | Result |
|---|---|---|
| Accuracy | Against standards, TEP | 31 tags match TEP variables |
| Coverage | Terms modelled | 41 of 48 (7 out of scope) |
| Coherency | HermiT | Consistent, all classes satisfiable |
| Validity | SHACL (W3C, 2017) | 0 violations, 1 intended warning; broken file: [9 of 9 errors](stage-2/evidence/shacl-broken-demo.txt) caught, HermiT none |
| Succinctness | Unused terms | None |
| Understandability | Labels, definitions | 79 of 79 terms |

| OntoMetrics schema metric | Value | Meaning for PMO |
|---|---|---|
| Attribute richness | 0.15 | Low by design: values sit on observations, not classes |
| Inheritance richness | 0.57 | Shallow, focused hierarchy |
| Relationship richness | 0.48 | Half the relations are non-hierarchical |

OntoMetrics (Lantow, 2016) was offline, so `quality_metrics.py` computes these from its definitions; they are not tool output.

## 3. Pitfalls and Refactoring

<!-- OOPS-START -->
OOPS! (Poveda-Villalón, Gómez-Pérez and Suárez-Figueroa, 2014) reported 74 cases, 28 in PMO's own terms ([first](images/stage3-oops-before.png), [second](images/stage3-oops-second-scan.png), [final](images/stage3-oops-after.png) scans).

| Pitfall | Cases | Decision | Refactoring |
|---|---|---|---|
| P11 Missing domain or range (Important) | 5 | Fixed | Added; unions for `isPartOf`, `hasPart` |
| P29 Wrong transitive relationship (Critical) | 1 | Fixed | Caused by the P11 fix; now one shared union |
| P04 Unconnected elements (Minor) | 2 | Fixed | Linked via `isPartOf` |
| P08 Missing annotations (Minor) | 1 | Fixed | Definition added |
| P13 Inverses not declared (Minor) | 16 | Justified | No CQ needs them; SPARQL `^` paths suffice |
| P32 Same label (Minor) | 4 | Justified | Deliberate SOSA specialisations |
| P30 Equivalent classes (Important) | 0 | External | Inside SOSA |

Scanning repeated until only justified or external cases remained. Critical review also renamed CriticalAsset to EquipmentWithHighPriorityAlarm (0.3.0), as one alarm does not make equipment critical; the old name is deprecated, without axioms.
<!-- OOPS-END -->

## References

Lantow, B. (2016) 'OntoMetrics: putting metrics into use for ontology evaluation', in *Proceedings of the 8th International Joint Conference on Knowledge Discovery, Knowledge Engineering and Knowledge Management (KEOD)*. SciTePress, pp. 186-191. doi:10.5220/0006084601860191.

Poveda-Villalón, M., Gómez-Pérez, A. and Suárez-Figueroa, M.C. (2014) 'OOPS! (OntOlogy Pitfall Scanner!): an on-line tool for ontology evaluation', *International Journal on Semantic Web and Information Systems*, 10(2), pp. 7-34. doi:10.4018/ijswis.2014040102.

W3C (2017) *Shapes Constraint Language (SHACL)*. W3C Recommendation, 20 July. Edited by H. Knublauch and D. Kontokostas. Available at: https://www.w3.org/TR/shacl/
