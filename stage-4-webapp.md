# Stage 4: Web Application

A Flask application for browsing and editing the plant, with live reasoning ([setup](readme.md)).

```mermaid
flowchart LR
    U[Browser] --> F[Flask app<br>stage-4/app.py]
    F -- SPARQLWrapper: query and update --> K[(Fuseki dataset pmo)]
    F -- Graph Store Protocol --> K
    F -- pyshacl --> S[shapes.ttl]
    F -- Owlready2 and HermiT --> R[Reasoner]
    R -- replaces --> K
    K --- G1[graph/ontology] & G2[graph/data] & G3[graph/inferred]
    K -- SERVICE --> W[(Wikidata)]
```

| Feature | Technique |
|---|---|
| Create equipment, sensors, readings, maintenance | `INSERT DATA` |
| Read plant, equipment, alarms, loops | `SELECT`, `DESCRIBE` |
| Edit equipment, sensors; acknowledge alarms | `DELETE ... INSERT ... WHERE` |
| Delete, unless equipment is referenced or a sensor is in a loop | `DELETE WHERE`, data and inferred graphs |
| Validate every create and edit | pyshacl |
| Alarm when a reading crosses a limit | CQ12 as `INSERT ... WHERE` |
| Rebuild inferences after writes; flag stale ones | HermiT, Graph Store `PUT` |
| Manufacturer headquarters, founding, website | `SERVICE SILENT` (W3C, 2013); Jena add-on sets a User-Agent |
| Read-only console, CQs, downloads | Query-only endpoint; rdflib rejects updates |
| Injection safety | rdflib escaping; generated identifiers |

18 integration tests run against a separate in-memory Fuseki dataset ([output](stage-4/tests/test-output.txt)).

## Screenshots

| Page | Shows |
|---|---|
| ![Plant](images/stage4-dashboard.png) | Plant tree with inferred badges |
| ![Equipment](images/stage4-equipment.png) | Inferred facts (yellow) for Reactor 1 |
| ![Validation](images/stage4-validation.png) | SHACL rejecting an impossible reading |
| ![Alarm rule](images/stage4-alarm-raised.png) | A high reading raising alarms |
| ![Federation](images/stage4-manufacturers.png) | Headquarters from Wikidata |
| ![Console](images/stage4-sparql.png) | SPARQL console running a CQ |

## References

W3C (2013) *SPARQL 1.1 Federated Query*. W3C Recommendation, 21 March. Edited by E. Prud'hommeaux and C. Buil-Aranda. Available at: https://www.w3.org/TR/sparql11-federated-query/
