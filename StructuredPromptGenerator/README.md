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

After `uv sync --locked`, open the Python project in Visual Studio, select the **Debug** configuration, and press **F5** with LM Studio running. The project launches the complete Primo workflow with the synthetic news fixture and `qwen3.5-4b-instruct`, using the project's `.venv` interpreter. One concepts call and eight styles calls produce sixteen Primo candidates. Every successful run automatically saves the combined JSON and four text exports under `artifacts/YYYY-MM-DD-HH/` (UTC), with a shared timestamp in their filenames.

To try another model or input, change **Project Properties → Debug → Script Arguments**. You can remove `--model` from those arguments if you provide `LM_STUDIO_MODEL` in the debug environment. Use a model served by an endpoint that supports JSON Schema structured output.

## Generate JSON from the terminal

Generate all sixteen original Primo descriptions and their text exports:

```powershell
uv run --locked python -m src.cli primo tests/fixtures/concepts-input.json --model qwen3.5-4b-instruct
```

Export the four text files again from a saved Primo JSON, without LM Studio or model configuration:

```powershell
uv run --locked python -m src.cli export artifacts/2026-11-28-12/primo-20261128T120000000000Z.json
```

Replace the example path with your saved file. Offline export preserves that JSON and saves a fresh set of text files under the current UTC hour. Both workflows use the same export logic. A/B each have eight concept lines; C/D each have sixteen style lines. C/D lines 1–8 align with A/B lines 1–8, and C/D lines 9–16 align with those same A/B lines for the second styles. Files contain UTF-8 text without a BOM, one element per line, with embedded line breaks converted to spaces and a final newline.

The existing standalone stages remain available.

Try the concepts stage with the synthetic news fixture:

```powershell
$env:LM_STUDIO_MODEL = 'qwen3.5-4b-instruct'
uv run --locked python -m src.cli concepts tests/fixtures/concepts-input.json
```

The script saves each successful result under `artifacts/YYYY-MM-DD-HH/` with a UTC timestamp in the filename. It reports saved paths on stderr and writes generated JSON to stdout; offline export writes only path diagnostics to stderr. To request styles, copy one object from the returned `concepts` array into the `concept` field of a new JSON file. You can also set `style_direction` to `balanced`, `traditional`, or `experimental` in that file. Run:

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
