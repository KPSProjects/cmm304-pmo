# Reflective Statement

## Tools and Experience

Protégé was the hardest tool, as I had never used it; fitting classes, properties and restrictions together felt unlike the relational databases I know. I used it to review how the conceptual model became an ontology. HermiT was useful, showing knowledge inferred rather than stated, and OOPS! found issues I would otherwise have missed. Flask was familiar; Fuseki and SPARQL were a new way to store and query data. Next time I would learn OWL first, and test and validate from the start.

## AI Audit Log

I used Claude (Anthropic, https://claude.ai) to plan against the brief and marking grid, explain concepts, and draft most of the ontology, queries, code and tests. I reviewed its output and test results, used the application myself, and approved the main decisions. I gave it the lecture slides and asked for plain names so a newcomer could follow the project.

**Flawed output and corrections.**

1. When I asked whether the OOPS! pitfalls were really fixed, a rescan showed the AI's fix had created a critical pitfall (P29).
2. The AI's class CriticalAsset only meant "has raised a high priority alarm". It recommended keeping the name; I chose to rename it, because one alarm does not make equipment critical.
3. The AI's review flagged that its term list merged *transmitter*, *gauge* and *measurement point* into Sensor; from equipment integration work, I know the instrument, the measured parameter and how the value reaches software must stay distinct.
4. In testing I found a Fuseki start-up failure and stale styling that the AI had reported as fixed.

**My decisions and accepted suggestions.** I chose process monitoring over the AI's licence-compliance recommendation because it connects the module to my work at Nestling Engineering. I considered the Tennessee Eastman Process suitable: well documented, complex enough for reasoning, and free of confidential data. I agreed with the suggested Middle-Out approach, because at work monitoring discussions start from equipment, its sensors and its parameters. I accepted Flask, which I knew, and Fuseki, which provides RDF storage and SPARQL updates. The main lesson: AI output must be tested, not trusted because it reports success.
