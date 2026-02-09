# CLAUDE.md — AI-Prototypes

## Project Overview

**AI-Prototypes** is a greenfield repository for experimenting with AI-related prototypes and proof-of-concept projects. The repository is currently in its initial state with no source code, build tooling, or dependencies configured yet.

## Repository Structure

```
AI-Prototypes/
├── CLAUDE.md          # This file — guidance for AI assistants
└── README.md          # Project readme (placeholder)
```

## Current State

- **Initialized:** Git repository with a single initial commit
- **No source code, frameworks, or dependencies** have been added yet
- **No CI/CD, linting, testing, or build tooling** is configured

## Development Conventions

When adding code to this repository, follow these conventions:

### General

- Keep prototypes self-contained in their own directories when possible
- Include a README in each prototype directory explaining its purpose and how to run it
- Prefer TypeScript over JavaScript for new Node.js prototypes
- Prefer Python 3.10+ for Python-based prototypes

### Code Quality

- Add a `.gitignore` appropriate for the languages used before committing generated files
- Do not commit secrets, API keys, or `.env` files — use `.env.example` templates instead
- Keep dependencies minimal; prefer standard libraries when feasible

### Git Workflow

- Use descriptive commit messages that explain *why*, not just *what*
- One logical change per commit
- Branch names should describe the feature or experiment

## Commands

No build, test, or lint commands are configured yet. Update this section as tooling is added.

## Adding a New Prototype

1. Create a new directory at the repository root with a descriptive name (e.g., `llm-chat-demo/`)
2. Add a `README.md` inside explaining the prototype's purpose, setup, and usage
3. Include dependency manifests (`package.json`, `requirements.txt`, `pyproject.toml`, etc.)
4. Add any prototype-specific configuration files within its directory
5. Update this file's **Repository Structure** section if the addition is significant
