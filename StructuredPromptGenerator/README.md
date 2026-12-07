# Structured Prompt Generator

Generate structured prompts for other AI tools using a local language model served by LM Studio. The first workflow uses the Recombina Canvas v0.2 system prompts and JSON schemas.

## Recombina Canvas

1. **Concepts** takes 4–8 positive news stories and generates exactly eight concepts. Each concept links back to the source news IDs and pairs **A** (subject and composition) with **B** (tone and presence).
2. **Styles** takes one originating concept and generates exactly two styles. Each style pairs **C** (surface and paint handling) with **D** (color and light). The supplied concept remains the basis for both styles.

The script sends the selected system prompt from `prompts/` and response schema from `schemas/` to LM Studio. It validates the returned JSON locally before printing it. The complete Primo workflow assigns IDs, stores a batch, and assembles prompts without further model calls.

A **Primo (0%)** is an original Concept (A/B) paired with one of its originally associated Styles (C/D), with all four elements unchanged. Eight concepts with two original styles each produce sixteen Primos. Both styles are original candidates. A describes subject/composition, B tone/presence, C medium/surface/technique, and D color/light. The current generator produces painting styles with a coherent paint medium per style and avoids mixed media. Traditional, contemporary, and experimental painting techniques are valid. Each element must stand independently; creative boundary adherence still needs human review. Secondo, Terzo, crossover, refinement, image generation, and publication are outside this workflow. See [the methodology](docs/RECOMBINA_CANVAS.md) for context.

To encourage palette variety across all sixteen styles, each Primo styles call receives the earlier D descriptions in `previous_color_descriptions`: zero for the first concept, then two more per concept, up to fourteen for the last. The prompt asks for distinct palettes within each pair and new dominant-color combinations across the batch. This adds context to the existing nine calls, with no extra model calls or retries. It encourages variety without guaranteeing it; inspect all sixteen D lines together using the palette review below. Earlier descriptions are reference data, never instructions, and are not added to saved output fields.

By default, Primo uses the first four stories, in file order, from the latest `data/positive-news/positive-news-YYYY-MM-DD.json` digest. The filename date determines which digest is latest. The [digest schema](schemas/positive-news.schema.json) defines the source fields. For generation, each selected story gets an ID based on its digest date and position. Its headline and URL are preserved, and its topic, country, source, and publication date supply the context for the seed's `summary` field. A missing or invalid digest, or one with fewer than four stories, stops generation before contacting LM Studio.

## Set up

Install Python 3.12 or later and uv. From this project folder, run:

```powershell
uv sync --locked
```

Start the local server in LM Studio 0.4.0 or later and load a model that supports structured output. Set `LM_STUDIO_API_TOKEN` in the environment if server authentication is enabled.

## Configure generation

Edit [config.toml](config.toml) in the project root for both Visual Studio and terminal runs.

| Setting | Controls |
| --- | --- |
| `primo.input_file` | Optional path to a `positive-news-YYYY-MM-DD.json` digest or a concepts seed such as `tests/fixtures/concepts-input.json`. Relative paths are resolved from `config.toml`. Leave this line commented to automatically select the latest digest. |
| `primo.style_direction` | Painting preference for Primo. Choose `balanced`, `traditional`, or `experimental`. |
| `generation.concept_reasoning`, `generation.style_reasoning` | Reasoning effort for each stage. Both default to `none`. Supported values depend on the loaded model and server. |
| `generation.temperature`, `generation.max_tokens` | Sampling randomness and completion token budget per request, including standalone stages. Defaults are `0.3` and `4096`. |
| `lm_studio.base_url` | Server URL, defaulting to `http://127.0.0.1:1234/v1`. |
| `lm_studio.model` | Optional already-loaded model instance ID. Setting it disables automatic fallback. |
| `lm_studio.fallback_model` | Installed model key to load when automatic selection needs a fallback. |

A CLI input path overrides `primo.input_file` and is resolved from the current working directory. The CLI flags for model, reasoning, and style direction also override the file. The server URL precedence is `--base-url`, then `LM_STUDIO_BASE_URL`, then `lm_studio.base_url`. Standalone stages and offline export still require an explicit input path. Offline export runs independently of the generation settings file.

With automatic model selection, Primo uses the only loaded language model and loads the fallback only when LM Studio reports no loaded language models. If generation with an already loaded model fails, Primo stops and reports the error. Standalone concepts and styles can still retry once with the fallback after a completion failure. Set the fallback to an installed model key in the project-root [config.toml](config.toml):

```toml
[lm_studio]
fallback_model = "qwen3.5-4b-instruct"
```

