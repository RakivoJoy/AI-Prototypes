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

## Unit tests on GitHub

GitHub Actions runs every configured project’s offline unit suite when a pull request opens or receives new commits. The **run-tests** workflow passes when all project test jobs pass. The `main` ruleset requires its final check, **StructuredPromptGenerator unit tests**. The check uses that name for compatibility with the existing rule and includes every job listed in `run-tests.needs`. StructuredPromptGenerator uses Python 3.12, uv, and pytest. Its live LM Studio tests run separately.

To verify a branch before opening a PR:

1. Push the branch to this repository.
2. Open or reuse an issue titled `Run tests: <branch-name>` and apply the **run-tests** label. Remove and reapply the label to request another run, or select the branch under **Actions → run-tests → Run workflow**.
3. In **Actions → run-tests**, wait for the run to pass for the commit you plan to submit. If you push another commit, verify it before opening the PR. GitHub reruns the tests on the PR.

The issue-label workflow becomes available after it reaches `main`. GitHub enforces the required check when merging a PR into `main`.

When another project adds an offline test suite, add a job to [the unit test workflow](.github/workflows/python-unit-tests.yml) with that project’s working directory, runtime, and test command. Add the job ID to `run-tests.needs` so failures block the required check. The gallery currently has no automated test suite.
