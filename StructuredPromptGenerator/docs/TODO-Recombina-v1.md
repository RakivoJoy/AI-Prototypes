# Recombina v1: Primo candidates and element exports

Produce the requested 8 + 8 Primo artwork candidates with complete A/B/C/D elements, preserve the generated data together in one JSON file, and export each element type to a line-oriented text file for other programs.

**Approval: Approved by the user.** Implement one item at a time and verify its criteria before marking it Done. The backlog's `v1` name identifies this delivery; the existing Recombina Canvas contracts use schema version `0.2`.

## Evidence and current behavior

- Compared local `main` (`7ae1e14`) with `feature/ABCD-Recombina` (`cf565f6`). No remote fetch was needed for this local comparison.
- This branch adds `03-element-refinement.system.txt`, `04-publication-text.system.txt`, and the element, publication-text, and published-artwork schemas. It also updates agent commit instructions. The concepts and styles prompts/schemas are unchanged from `main`.
- `src/generation.py` already supports a concepts call producing exactly eight A/B pairs and a styles call producing exactly two C/D pairs for one originating concept. The current CLI runs one stage at a time; the README describes manually copying a concept into styles input.
- `src/cli.py` saves each stage's JSON separately in `artifacts/` and prints the same document to stdout. It does not orchestrate a complete batch or export text files.
- `batch.schema.json` already supports application-assigned concept/style IDs, style-to-concept references, news, and draft/ready status. It permits incomplete counts, so schema validation alone does not establish a complete Primo batch.
- `generation-job.schema.json` names Primo, Secondo, and Terzo, but does not explain the requested 8 + 8 grouping. The published-artwork schema requires publication text, image-generation metadata, and an image path; those values must not be invented for prompt candidates.
- The project uses Python >=3.12, uv, jsonschema, pytest, and Ruff. No additional dependency is currently justified. Unit tests use fake completions; the opt-in integration test exercises styles for the first concept only.
- This plan follows [the existing ICE template](ICE-BACKLOG.md). The `docs/templates/ICE-BACKLOG.md` path in `AGENTS.md` does not exist; correcting that reference is outside this delivery.

## Confirmed methodology and scope

The user has defined Primo and limited this delivery to Primo. The accompanying [Recombina Canvas context](RECOMBINA_CANVAS.md) describes the baseline as eight concepts, two originally associated styles per concept, and sixteen complete Primo descriptions. Both original styles produce Primo candidates; neither is a mutation of the other. These counts match the existing concepts and styles response contracts.

Every candidate has exactly four elements, ordered A, B, C, D:

| Element | Responsibility | Exclude |
| --- | --- | --- |
| A: Subject & Composition | Subjects, objects, symbolism, spatial arrangement, framing, visual structure | Palette, lighting, material, emotional tone |
| B: Tone & Presence | Emotional atmosphere, conceptual attitude, energy, expressive presence | Specific objects, layout, palette, lighting, technique |
| C: Surface & Paint Handling | Medium, material, texture, mark-making, rendering technique | Subject, composition, emotional narrative, palette, lighting |
| D: Color & Light | Palette, color relationships, illumination, contrast, tonal values | Subject, layout, emotional narrative, material technique |

A + B form the Concept; C + D form the Style. Keep these boundaries strict with limited natural-language flexibility. Each element must work independently for future recombination. The current generation policy focuses on painting with a coherent paint medium per style and no mixed media; experimental means experimentation within painting. Broader stored medium families remain valid for compatibility. D targets 60–70 words; A/C remain 40–50 and B 30–50. Sequential styles calls share earlier D descriptions to encourage palette variety across all sixteen styles. Painting adherence and palette variety remain human-review criteria; no live quality improvement is claimed by offline tests.

**Primo (0%)** preserves the original Concept and its originally associated Style, with all four elements unchanged. Future percentages count changed element slots relative to reference DNA: one slot is Secondo (25%), two are Terzo (50%). An intact-pair crossover is a distinct lineage operation even when two slots differ. These future operations explain the methodology only; do not implement them, genetic breeding, or fictional artists as prerequisites.

Assemble each complete prompt deterministically from unchanged A/B/C/D prose in that order. Titles, news references, URLs, and compatibility tags remain metadata. Do not use another LLM call to rewrite the assembled prompt. The immediate output is descriptions and assembled prompts for human inspection, without image generation or publication. Refinement and publication-text generation are outside this Primo delivery.

