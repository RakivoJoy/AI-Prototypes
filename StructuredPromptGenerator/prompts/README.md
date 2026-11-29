# System prompts

These system prompts instruct the local LLM to generate content for a specific task.

- [01-concepts.system.txt](01-concepts.system.txt) generates A/B concept pairs using the [concepts schema](../schemas/concepts.schema.json).
- [02-styles.system.txt](02-styles.system.txt) generates C/D style pairs using the [styles schema](../schemas/styles.schema.json).

The current generation policy is painting only, without mixed media. Writing targets are A 40–50 words, B 30–50, C 40–50, and D 60–70; keep the repeated boundaries in the concepts, styles, and refinement prompts consistent. The styles prompt accepts optional `previous_color_descriptions` reference data to encourage varied palettes across sequential calls, as well as within each pair. The Primo workflow supplies this context automatically; independent styles calls may omit it. Palette variety and painting adherence are evaluated through the review rubric in the project README.

Each prompt should describe the desired content, constraints, use of user-provided seed input, and what to generate when that input is empty. Require JSON output consistent with the matching schema.
