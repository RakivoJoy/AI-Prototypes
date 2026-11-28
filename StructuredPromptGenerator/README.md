# Structured Prompt Generator

Generate structured prompts for other AI tools using a local language model served by LM Studio. The first workflow uses the Recombina Canvas v0.2 system prompts and JSON schemas.

## Recombina Canvas

1. **Concepts** takes 4–8 positive news stories and generates exactly eight concepts. Each concept links back to the source news IDs and pairs **A** (subject and composition) with **B** (tone and presence).
2. **Styles** takes one originating concept and generates exactly two styles. Each style pairs **C** (surface and paint handling) with **D** (color and light). The supplied concept remains the basis for both styles.

The script sends the selected system prompt from `prompts/` and response schema from `schemas/` to LM Studio. It validates the returned JSON locally before printing it. The batch and generation-job schemas describe later stages such as storing IDs and composing or recombining image prompts.

Each call currently requires input. A concepts request with no news is rejected because the concept prompt needs real input news IDs. The general idea of random generation without input is deferred until there is an explicit contract for it.

## Set up

Install Python 3.12 or later and uv. From this project folder, run:

```powershell
uv sync --locked
```

Start the LM Studio local server and load a model that supports structured output. The script defaults to `http://127.0.0.1:1234/v1`. Choose the model ID shown in LM Studio and pass it as `--model` or set `LM_STUDIO_MODEL`. Set `LM_STUDIO_BASE_URL` (or pass `--base-url`) if you use a different local address. Set `LM_STUDIO_API_TOKEN` in the environment if server authentication is enabled.

## Run from Visual Studio

After `uv sync --locked`, open the Python project in Visual Studio, select the **Debug** configuration, and press **F5** with LM Studio running. The project launches the concepts stage with the synthetic news fixture and `qwen3.5-4b-instruct`, using the project's `.venv` interpreter. Each successful run saves a new timestamped JSON file in `artifacts/`.

To try another model or input, change **Project Properties → Debug → Script Arguments**. You can remove `--model` from those arguments if you provide `LM_STUDIO_MODEL` in the debug environment. Use a model served by an endpoint that supports JSON Schema structured output.

## Generate JSON from the terminal

Try the concepts stage with the synthetic news fixture:

```powershell
$env:LM_STUDIO_MODEL = 'qwen3.5-4b-instruct'
uv run --locked python -m src.cli concepts tests/fixtures/concepts-input.json
```

The script saves each successful result under `artifacts/` with a UTC timestamp in the filename. It reports the saved path on stderr and writes the same JSON to stdout. To request styles, copy one object from the returned `concepts` array into the `concept` field of a new JSON file. You can also set `style_direction` to `balanced`, `traditional`, or `experimental` in that file. Run:

```powershell
uv run --locked python -m src.cli styles path/to/style-input.json
```

Schema validation checks the output structure, including item counts and allowed tags. The concepts stage also checks that each returned news ID was supplied. Creative quality, word counts, and adherence to the A/B/C/D writing boundaries require separate evaluation.

## Verify changes

The default test suite uses fake LM Studio responses and works offline once dependencies are installed.

GitHub Actions runs `tests/unit` on pull requests. Look for **StructuredPromptGenerator unit tests** in the PR's checks. Run the live LM Studio test separately on your machine when needed.

```powershell
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest
```

To run the live integration test, select a loaded model and explicitly target the integration directory:

```powershell
$env:LM_STUDIO_MODEL = 'qwen3.5-4b-instruct'
uv run --locked pytest tests/integration
```

The live test generates concepts from the synthetic fixture and then generates styles from the first concept. It skips when no model is configured and can fail if LM Studio is unavailable or the model produces invalid output. This smoke test checks structural success and news-ID grounding. It does not establish an output-quality baseline.

Requests use temperature `0.3`, a limit of `4096` completion tokens, and `reasoning_effort: "none"` so models that support the setting reserve the completion budget for the structured response.

Keep private inputs in `data/local/` and generated results in `artifacts/`. Both are ignored by Git.
