# Output schemas

These JSON schemas define the Recombina Canvas v0.2 data contracts.

Painting-only generation, avoidance of mixed media, palette variety, and word-count targets are prompt policies and evaluation criteria. The schemas retain broader medium families so existing saved documents remain valid. Schema validation alone does not verify these creative requirements. Styles input validation in `src/generation.py` also permits optional `previous_color_descriptions`: up to fourteen nonblank D strings used as batch context, without changing the output contract.

- [Concepts](concepts.schema.json) and [styles](styles.schema.json) are the model response contracts for the two generation calls.
- [Batch](batch.schema.json) describes news, concepts, and styles as stored by the application. The first script reuses its news definition for concepts input validation.
- [Generation job](generation-job.schema.json) describes a later image-generation request and its provenance.
- [Primo descriptions](primo.schema.json) wraps the unchanged batch contract in `batch` and adds sixteen `primos` records (`id`, `concept_id`, `style_id`, `prompt`). It is an application document, not a model response or published artwork. A/B live on the referenced concept; C/D live on its originally associated style. Prompts join their unchanged text with a single space between elements.

Complete Primo documents require eight concepts, sixteen styles, and a `ready` batch. Styles and Primo records are ordered as each concept's first style (eight entries), then each concept's second style (eight entries). `src/primo.py` validates counts, unique IDs, references, ordering, nonblank element text, and exact prompt assembly in addition to schema structure. It resolves the local batch reference without network access. IDs are scoped to the document; `batch_id` identifies the batch across runs.

The optional `metadata` object holds run provenance, including the model, settings, elapsed times, and token usage. Older documents without this object remain valid.

`tests/fixtures/primo-v1.json` is version 1 of the synthetic contract fixture. Its deliberately short, distinguishable fragments test structure and source mapping; they are not creative-quality examples or a model-output baseline.

Each schema should declare its JSON Schema dialect and define the expected fields, types, required values, and constraints. Select a dialect supported by the validation library and confirm compatibility with the chosen LM Studio generation approach during implementation.
