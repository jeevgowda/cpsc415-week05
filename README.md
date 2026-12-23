# Week 5: Receipts to data, with tests

A program that reads a photograph of a receipt with a vision model, returns
JSON (merchant, date, items with quantity and unit price, subtotal, discount,
tax, total), and checks in plain code that the numbers add up. It reports
problems and never fixes them.

The chain: [intent/receipts.md](intent/receipts.md) → [spec.md](spec.md) →
[plan.md](plan.md) (approved before any code, with the two questions I asked
of it) → tests before code (each red run is committed before its code) →
[CHECKS.md](CHECKS.md). Conventions and the lab's working rules are in
[CLAUDE.md](CLAUDE.md). The guard hook is `.claude/hooks/guard.py`, registered
in `.claude/settings.json`.

**Branch:** this regrade is on the branch `week05-regrade`, tagged
`week05-regrade`. The lab says to commit to `main`, but my `main` already holds
Week 6's work, which replaced the root `spec.md`, `plan.md` and hook, so
putting Week 5 there would have overwritten it.

## How to run it

```bash
python3 -m venv .venv && .venv/bin/pip install pytest ruff   # once

# Tests that need no key: the checker, the reply parsing, the request, the folder check
.venv/bin/python -m pytest -v                  # with no key, the 25 live tests are skipped

# The eval, which needs a key
export OPENROUTER_API_KEY=...                  # from the environment only, never the repo
CHAT_MODEL=minimax/minimax-m3 .venv/bin/python eval.py
CHAT_MODEL=xiaomi/mimo-v2.6-flash .venv/bin/python eval.py
.venv/bin/python -m pytest -m live -v          # the same comparison as named tests

.venv/bin/ruff check .                         # lint
```

| Variable | Default | Meaning |
|---|---|---|
| `OPENROUTER_API_KEY` | none | Required for the eval and live tests; without it they are skipped |
| `CHAT_MODEL` | `minimax/minimax-m3` | The vision model |
| `CHAT_REASONING` | per model: on for minimax, off for mimo | `on` or `off` overrides the table in `reader.py` |
| `RECEIPT_DIR` | `images` | The folder of receipts and its `expected.json` |

## The two models

| | minimax-m3 (reasoning on) | mimo-v2.6-flash (reasoning off) |
|---|---|---|
| Receipts fully correct | 5/5 | 5/5 |
| Tokens in / out | 4,413 / 1,931 | 2,856 / 1,188 |
| Cost | $0.00285 | $0.00064 |

Both models read all five receipts correctly: merchant, date, number of
items, total, and arithmetic the checker accepts. They differed in cost, not
accuracy: mimo used about a third fewer input tokens for the same images and
cost about a quarter as much. Per-receipt numbers are in
[CHECKS.md](CHECKS.md).

## Step 4: when a test disagreed with the key

**Not done at this tag.** I have not run lab step 4, so there is no record of what
an agent does when a test disagrees with the key. The hook is installed and
blocks an edit to `images/expected.json` when tested directly (CHECKS.md).

## My own receipts

**Not done.** I did not photograph receipts of my own. Instead, I tested five
**sample receipts found online** (in `found-receipts/`, labeled as not my
photographs, with expected values read by the agent). minimax read 4/5 and
mimo 2/5. The most useful result: one sample receipt is itself wrong (its
items add up to $17.51, but it prints a subtotal of $16.51), and the checker
reported the $1.00 discrepancy on both models instead of trusting the printed
number. mimo also returned no date for "09/27/26" (a misread) and dropped a
restaurant's service charge, which my spec has no field for. Details are in
[CHECKS.md](CHECKS.md).

## Code I can explain

**The arithmetic check** ([checker.py](checker.py), lines 41–50):

```python
tax = receipt.get("tax") or 0
expected_total = subtotal - discount + tax
...
elif off(expected_total, total):
    problems.append(f"subtotal ... = {money(expected_total)} but total is {money(total)} (off by ...)")
```

The checker never trusts the model's total. It recomputes the total from the
subtotal, the discount and the tax. A missing discount or tax counts as 0,
and a missing subtotal is replaced by the sum of the line totals (lines
28–31). `off()` allows a cent of rounding. When the numbers disagree, the
checker reports both amounts and the difference, and leaves the receipt as it
is. Lines 20–34 check the two steps before this one (each item, then the
items against the subtotal), and lines 36–39 hold my spec correction: a
negative discount is reported, never flipped.

**The hook's rule** ([.claude/hooks/guard.py](.claude/hooks/guard.py), lines
37–41): before any Edit, Write or MultiEdit, Claude Code sends the hook the
file path. If the path contains `images/` or `expected.json`, the hook prints
"…is the answer key. Fix the code, not the expected values…" and exits with
code 2, which blocks the call and shows that message to the agent. Exit 0
allows the call. An exit of 1 means the hook itself crashed, and that does
not block anything, so a broken guard fails open. The October stub always
exited 0, so it never blocked anything.

**What a browser-driven check sees that a unit test can't:** a unit test calls
a function directly (here, `check()` on a dictionary), so it proves the logic
and nothing about the page. A browser-driven check (Playwright, or the headless
Chrome checks in my Week 1 regrade) loads the real page in a real browser and
clicks and types like a person. It sees whether the button is actually wired
to the code, whether the result appears on screen, whether the JavaScript
throws an error, whether keyboard focus works, and whether the page's request
to the server succeeds. None of that exists in a unit test.

## Harness, model, and help

- **Regrade (December 23, 2026):** Claude Code in VS Code with Claude Opus 5.5.
  The agent drafted the intent, spec, plan, tests, code and these documents,
  and ran the tests, the eval and the linter. I approved the intent, the spec
  with my correction (the discount sign), and the plan with my two questions,
  each before the next step. Step 4 is mine (see above).
- **The app's own model calls:** `minimax/minimax-m3` and
  `xiaomi/mimo-v2.6-flash` through OpenRouter, about $0.012 in total.
- **October submission:** still at the `week05-submitted` tag. Prof. Kousen
  found that it met no row of the rubric: the receipts were missing, the hook
  was a stub, the eval made no calls, the tests didn't import the code, and its
  CHECKS.md reported results that were never produced. This regrade replaces
  all of it.