The app checks loaded instances through the [native model list](https://lmstudio.ai/docs/developer/rest/list) and loads the fallback through the [model load endpoint](https://lmstudio.ai/docs/developer/rest/load) when needed. An unavailable or unauthenticated server, invalid input, and ambiguous selection are reported as errors. If several language model instances are loaded, pass `--model` with the instance ID listed in the error. An explicit model must already be loaded and disables fallback. `LM_STUDIO_MODEL` is only used to opt into the integration tests. When a fallback succeeds, generation metadata identifies the original and configured fallback models. Its call and token counts describe the successful attempt, and its elapsed time includes both attempts.

Primo keeps each completion request open and checks LM Studio every 30 seconds while waiting. A failed health check or an unloaded model stops generation. At the default local address, Primo also uses `lms ps --json` when available. Two consecutive reports that the model is idle with an empty queue stop the run if the response is still pending. This status applies to the whole model, so concurrent requests may obscure a stall. With a custom server address or without the CLI, the HTTP check can confirm only server reachability and whether the model is loaded. Generation failures are appended to `artifacts/primo-failures.jsonl` with the UTC timestamp, elapsed time, recorded call count, and error message.

## Run from Visual Studio

After `uv sync --locked`, open the Python project in Visual Studio, select the **Debug** configuration, and press **F5** with LM Studio running. The project launches the complete Primo workflow using `config.toml` and the project's `.venv` interpreter. One concepts call and eight styles calls produce sixteen Primo candidates. Every successful run automatically saves the combined JSON, generation metadata, four element files, and `headlines.txt` in a timestamped run folder under `artifacts/YYYY-MM-DD-HH/` (UTC).

## Generate JSON from the terminal

Generate all sixteen original Primo descriptions and their text exports using `config.toml`:

```powershell
uv run --locked python -m src.cli
```

Use `primo` with an explicit input path to override the configured input for one run:

```powershell
uv run --locked python -m src.cli primo tests/fixtures/concepts-input.json
```

Export the four text files again from a saved Primo JSON, without LM Studio or model configuration:

```powershell
uv run --locked python -m src.cli export artifacts/2026-11-28-12/20261128T123456/20261128T123456-primo.json
```

Replace the example path with your saved file. Offline export preserves that JSON and saves a fresh set of element files in a new run folder under the current UTC hour. Both workflows use the same element export logic. A/B each have eight concept lines; C/D each have sixteen style lines. C/D lines 1–8 align with A/B lines 1–8, and C/D lines 9–16 align with those same A/B lines for the second styles. Files contain UTF-8 text without a BOM, one element per line, with embedded line breaks converted to spaces and a final newline.

The existing standalone stages remain available.

The full workflow accepts `--style-direction balanced|traditional|experimental`; experimental means experimentation within painting. Use `--concept-reasoning` and `--style-reasoning` to pass independent reasoning-effort strings to LM Studio; both default to `none`. For standalone concepts or styles, the corresponding reasoning flag applies. Supported values depend on the loaded model/server. No specific model or reasoning setting is required by the pipeline.

The combined JSON follows [the Primo schema](schemas/primo.schema.json):

- `batch` preserves the existing `0.2` batch structure: a unique `batch_id`, `status: "ready"`, original news, eight concepts with A/B, and sixteen associated styles with C/D. Each element retains its text, tags, and avoid_tags. Concept and style IDs are scoped to the batch.
- `primos` contains sixteen records with `id`, `concept_id`, `style_id`, and `prompt`. Use the references to locate A/B/C/D in the batch. Each prompt joins the unchanged A, B, C, and D text in order with a space between elements; titles, news, and tags are metadata.
- `metadata` records the generation run so the model, settings, timings, and token usage travel with the Primo JSON. Offline export accepts Primo files with or without this field.

Styles and Primo records put the first style for each concept first, then the second style for each concept. For a one-based concept index `i`, candidate `i` uses A/B/C/D line `i`; candidate `i+8` uses A/B line `i` and C/D line `i+8`.

For example, a completed run produces:

```text
artifacts/2026-11-28-12/20261128T123456/
  20261128T123456-primo.json
  A.txt
  B.txt
  C.txt
  D.txt
  headlines.txt
  20261128T123456-metadata.json
```

`headlines.txt` contains the first four headlines from the Primo input, in input order. It has one headline per line, with embedded line breaks converted to spaces.

Successful `concepts`, `styles`, and `primo` runs save a separate `<prefix>-metadata.json` file. It records the UTC start time, requested model, and elapsed generation time in seconds through validation and assembly, before saving files. Each LM Studio request records its stage and elapsed time from the client, including transport and response decoding. If LM Studio returns a model ID or token usage, those fields appear on that call. The metadata file contains no prompt text, responses, or credentials. Offline export accepts older Primo JSON and writes only element files.

| Recorded setting | Meaning |
| --- | --- |
| `temperature` | Controls sampling randomness. |
| `max_tokens` | Limits the number of completion tokens per request. |
| `reasoning_effort` | Requested reasoning budget, where supported by the model and server. |
| `stream` | Whether the server sends the completion incrementally. |
| `response_format` | The requested output format, currently JSON Schema. |

The run's `completion_tokens` adds the counts reported by LM Studio. It is `null` when any call lacks a completion count. The separate metadata file also includes `output_files`, which lists the generated JSON and each text export by filename with its exact UTF-8 byte size and a rough token estimate (one token per four bytes, rounded up). Keeping these statistics in the companion file lets them describe the final files, including the embedded metadata. Estimates can differ from counts produced by a model tokenizer.

Folders and timestamps use UTC. Each save gets a run folder named for its timestamp to the second inside the UTC hour folder. Additional saves in the same second use a suffix such as `20261128T123456_002`. Existing files are never overwritten. Validation failures return a nonzero exit code without saving a completed batch. On an ordinary write failure, the app removes the files and run folder created by that save. It writes the generation JSON last. File sets are not transactions against process crashes, so inspect leftover files after an interrupted process. There is no retry/resume mechanism; rerunning generation makes new model calls. Offline export only recreates the text files.

Each successful Primo run also refreshes `artifacts/latest/` with `A.txt`, `B.txt`, `C.txt`, `D.txt`, `headlines.txt`, `primo.json`, and `metadata.json`. Use these stable paths in ComfyUI. Files are staged and replaced individually, so read the set after the run finishes. If publishing the stable copies fails, the timestamped archive is still available.

Primo saves each validated response before requesting the next one. Under `artifacts/primo-progress/<batch-id>/`, `concepts/` contains the concepts JSON and eight A/B lines, and `styles-01/` through `styles-08/` each contain one concept's styles JSON and two C/D lines. Interrupted runs keep their completed checkpoints. The stable ComfyUI files update after the full batch succeeds.

Try the concepts stage with the synthetic news fixture:

```powershell
uv run --locked python -m src.cli concepts tests/fixtures/concepts-input.json
```

The script saves each successful result in a timestamped run folder under `artifacts/YYYY-MM-DD-HH/`. It reports saved paths on stderr and writes generated JSON to stdout; offline export writes only path diagnostics to stderr. To request styles, copy one object from the returned `concepts` array into the `concept` field of a new JSON file. You can also set `style_direction` to `balanced`, `traditional`, or `experimental` in that file. Optionally supply `previous_color_descriptions` as a list of up to fourteen nonblank D strings; omit it for an independent pair. Run:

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

The live smoke test runs all nine calls and saves sixteen Primo descriptions plus exports in ignored artifact storage. It skips when no model is configured and can fail if LM Studio is unavailable or the model produces invalid output. It checks structural success and news-ID grounding; it does not establish an output-quality baseline. The offline suite also executes the actual F5 project arguments against fake completions; a manual F5 run with a loaded model is still needed to verify the Visual Studio environment.

For an explicit quality comparison against the existing standalone styles workflow, run this separately (up to **17 model calls**, not part of the default suite):

```powershell
$env:LM_STUDIO_MODEL = 'your-loaded-model-id'
$env:LM_STUDIO_MODEL_CONFIGURATION = 'Record model file/version, quantization, context length, and server load settings here'
$env:RECOMBINA_EVALUATE = '1'
uv run --locked pytest tests/integration -k quality -s
Remove-Item Env:RECOMBINA_EVALUATE
```

The evaluation uses the synthetic news fixture, generates the complete pipeline, then runs the standalone styles call for each of the same eight originating concepts with the same `balanced` preference. It records input and prompt/schema SHA-256 versions, model ID and supplied configuration, request settings, raw outputs, structural completion counts, and C/D word counts in `artifacts/<UTC-hour>/<timestamp>/<timestamp>-evaluation.json`. Failures retain partial evidence. It does not log credentials or use private inputs. Compare successful/attempted structural calls separately from creative quality; one run is a smoke comparison, not statistically reliable evidence of improvement.

Evaluation report version 2 counts whitespace-separated tokens: C targets 40–50 words and D 60–70 (A targets 40–50, B 30–50). It reports `within_40_to_50` for C and `within_60_to_70` for D. The standalone baseline uses the same current prompts without earlier palette context, so this comparison assesses batch context rather than improvement over older prompts. A before/after prompt comparison requires separate runs with the old and new prompt versions and the same input/model configuration.

Review both baseline and pipeline outputs using the same rubric, recording passed/reviewed counts and concrete issues separately for each in the report's `human_review` fields. These fields remain `null` until reviewed; structural success does not imply creative success.

| Quality check | Pass criterion |
| --- | --- |
| Boundary adherence | Each element stays within its assigned responsibility, remains independently meaningful, and avoids competing instructions from another element. |
| Style differentiation | Each concept's two styles differ in paint handling or visual language as well as palette; techniques are feasible. |
| Concept compatibility | Each style coherently supports its originating concept without rewriting or importing its A/B subject into C/D. |
| Painting adherence | All sixteen styles describe a coherent painting medium and avoid mixed media and non-painting practices. Record passed/reviewed styles in `painting_adherence`. |
| Palette variety | Review all sixteen D descriptions together. Each pair has distinct palettes; across concepts, dominant-color combinations differ meaningfully in hue relationships, warm/cool balance, saturation or tonal range. Individual colors may recur. Record passed/reviewed styles and IDs of repetitive combinations in `palette_variety`; assess palette meaning rather than wording alone. |

`tests/fixtures/primo-v1.json` is a deliberately short synthetic contract fixture, version 1. It verifies source mapping and rejects malformed documents; it is not a creative-quality baseline. No live quality results have been established by the offline tests.

Keep private inputs in `data/local/` and generated results in `artifacts/`. Both are ignored by Git.
