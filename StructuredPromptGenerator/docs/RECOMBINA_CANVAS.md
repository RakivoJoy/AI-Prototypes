# Recombina Canvas — Agent implementation context

Version baseline: v0.2 | Immediate scope: first Primo descriptions

## Purpose

Recombina Canvas (RC), “The aesthetics of recombination,” is a modular visual generation methodology independent of any particular image model or application. The Optimistic Prism (TOP) is its first application within GrappAI: positive news inspires visual concepts, local models generate descriptions and images, and a human curates the results.

RC separates what an image communicates from how it is visually realized. Its central idea is that independently described elements can later be recombined without requiring an LLM to reinvent an entire image prompt.

## Artwork DNA

Every candidate has exactly four ordered elements:

| Element | Name | Responsibility | Exclude |
|---|---|---|---|
| A | Subject & Composition | Subjects, objects, symbolism, spatial arrangement, framing and visual structure | Palette, lighting, material and emotional tone |
| B | Tone & Presence | Emotional atmosphere, conceptual attitude, energy and expressive presence | Specific objects, layout, palette, lighting and technique |
| C | Surface & Paint Handling | Medium, material, texture, mark-making and rendering technique | Subject, composition, emotional narrative, palette and lighting |
| D | Color & Light | Palette, color relationships, illumination, contrast and tonal values | Subject, layout, emotional narrative and material technique |

A + B form the **Concept**. C + D form the **Style**. Keep the boundaries strict, with limited flexibility where natural language requires it. Each element must be meaningful independently and suitable for later recombination. The current generator focuses on painting, including traditional, contemporary, and experimental painting techniques, with a coherent paint medium per style and no mixed media. Broader medium families remain in the storage schemas for compatibility with existing documents.

Writing targets are A 40–50 words, B 30–50, C 40–50, and D 60–70. D names a palette and explains its color relationships and light. Each styles call receives earlier D descriptions from the same batch to encourage variety across all sixteen styles, while preserving concept compatibility. Palette variety and painting adherence require human review; JSON validation checks structure.

## Primo and future recombination

- **Primo (0%)**: original concept and its originally associated style, with all four elements unchanged.
- **Secondo (25%)**: one of the four elements replaced or changed relative to the reference DNA.
- **Terzo (50%)**: two elements replaced or changed relative to the reference DNA.
- **Crossover**: exchanging intact Concept or Style pairs between candidates; distinguish this operation from individual-element changes in lineage metadata.

Example: P1 = A1 B1 C1 D1; P2 = A2 B2 C2 D2. A1 B1 C2 D2 is an intact-style crossover and differs in two elements from P1. The percentage counts changed element slots, not textual similarity or image-model denoising strength.

Implement Primo only now. Do not implement Secondo, Terzo, crossover, fictional artists, or genetic breeding as prerequisites.

## First Primo generation flow

1. Accept a validated news batch (normally four or eight positive news stories). Each story has an ID, headline, summary and URL. The concept generator sees the selected stories collectively.
2. Use the existing concept system prompt and corresponding JSON response schema to generate eight distinct concepts. Each concept contains A and B, a concept title, source-news references and the metadata required by the existing contract. News connections may be explicit or loosely symbolic, but must be meaningful.
3. Generate concept-specific styles using a separate LLM call and the existing style prompt/schema. The v0.2 baseline is 16 styles across eight concepts (two per concept). Each style provides C and D and retains its association with its source concept. Preserve LLM-generated compatibility tags according to the existing schemas.
4. Assemble one Primo DNA candidate for each original concept/style pairing. With the baseline counts this yields 16 Primo descriptions, before image seeds or image generation variants. Both styles associated with a concept are original Primo candidates, not mutations of each other.
5. Assemble the image prompt deterministically from A, B, C and D in that order. Preserve the individual elements separately. Use natural-language prose, not keyword soup. Do not ask the LLM to rewrite the complete DNA into a new prompt at this stage, since that could blur element boundaries.
6. Validate and inspect the descriptions before sending anything to ComfyUI. The immediate deliverable is structured Primo descriptions and assembled prompts, not generated images or a published gallery.

## Illustrative example (not a JSON contract)

News inspiration: a community restores a damaged wetland.

Concept title: The Return of Water

- A: A network of branching waterways surrounds a small island of newly emerging reeds, viewed from above in an asymmetrical composition.
- B: A quiet sense of recovery and patient renewal, with restrained but unmistakable vitality.
- C: Layered gouache with dry-brushed marks and irregular granulated washes on textured paper.
- D: Muted teal and moss green balanced by pale ochre, with diffuse illumination and gentle value transitions.

Primo image prompt: concatenate the four descriptions above in order. The news headline, source URL, title and compatibility tags are metadata, not automatically part of the image prompt.

## LLM and orchestration responsibilities

- Use one local LLM via LM Studio, with multiple independent calls. Gemma 4 12B is the previously discussed starting model, not a hard dependency.
- Reasoning mode must be configurable per call. Do not assume one setting is best for every task.
- Use structured JSON responses and validate against the existing schemas. Keep model-specific decoding adaptations separate from canonical validation.
- The LLM creates concepts, styles and compatibility metadata. The orchestrator owns pairing, IDs where required by the contracts, DNA assembly, validation, execution state and later image generation jobs.
- Concept titles and final artwork titles are distinct. Publication text can be generated later; do not make it a dependency for first Primo descriptions.
- Candidate JSON can be saved as temporary development output for inspection and debugging. Only published artworks are intended to become durable production gallery records.

## Instructions for Codex

Inspect the repository before implementing. Locate the existing Recombina v0.2 prompts and JSON schemas (including `01-concepts.system.txt`), LM Studio integration, and current tests. Treat those actual files as authoritative for field names, types, identifiers and response shapes. This document explains the methodology; it does not replace the prompts or schemas. Do not invent a competing JSON contract or silently change existing contracts.

Implement the smallest working Primo description pipeline using the existing project structure and conventions. Keep concept generation, style generation, validation and deterministic assembly separately testable. Report missing files or conflicting assumptions before making contract changes.

Acceptance checks:

- Valid input produces the expected number of concepts and associated styles under the configured batch contract.
- Every Primo has exactly one A, B, C and D from its original pairing; no cross-concept style swapping or element mutation.
- Source references and concept/style associations remain traceable.
- Invalid model responses are rejected or handled explicitly; never silently accept malformed JSON.
- Prompt assembly is deterministic and does not modify element descriptions.
- Tests can exercise assembly and validation without running LM Studio or ComfyUI.
- First run exposes structured descriptions for human review; no automatic publication.

## Scope and verification note

This brief reconstructs the agreed v0.2 methodology from project discussions, not from an inspection of the original ZIP or current repository. The 16-Primo output count follows the eight-concept/two-style baseline; confirm it against the actual configuration. The example, deterministic assembly details and acceptance checks are implementation guidance, not newly approved schema fields. If the repository differs, surface the discrepancy rather than silently overriding it.
