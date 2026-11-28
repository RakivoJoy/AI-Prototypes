# System prompts

These system prompts instruct the local LLM to generate content for a specific task.

- [01-concepts.system.txt](01-concepts.system.txt) generates A/B concept pairs using the [concepts schema](../schemas/concepts.schema.json).
- [02-styles.system.txt](02-styles.system.txt) generates C/D style pairs using the [styles schema](../schemas/styles.schema.json).

Each prompt should describe the desired content, constraints, use of user-provided seed input, and what to generate when that input is empty. Require JSON output consistent with the matching schema.
