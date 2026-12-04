# AI-Prototypes

A collection of experiments in using local language models for creative workflows. The projects explore schema-validated generation, reusable artwork prompts, and presenting artwork as colored ASCII.

## Projects

| Project | What it does | Start here |
| --- | --- | --- |
| [Structured Prompt Generator](StructuredPromptGenerator/) | A Python CLI that uses LM Studio and the Recombina Canvas method to turn positive news stories into 16 artwork prompts. It validates the model's JSON and exports the prompt components as text. | [Setup, usage, and tests](StructuredPromptGenerator/README.md) |
| [The ASCII Collection](artwork-gallery/) | A static HTML, CSS, and JavaScript gallery that renders artworks as colored ASCII from a JSON collection. Its companion Python tool uses LM Studio to generate descriptions, ASCII art, and color palettes from a CSV of artwork metadata. | [Gallery source](artwork-gallery/index.html) · [Generator quick start](artwork-gallery/tools/QUICKSTART.md) |

## Run locally

- **Structured Prompt Generator** requires Python 3.12+, uv, and the LM Studio local server for generation. The project README covers setup and the offline test suite.
- **The ASCII Collection** can display its included data without LM Studio. From the repository root, run `python -m http.server 8000`, then open `http://localhost:8000/artwork-gallery/` in a browser. Use the companion generator when you want to add new artwork records.