All project files belong inside `StructuredPromptGenerator/`, including documentation, source, tests, and ignored generated artifacts; do not add project files to the monorepo root.

## Confirmed export ordering and artifact grouping

- A and B each contain eight lines, one per concept in concept order. Do not repeat those lines for the second style.
- C and D each contain sixteen lines. Lines 1–8 contain each concept's first original style in concept order, aligned with A/B lines 1–8. Lines 9–16 contain each concept's second original style in the same concept order.
- For a one-based concept index `i` (1–8), its first Primo uses A[i], B[i], C[i], D[i]; its second uses A[i], B[i], C[i+8], D[i+8]. Candidate ordering in the combined JSON follows these same two groups of eight.
- Export each source entry once. Do not remove distinct source entries merely because their generated text happens to match.
- Group files under `artifacts/` by date and hour. Files saved during the same hour share the same folder; do not create a separate folder per run.
- Prepend one shared UTC timestamp (`YYYYMMDDTHHMMSS`) to every file in a set. Example names are `20261128T221242-primo.json` and `20261128T221242-artwork-element-A.txt` (likewise B/C/D). Additional sets in the same second get a shared suffix such as `_002`.
- Capture the save timestamp once for the set, so a write crossing an hour boundary cannot split its five related files across folders. Preserve previous files using exclusive creation rather than overwriting.

## Approved CLI workflow and text format

- **Default generation/F5:** Generate the full Primo batch, save the combined JSON, and automatically export all four text files. Export requires no separate invocation or opt-in flag. Update the Visual Studio Debug arguments to select this complete workflow rather than concepts-only generation.
- **Separate offline export:** Also provide a command accepting an existing combined JSON file. Validate it and write the four text exports without model configuration or LM Studio access. Reuse the same export transformation as automatic generation. Save the new exports under the current UTC date/hour with a fresh shared timestamp; preserve the input JSON and prior outputs. Report the source JSON and saved paths on stderr.
- **Text format:** Only element text, UTF-8 without a BOM, one physical line per element, embedded line breaks converted to spaces, commas replaced with semicolons for ComfyUI delimiter compatibility, no labels or blank separator lines, and a final newline. Canonical element text remains unchanged in JSON; normalization applies only to text exports.

## Prioritization

Score each factor from 1 to 10 using the evidence available at triage.

- **Impact** measures contribution to the complete Primo and export workflow: 1 is small, 10 is major.
- **Confidence** measures evidence supporting impact and effort: 1 is an early hypothesis, 10 is strong evidence.
- **Ease** measures straightforwardness including effort, risk, and dependencies: 1 is hardest, 10 is easiest.

**ICE = Impact × Confidence × Ease.** Review higher-scoring open items first while respecting dependencies. Scores are provisional until the open decisions are resolved.

| ID | Backlog item | Impact | Confidence | Ease | ICE | Status |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| RC-01 | Confirm Primo and combined JSON contract | 10 | 8 | 7 | 560 | Done |
| RC-02 | Generate complete A/B/C/D Primo candidates | 10 | 8 | 6 | 480 | Done |
| RC-03 | Export A/B/C/D as line-oriented text | 9 | 9 | 8 | 648 | Done |
| RC-04 | Connect the workflow to CLI and artifact saving | 9 | 8 | 7 | 504 | In progress |
| RC-05 | Verify the complete workflow and document usage | 8 | 8 | 7 | 448 | In progress |
| RC-06 | Record model settings and generation timings | 8 | 9 | 8 | 576 | Done |
| RC-07 | Use the loaded LM Studio model | 9 | 9 | 8 | 648 | Done |
| RC-08 | Retry generation with a configurable fallback model | 9 | 9 | 7 | 567 | Done |

Use **Ready** for work that can start, **In progress** for active work, **Blocked** when a dependency prevents progress, **Later** for deferred work, and **Done** only after acceptance criteria have been verified. Approval is recorded. RC-01 through RC-03 are complete; RC-04 and RC-05 have pending manual/live checks. Implementation follows this dependency order: RC-01, RC-02, RC-03, RC-04, RC-05.

## Backlog items

### RC-01 Confirm Primo and combined JSON contract

