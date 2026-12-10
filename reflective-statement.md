# Reflective Statement

## Tools and Experience

Protégé made the ontology tangible: the DL Query tab and the inconsistency explanation turned abstract axioms into visible results, although its file saving rewrites Turtle and discards comments, so I edited source files directly and used Protégé for reasoning. rdflib and Owlready2 automated what would be repetitive in Protégé, but Owlready2 cannot read Turtle, so I converted files to N-Triples first. Fuseki's named graphs were the most valuable architectural idea: separating asserted from inferred triples made reasoning measurable. SHACL changed my view of validation most; OWL accepted nine deliberate data errors that SHACL caught, which showed me the practical meaning of the open-world assumption.

In future projects I will specify competency questions before any schema, keep inferred data separate from source data, and pair OWL with closed-world validation from the start.

## AI Audit Log

**Key prompts and strategies.** I used Claude (Anthropic) throughout as a development aid. I asked it to plan the coursework against the brief and the marking grid, then gave it each lecture deck so its suggestions used the module's methods (Keet and Khan competency question types, CLaRO templates, the Topic 7 architecture). I required step-by-step approval, plain names instead of codes, and asked it to test every artefact by running HermiT, SHACL and the queries before I reviewed them.

**Incorrect or flawed AI output, and how it was corrected.**

1. *Invalid datatype.* The generated ontology gave `performedAt` the range `xsd:date`. HermiT refused to load the ontology because `xsd:date` is outside the OWL 2 datatype map; the range was changed to `xsd:dateTime`.
2. *OWL 2 DL violations in the plan.* The first axiom plan made `isPartOf` both transitive and asymmetric and declared a datatype property inverse functional. Checking against OWL 2 DL restrictions showed both are illegal (non-simple properties cannot be asymmetric; datatype properties cannot be inverse functional), so `hasInstrument` became the asymmetric example and `owl:hasKey` replaced the inverse functional datatype property.
3. *Faults hidden by a test stand-in.* Testing against an rdflib stand-in hid faults that real Fuseki exposed: repeated rows, stored facts shown as inferred (a `FILTER` inside `GRAPH` cannot see outer variables), and federation failing twice, with HTTP 403 from Wikidata for Java's default User-Agent and Jena's "Incompatible bindings" error inside `SERVICE`. I diagnosed each from Fuseki's responses and fixed it.
4. *Unverified identifiers.* Proposed Wikidata item numbers could not be verified, so I rejected hard-coded identifiers and linked manufacturers through their Wikipedia articles, letting the federated query resolve Wikidata items itself.

**My design decisions versus accepted suggestions.** I chose the domain (process monitoring, inspired by my work at Nestling and agreed with the module coordinator and the company), excluded all company data, chose the public Tennessee Eastman Process as the data source, chose Protégé and Flask, and required readable naming. I accepted suggested modelling patterns (SOSA alignment, defined classes, SHACL alongside OWL, the three named graphs) after confirming each one in Protégé or by test results.
