# Reflective Statement

## Tools and Experience

Protégé was the hardest tool, as I had never used it; I used it to review the structure for the screenshots. Flask was familiar; Fuseki and SPARQL were a new way to store and query data, and testing Fuseki exposed a start-up crash in Claude's script. Next time I would learn OWL first and test from the start: AI output must be tested, not trusted.

## AI Audit Log

I developed this project collaboratively with Claude (Anthropic, https://claude.ai), which drafted most of the ontology, code, tests and documentation and ran most automated checks. I set the requirements, made or approved key design decisions, tested the application and reviewed the work before approving commits. ChatGPT (OpenAI, https://chatgpt.com) reviewed the coursework, including alignment claims, and helped word this statement; I evaluated its findings.

**Prompts and strategy.** I gave Claude the lecture slides and recommended SPARQL specifications, and required step-by-step approval. When Claude reported the OOPS! pitfalls fixed, I asked "You sure they were fixed?" (3 December 2026).

**Flawed output and corrections.**

1. The rescan showed a critical pitfall (P29): fixing missing domains and ranges, Claude had given the transitive `isPartOf` different ones. Both now share one union, with unchanged inferences.
2. CriticalAsset meant equipment with one high priority alarm, so the reasoner labelled Reactor 1 critical. When the ChatGPT review questioned this, Claude suggested keeping the name; I decided to rename it EquipmentWithHighPriorityAlarm, because alarm state is not engineering criticality. Version 0.3.0 keeps the logic and deprecates the old name.
3. Claude merged *transmitter*, *gauge* and *measurement point* into Sensor. From equipment integration work, I know the instrument, the measured parameter and how the value reaches software must stay distinct, so transmitter remains as a sensor's usual form and the others are excluded.

**Decisions.**

- **Mine:** process monitoring over Claude's licence-compliance recommendation, linking the module to my Nestling work; Nestling as inspiration only; Protégé; plain naming; the interface layout.
- **Together:** splitting alignment strategy (Stage 1) from justification (Stage 2).
- **Accepted after review:** the Tennessee Eastman Process; Middle-Out, because at work monitoring discussions start from equipment, its sensors and its parameters; Flask, which I knew; Fuseki, for RDF storage and SPARQL updates.
- **Reviewed or tested:** Claude's ontology, in Protégé and OOPS!, and its application.
