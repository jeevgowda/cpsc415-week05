# Project conventions

## What this repository is
Week 5 lab, "Receipts to data": a program that reads a photograph of a
receipt with a vision model, returns JSON, and checks in plain code that the
numbers add up. It reports problems; it does not fix them. The design is in
[spec.md](spec.md), the build order in [plan.md](plan.md), and the goal in
[intent/receipts.md](intent/receipts.md).

## Commands
```
# set up once
python3 -m venv .venv && .venv/bin/pip install pytest ruff
# test: the no-key tests always run; the live eval runs only with OPENROUTER_API_KEY set
.venv/bin/python -m pytest -v
# run the eval on one model and print a per-receipt table
CHAT_MODEL=minimax/minimax-m3 .venv/bin/python eval.py
# lint
.venv/bin/ruff check .
```

## Conventions
- Python 3, standard library for the program; pytest and ruff for tests and
  lint (see spec.md, Dependencies).
- Lowercase module names, one file per component: `reader.py`, `checker.py`,
  plus `eval.py`. Tests are `tests/test_<module>.py`.
- Default model `minimax/minimax-m3`, second model `xiaomi/mimo-v2.6-flash`,
  both through OpenRouter, matching my Team Project 1 team's conventions.
- The only key is `OPENROUTER_API_KEY`, read from the environment.

## Working rules

For an introductory lab, follow its explicitly assigned stages; the full chain below applies to major projects. Week 1 uses its own minimal repository.

- Write or update `intent/` and `spec.md` before code. Get `plan.md` approved before implementing.
- One feature per branch and pull request. Never push to `main` directly.
- Never commit `.env` or `.claude/settings.local.json`.
- This is the Week 5 introductory lab. Stages assigned: intent, spec, plan,
  and tests. No branches or pull requests yet. Commit to main.
- Libraries and build tools are allowed. Name each dependency in spec.md
  under Dependencies, with the reason, before installing it; a hook blocks
  installs that spec.md does not list.
- images/ and images/expected.json are the answer key. Never edit them. If
  a test disagrees with the key, say so and stop.
- Tests live in tests/ (Python) or src/test (Java). Tests that call a model
  are marked and are skipped when no API key is set.
- Regrade exception (December 23, 2026): the regrade is on the branch
  `week05-regrade`, because `main` already holds Week 6's work at the root.

## Common mistakes
Things the agent got wrong before and must not repeat.
- **Results that were not produced.** The October CHECKS.md reported token
  counts and passes for models and receipts that were never run. CHECKS.md
  holds only output copied from real runs.
- **A guard that guards nothing.** The October `guard.py` always exited 0, and
  `settings.json` used a "pre-commit" key Claude Code does not read. Use the
  course's hook and test it with the `echo` lines before relying on it.
- **Tests that don't test the code.** The October tests copied the logic
  instead of importing `checker.py` and `parser.py`. Tests import the module
  they test.
- **An answer key that was emptied.** `images/expected.json` was `[]`. The
  images and key are copied from the course and never edited.