Translate the approved Primo definition into an explicit data contract before orchestration is implemented. Prefer the existing batch schema when it fits. Add or change a contract only where needed to represent candidates, their grouping, and provenance. Keep prompt candidates separate from published-artwork records that require image-generation facts.

Dependencies: approval recorded. Primo semantics, baseline counts, grouping, export row policy, UTC clock basis, and automatic plus offline export workflows are confirmed.

**Acceptance criteria**

- [x] Document the approved meaning of Primo, the exact 8 + 8 grouping, and the rule that maps every candidate to its A/B/C/D sources.
- [x] Represent sixteen original pairings from eight concepts and two styles per concept. Each candidate has exactly one A/B/C/D, preserves their original values, and uses a style associated with its own concept. Do not invent a competing schema; surface any required contract extension for review.
- [x] Define the single combined JSON document, its stable ordering, application-assigned IDs and relationships, and how consumers locate each candidate's elements without guessing.
- [x] Preserve news references, concept metadata, style metadata, element text, tags, and avoid_tags. Do not fabricate publication titles, image paths, seeds, or workflow IDs.
- [x] Add a sanitized complete fixture that demonstrates the approved counts and both groups, with an explicit fixture version for later evaluation.
- [x] Validate the fixture against the chosen schema and test application-level invariants, including counts, unique IDs, valid references, and the approved grouping rules. Invalid examples fail deterministically.
- [x] Read and update the relevant prompt/schema README files together with any contract changes; preserve the separate concepts and styles response contracts unless an approved rule requires a change.

**Completion**  
Verified: 15 contract tests pass after an initial failing import. Synthetic fixture v1, local schema resolution, invalid counts/IDs/references/order/blank text, and exact prompt validation are covered. The Primo envelope reuses the unchanged batch schema; model prompts and response contracts are unchanged. Commit: RC-01.

### RC-02 Generate complete A/B/C/D Primo candidates

Connect concept generation to style generation using the existing validated model-call function and an explicit injected transport. Keep orchestration separate from CLI, HTTP configuration, and file writing. Reuse the originating A/B unchanged when attaching its C/D styles according to RC-01.

Dependencies: RC-01. The confirmed baseline uses one concepts call followed by eight styles calls. Start with sequential calls; concurrency, retries, and resume support need demonstrated benefit and are not required by this draft.

**Acceptance criteria**

- [x] Write and run failing offline tests first for the approved orchestration behavior, then implement the smallest passing change.
- [x] A valid news input produces the approved two groups of eight complete candidates, with exact source relationships and deterministic ordering verified using distinguishable fake responses.
- [x] Every styles request receives its intended originating concept, preserves that concept's A/B, and uses the existing C/D system prompt and response schema.
- [x] Assemble each prompt deterministically from A, B, C, and D in that order without modifying their text. Keep metadata out of the prompt and test exact assembly without a model. No extra LLM rewrite call is made.
- [x] Keep model choice explicit and reasoning mode configurable per call, as described in the methodology context. Document defaults and test setting propagation with a fake transport; do not hard-code a particular model as a prerequisite.
- [x] Assign IDs in application code and validate the complete result against RC-01, including news grounding and cross-references.
- [x] Reject invalid news before any model call. A failed or invalid style response reports failure and never returns an incomplete batch as successful.
- [x] Existing standalone concepts and styles behavior remains covered by passing tests. Any approved style-direction behavior is passed explicitly and tested.

**Completion**  
Verified: eight pipeline tests pass after the initial failing test run; 32 pipeline/contract/generation tests pass together. Coverage verifies nine calls, unchanged source metadata, group ordering, per-stage reasoning and style direction, early input rejection, and stopping on a failed styles call. Commit: RC-02.

### RC-03 Export A/B/C/D as line-oriented text

Transform validated combined JSON into four timestamped text files with the base names `artwork-element-A`, `artwork-element-B`, `artwork-element-C`, and `artwork-element-D`. The export transformation must be usable without LM Studio. Keep formatting separate from model calls and artifact-directory decisions.

Dependencies: RC-01 (complete); text format approved. The export-row decision is confirmed. RC-02 is not needed to develop this item against the sanitized fixture.

**Acceptance criteria**

