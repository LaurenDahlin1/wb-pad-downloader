---
applyTo: '**'
---

# Project overview
This repo downloads data and pdfs of PADs from the
World Bank's project website.

## Workflow
- Before edits: briefly restate the goal and the plan in 3–6 bullets.
- Make changes in small steps. After each step: summarize changed files and how to verify.
- Prefer minimal diffs. Do not reformat unrelated code.
- Use comments and markdown cells, but do not number steps, especially in notebooks.

## Notebook-first development
- Prototype and validate logic in `notebooks/` first (quick experiments, inspections).
- After the approach is validated, implement the reusable version in `src/` as functions/modules.
- `src/` should be importable and testable; notebooks should call into `src/` (not duplicate logic long-term).
- If notebook code is promoted to `src/`, add/adjust tests (or at minimum a small smoke test).
- Notebooks should have a title and brief description at the top in markdown.

## Repo conventions
- Production code lives in `src/`.
- Notebooks are exploratory; keep outputs small and avoid committing large generated artifacts.
- Ask before adding new dependencies.

## Project commands
- Install: `uv sync` and be sure to update notes.md with added packages if needed.

## Python conventions
- Target Python 3.11.
- Prefer type hints. Avoid new dependencies unless necessary.

## Safety rails
- Do not commit secrets.
- If uncertain, ask for clarification or propose 2 options and recommend one.