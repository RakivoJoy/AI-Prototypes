# Output schemas

Placeholder for JSON schemas defining the generated output for each task.

Add one schema per task, using a descriptive kebab-case filename ending in `.schema.json`, such as `example-task.schema.json`. Pair it with `../prompts/example-task.md`.

Each schema should declare its JSON Schema dialect and define the expected fields, types, required values, and constraints. Select a dialect supported by the validation library and confirm compatibility with the chosen LM Studio generation approach during implementation.

No task schemas have been supplied yet. This README is documentation, not a schema. Add concrete schemas once their output contracts are known.