- [x] Write and run failing tests first for the approved row counts, ordering, and text format.
- [x] Produce four text contents with exactly eight lines each for A/B and sixteen each for C/D. RC-04 verifies timestamped filenames and UTF-8 file encoding.
- [x] Verify C/D lines 1–8 align with A/B lines 1–8 for the first styles, and C/D lines 9–16 align with those same A/B lines for the second styles. Reconstruct and verify all sixteen original Primos using the documented index rule.
- [x] Each exported element occupies exactly one physical line. Test embedded LF, CRLF, and CR plus non-ASCII text against the approved normalization/encoding rules.
- [x] Verify row-to-source mapping with distinct A/B/C/D fixture values. Preserve repeated text when it represents separate entries under the approved policy; do not silently deduplicate.
- [x] Validate the input before export and fail clearly for missing or invalid elements and references. Do not silently skip malformed entries or produce misleading row alignment.
- [x] Test final-newline and blank-line behavior explicitly. Export does not change the source JSON or lose its tags and provenance.

**Completion**  
Verified: eight export tests pass after an initial failing test run. They reconstruct all sixteen Primos from 8/8/16/16 lines and cover Unicode, CR/LF/CRLF and other line separators, final newlines, duplicate source text, invalid input, and canonical JSON preservation. Filename/byte encoding checks are completed with RC-04 file writing. Commit: RC-03.

### RC-04 Connect the workflow to CLI and artifact saving

Expose the approved full workflow through the existing CLI and save the combined JSON together with its four exports. Reuse current model/environment configuration and error conventions. Resolve run isolation and failure behavior without introducing a storage framework.

Dependencies: RC-02 and RC-03 (complete); approval recorded. Files share UTC date/hour directories under ignored `artifacts/`, with timestamps distinguishing each saved set.

**Acceptance criteria**

- [x] Add failing CLI tests using fake model responses and temporary output directories before implementing new behavior.
- [x] The generation command accepts news input and existing model connection settings, runs the complete workflow, and saves one combined JSON document and the four text exports automatically in the approved layout, without requiring a separate export invocation or flag.
- [x] Use the approved clock basis for date/hour directories and timestamped filenames. One save timestamp determines all five filenames and their shared folder. Test two saves within an hour, saves in different hours, and a set whose writes cross an hour boundary.
- [x] Preserve prior runs. Test destination collisions and file-write failures; errors return a nonzero exit code and do not present incomplete output as a successful completed run.
- [x] Keep stdout machine-readable for the combined JSON and report saved paths/errors on stderr, consistently with the existing CLI.
- [x] Expose complete descriptions and deterministically assembled prompts for human inspection; do not invoke ComfyUI, render images, or publish automatically.
- [x] Provide an offline export command for an existing combined JSON file. It neither requires model configuration nor contacts LM Studio, and rejects invalid input before creating exports. Test with model environment variables absent and a transport that fails if called.
- [x] Offline export creates four files using a fresh shared UTC timestamp and the current hour folder, leaves the source JSON unchanged, and reports its source and output paths. Test repeated exports and preservation of previous files.
- [x] Update `StructuredPromptGenerator.pyproj` Debug arguments so F5 runs full Primo generation with automatic text export using the existing synthetic news fixture. Document the arguments and verify their CLI behavior with fake completions.
- [ ] Record a manual Visual Studio F5 smoke check with LM Studio running.
- [x] Keep generated results under ignored artifact storage. No generated private input or model output is committed.

**Completion**  
Implemented and verified with 12 CLI/storage tests after the initial failing test run: real nine-call CLI path, actual F5 project arguments with fake completions, automatic and repeated offline exports, UTF-8 bytes, UTC grouping, shared timestamps, collisions, and cleanup. Manual F5 in Visual Studio with LM Studio has not run; the combined F5/manual-smoke criterion remains pending and this item stays In progress. Commit: RC-04.

### RC-05 Verify the complete workflow and document usage

Close the delivery with complete offline regression coverage, an opt-in live check, and reproducible quality evaluation. Schema success establishes structure; creative quality and separation of A/B/C/D responsibilities need their own review. Implementation tests belong with RC-01 through RC-04 rather than being postponed to this item.

Dependencies: RC-01 through RC-04. Any live run requires an explicitly configured local model. A pending required live or quality check keeps this item In progress.

**Acceptance criteria**

