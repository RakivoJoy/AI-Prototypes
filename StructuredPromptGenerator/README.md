# Python AI project starter

Copy this directory's `README.md`, `AGENTS.md`, and `.gitignore` into the new repository root. Update this README with the project's purpose and example usage as you implement the first workflow.

## Set up the project

Install `uv`, then run these commands from the new repository root. Python 3.12 is the starter's example version. Check your required libraries and deployment environment before settling on a version. [uv installation](https://docs.astral.sh/uv/getting-started/installation/)

```text
uv init --package --python 3.12 --vcs none
uv add --dev pytest ruff
```

`uv init` creates `pyproject.toml`, `.python-version`, and a package under `src/`. `uv add` creates the environment and resolves the dependencies. Commit `pyproject.toml`, `.python-version`, and `uv.lock`. [uv project setup](https://docs.astral.sh/uv/concepts/projects/init/) · [uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)

Replace the generated example with one workflow you can run locally. Add a first behavior test in `tests/` before enabling the pytest check. For a model-backed feature, a fake response lets you check parsing and error handling without credentials. [pytest integration practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html)

## Verify changes

Once a test exists, run these commands locally and in pull-request CI. `--locked` requires the committed lockfile to match `pyproject.toml`. [uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/) · [uv in GitHub Actions](https://docs.astral.sh/uv/guides/integration/github/)

```text
uv sync --locked
uv run --locked ruff check src tests
uv run --locked ruff format --check src tests
uv run --locked pytest tests
```

Keep small sanitized test fixtures in `tests/fixtures/` when needed. Use `data/local/` and `models/local/` for local data and model files, and `artifacts/` or `checkpoints/` for generated output. Add a versioned evaluation set when the first model-backed feature has a quality target. Record its metric and baseline so an updated model or prompt can be compared against the same cases.
