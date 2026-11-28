# Structured Prompt Generator

Generate purpose-specific prompts for other AI tools and large language models using a local LLM served by LM Studio. Generated output will be structured JSON that follows the schema selected for the task.

## Project status

This project is in its initial planning stage. The Visual Studio Python project exists, but `StructuredPromptGenerator.py` is currently empty. Model calls, prompt selection, JSON validation, and input handling are not implemented yet.

System prompts and JSON schemas will be supplied as the first generation workflows are defined. The `prompts/` and `schemas/` folders contain documentation placeholders for those files.

## Intended workflow

1. Select a system prompt and its matching JSON schema for the desired output.
2. Optionally provide seed input, such as a topic, description, constraints, or starting idea.
3. If the input is empty, have the local LLM generate a random idea within the selected system prompt's instructions.
4. Send the generation request to the local model through LM Studio.
5. Parse the response as JSON and validate it against the selected schema.
6. Make the validated result available for use with another AI tool or LLM.

Here, **seed input** means starting content supplied by the user. It does not mean a numeric random seed or imply reproducible model output. The exact behavior of random generation will be defined with the first system prompts.

## System prompts and schemas

Each generation task will have two complementary parts:

- A **system prompt** describes what to generate: its purpose, context, constraints, and content requirements.
- A **JSON schema** defines the output structure: its fields, types, required values, and other validation rules.

Use matching filenames to make each pair easy to identify. For example, a future task named `example-task` would use `prompts/example-task.md` and `schemas/example-task.schema.json`. These example files have not been created; the actual task definitions are still to come.

Valid JSON alone does not guarantee schema compliance, and schema compliance alone does not guarantee a useful prompt. Both structural validation and output-quality evaluation will be needed as the workflows are implemented.

## Repository layout

```text
StructuredPromptGenerator/
|-- README.md                         # Project purpose, workflow, and setup status
|-- AGENTS.md                         # Instructions for AI-assisted development
|-- StructuredPromptGenerator.slnx    # Visual Studio solution
|-- StructuredPromptGenerator.pyproj  # Visual Studio Python project
|-- StructuredPromptGenerator.py      # Empty entry point
|-- prompts/
|   `-- README.md                     # System prompt placeholder and conventions
|-- schemas/
|   `-- README.md                     # JSON schema placeholder and conventions
`-- docs/
    `-- ICE-BACKLOG.md                # Backlog template
```

## Local setup

The intended runtime is Python with a local LLM available through LM Studio. The Python version, dependency tooling, model, and connection settings have not been selected yet.

To prepare for implementation:

1. Install LM Studio and obtain a model suitable for your hardware and generation tasks.
2. Load the model and start its local server in LM Studio.
3. Open `StructuredPromptGenerator.slnx` in Visual Studio with Python support, or open this directory in your preferred editor.

There is no runnable generation command yet. Python installation steps, dependencies, LM Studio connection settings, and an end-to-end example will be documented when the first workflow is implemented.

Keep credentials in environment variables or a secret store if authentication is needed. Keep downloaded models, private inputs, and generated results out of Git. The existing `.gitignore` reserves `models/local/`, `data/local/`, and `artifacts/` for those local files.

## Verification

No automated tests, Ruff configuration, or `pyproject.toml` exist yet. Documentation and placeholder files can be checked for whitespace errors with:

```text
git diff --check
```

When application behavior is added, use deterministic pytest tests with a fake model client for input handling, JSON parsing, and schema validation. Live LM Studio calls should remain opt-in. Record the model, generation settings, prompt/schema versions, evaluation cases, and baseline metric when comparing output quality.

## Next steps

- Add the initial system prompts and matching JSON schemas.
- Define the seeded-input and empty-input behavior for the first task.
- Select the Python version and minimal dependencies.
- Implement one end-to-end generation workflow with schema validation.
- Add automated tests and document verified setup and usage commands.