- [x] An offline end-to-end test exercises the real orchestration, validation, and exports with a fake transport, verifying all candidates, source mappings, and files rather than only their existence.
- [x] Extend opt-in LM Studio coverage to the complete approved workflow. Default tests still run without a model, server, or network.
- [ ] Evaluate C/D output against the current standalone styles workflow using the same versioned sanitized input and recorded model ID, available model configuration, system prompt/schema revisions, temperature, token budget, and reasoning setting. Keep generated evaluation output in ignored artifact storage.
- [ ] Record structural completion rate and a documented review rubric for word-count compliance, A/B/C/D boundary adherence, style differentiation, and concept compatibility. Record the baseline and full-workflow results separately; do not claim a quality improvement from schema checks alone.
- [x] Update the project root README with the approved Primo definition, full generation command, automatic F5 export, JSON structure, UTC file layout, row counts/order, text normalization, failure behavior, and separate offline export command. Document actual verified commands and limitations.
- [x] Run `uv run --locked ruff check .`, `uv run --locked ruff format --check .`, and the full default suite with `uv run --locked pytest`. Record any live checks that cannot run and leave their criteria unchecked.

**Completion**  
Implemented: full offline CLI/F5-argument coverage, opt-in nine-call live smoke test, seventeen-call standalone-styles comparison, version/configuration metadata, structural and word-count metrics, failure reports, and the human review rubric. The evaluation harness is itself exercised offline with fake responses, including success, failure evidence, and opt-in gating. Final checks: Ruff lint/format pass; 55 default tests pass; two integration tests skip because LM_STUDIO_MODEL is not configured. No live output-quality result or manual Visual Studio run is claimed. The baseline evaluation and human review criteria remain unchecked. Commit: RC-05.

### RC-06 Record model settings and generation timings

Save run metadata beside the generated artifacts using the same timestamp prefix.

**Acceptance criteria**

- [x] Successful CLI generation saves total elapsed time, model ID, and per-call timing and request settings.
- [x] Capture the server-reported model and token counts when available. Keep prompts and credentials out of metadata.
- [x] Record the total completion token count when every call reports it, and list the byte sizes and token estimates for the generated files.
- [x] Embed generation metadata in the Primo JSON and keep the companion file for quick access and exact file sizes. Verify offline export with both old and new Primo files.

**Completion**

Verified with offline CLI tests for standalone generation, all nine Primo requests, F5 arguments, and offline export. These tests also compare file statistics to the saved bytes and verify the behavior when completion counts are missing.

### RC-07 Use the loaded LM Studio model

Remove the fixed F5 model and discover loaded instances before generation.

**Acceptance criteria**

- [x] F5 and the CLI select the sole loaded language model without requiring a model argument.
- [x] An explicit model ID must already be loaded. An empty or ambiguous selection fails before inference.
- [x] Offline export makes no model discovery or completion requests.

**Completion**

Verified offline using a mocked LM Studio model list and the Visual Studio launch arguments.

### RC-08 Retry generation with a configurable fallback model

Read the fallback model key from `config.toml` and use LM Studio's native load API when automatic generation has no loaded model or its completion fails.

**Acceptance criteria**

- [x] A healthy loaded model remains the first choice. An automatic retry starts a fresh run with the fallback instance and saves only that complete result.
- [x] An explicit model, invalid input, or ambiguous selection does not trigger fallback.
- [x] Keep the fallback model in configuration and document how to change it.

**Completion**

Verified with offline tests covering the native load request, empty model list, failure during Primo style generation, invalid input, and explicit model selection. The installed fallback key was confirmed through the live read-only model list.

## Outside this delivery

Element refinement, publication-text generation, publication records, image rendering, Secondo/Terzo mutation, intact-pair crossover, genetic breeding, fictional artists, compatibility ranking, UI/gallery work, parallel model calls, and resume/retry mechanisms are not scheduled. Future recombination must distinguish intact-pair operations from individual-element changes in lineage metadata, but implementing that machinery is not a prerequisite for Primo.

## Remaining verification

- Run F5 in Visual Studio with the configured model loaded in LM Studio, inspect all sixteen original Primos and the 8/8/16/16 exports, and record the result under RC-04.
- Run the opt-in live smoke test and baseline evaluation using the README commands; record the exact model file/configuration and review both sets with the same rubric before marking RC-05 Done.
