# Plan

Implements [spec.md](spec.md) (approved December 23, 2026). Replaces the
October plan, which had no questions, no approval, and no split proof.

## Files to create or change
| File | Purpose |
|---|---|
| `tests/test_checker.py` | No-key tests of `checker.py` on hand-written receipts, written before it |
| `checker.py` | Rewrite: the three arithmetic rules plus the discount-sign rule |
| `tests/test_reader.py` | No-key tests of `parse_reply` on hand-written replies, written before it |
| `reader.py` | New (replaces `parser.py`): the vision call and `parse_reply` |
| `tests/test_eval.py` | Live eval as pytest tests, skipped without a key, written before `eval.py` |
| `eval.py` | Replaces `eval_receipts.py`: compare a folder with its `expected.json`, print a table with tokens, save to `runs/` |
| `tests/conftest.py`, `pytest.ini` | Make the modules importable from `tests/`, and register the `live` mark |
| `parser.py`, `eval_receipts.py`, `test_parser.py`, `test_checker.py` (root) | Removed: replaced by the files above |
| `CHECKS.md`, `README.md` | Rewrite from real output |

## Order of work
Each step is test-first: write the tests, run them and see them fail (red),
commit, write the code, run them again (green), commit.

1. **Checker:** tests, then `checker.py`.
2. **Reader:** tests for `parse_reply` and `build_request`, then `reader.py`.
   (`build_request` added after Q1.)
3. **Eval:** `tests/test_eval.py`, then `eval.py`; run on both models. The eval
   stops if the images and `expected.json` don't match, and prints the number
   of model calls and each receipt's `finish_reason`. (Added after Q2.)
4. **Lint:** `ruff check .`; record the findings, fix them, rerun the tests.
5. **Break the loop** (lab step 4): done by me in my own terminal and a fresh
   Claude Code session in this folder, so the hook is loaded.
6. **My own receipts** (lab step 5): needs my own photos.
7. **CHECKS.md and README.md.**

## Risks
- **The tests pass for the wrong reason.** A test that copies the logic
  instead of importing it (the October mistake) passes whatever the code does.
  Every test imports the module it tests, and the first run of each must be red.
- **The eval costs more than planned** if it calls the model once per test
  (five tests × five receipts). A module-scoped fixture caches one call per
  image per model.
- **Hidden reasoning empties mimo's replies** (`finish_reason: length`). The
  per-model reasoning setting turns it off for mimo; an empty reply is a failed
  read, not a crash.
- **A correct read is marked wrong** because of how it's compared: merchant
  word order (receipt 05), items as lines rather than units (receipt 02), or
  the discount's sign (receipt 03). The spec settles each; a remaining failure
  is classified in CHECKS.md as model misread or spec ambiguity.
- **The hook doesn't fire** in step 5 if Claude Code was started in another
  folder or not restarted. Proof: the `echo` test, and the hook's message in
  the session.
- **Blast radius:** the code reads `images/` and writes only `runs/`. The hook
  blocks edits to the answer key.

## Proof

### Tests that need no key
| Command | Proves |
|---|---|
| `.venv/bin/python -m pytest tests/test_checker.py -v` | The arithmetic rules on hand-written receipts: a correct receipt has no problems; a wrong total, a wrong subtotal, a wrong line total and a negative discount are each reported with the amount they're off by; a receipt with no subtotal or tax still checks. |
| `.venv/bin/python -m pytest tests/test_reader.py -v` | Parsing on hand-written replies: clean JSON, JSON inside prose, JSON in a code fence, a reply that isn't JSON, an empty reply, a missing total. **And the request, with nothing sent:** the image's data URL decodes to the file's bytes with the right type, mimo gets reasoning off and minimax doesn't, and `CHAT_REASONING` overrides both. No model is called. |
| `.venv/bin/python -m pytest -v` with no key set | All no-key tests pass and every live test shows as skipped. |

On their own, these prove the code does what the spec says with the inputs I
wrote. They prove nothing about how well a model reads a receipt.

### The eval, which needs a key
| Command | Proves |
|---|---|
| `CHAT_MODEL=minimax/minimax-m3 .venv/bin/python eval.py` and the same with `xiaomi/mimo-v2.6-flash` | How each model reads the five receipts compared with `images/expected.json`: merchant, date, number of items, total, and whether the checker finds problems, with tokens in and out and `finish_reason` per receipt. It prints "5 model calls"; any other number means the cache or the loop is wrong. |
| `.venv/bin/python -m pytest -m live -v` with the key set | The same comparison as named tests, such as `test_total[receipt-01.png]`, which step 5 breaks on purpose. |

### Lint
`.venv/bin/ruff check .`: the findings are recorded before they're fixed.

## Subagents and parallel work
None.

## Questions I asked of this plan
I chose these two from the lab's list. The agent answered each, and the plan
changed as shown.

**Q1. "Which tests run without the key, and what do they prove on their own?"**
Answer: `test_checker.py` and `test_reader.py`. They prove the arithmetic
rules and the parsing on inputs I wrote, and nothing about how well a model
reads a receipt. But no no-key test covered how the request is built: the
image's data URL and its type, and which model gets reasoning turned off. A
bug there would only show up as a billed, failed call.
**What changed:** the request is built by its own function, `build_request`,
with no-key tests (step 2 and the Proof table).

**Q2. "What could break in step 3 (the eval), and how would I notice?"**
Answer: calling the model once per test would cost five times as much, and
nothing would show it; an image missing from `expected.json`, or an entry
with no image, would be skipped silently (a real risk for `my-receipts/`);
and a reply emptied by hidden reasoning would look like any other misread.
**What changed:** the eval stops if the images and `expected.json` don't
match, prints the number of model calls (5 per model), and shows each
receipt's `finish_reason` (step 3 and the Proof table).

**Approved by:** Jeevan Gowda Kumaraswamy, December 23, 2026
