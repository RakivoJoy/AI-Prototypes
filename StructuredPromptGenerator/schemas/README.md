# Output schemas

These JSON schemas define the Recombina Canvas v0.2 data contracts.

- [Concepts](concepts.schema.json) and [styles](styles.schema.json) are the model response contracts for the two generation calls.
- [Batch](batch.schema.json) describes news, concepts, and styles as stored by the application. The first script reuses its news definition for concepts input validation.
- [Generation job](generation-job.schema.json) describes a later image-generation request and its provenance.

Each schema should declare its JSON Schema dialect and define the expected fields, types, required values, and constraints. Select a dialect supported by the validation library and confirm compatibility with the chosen LM Studio generation approach during implementation.
