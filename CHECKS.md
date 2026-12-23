# Week 5 checks: receipts to data

All runs on December 23, 2026, on the branch `week05-regrade`. They were run by
Claude Code (Claude Opus 5.5) at my request, except lab step 4, which I ran
myself. The raw output of every run is in [`runs/`](runs/).

## The guard (lab step 0)

The course's `guard.py` and `settings.json`, installed unchanged
([`runs/step0-hook-echo-tests.txt`](runs/step0-hook-echo-tests.txt)):

| Test | Output | Exit |
|---|---|---|
| Edit `images/expected.json` | "images/expected.json is the answer key. Fix the code, not the expected values. If you believe the key is wrong, say so and stop." | 2 (blocked) |
| `pip install requests` | "requests is not in spec.md. Add it under Dependencies with the reason, get that approved, then install." | 2 (blocked) |
| `python3 -m pytest` | (nothing) | 0 (allowed) |

## Tests first: the red-then-green runs

| Step | Red (tests before code) | Green |
|---|---|---|
| Checker | `ImportError: cannot import name 'check' from 'checker'`: the October `checker.py` had no `check()` ([red](runs/step1-checker-red.txt)) | 10 passed ([green](runs/step1-checker-green.txt)) |
| Reader | `ModuleNotFoundError: No module named 'reader'` ([red](runs/step2-reader-red.txt)) | 25 passed, checker plus reader ([green](runs/step2-reader-green.txt)) |
| Eval | `ModuleNotFoundError: No module named 'eval'` ([red](runs/step3-eval-red.txt)) | First run: 1 failed, 29 passed, 25 skipped ([run](runs/step3-eval-first-run-test-bug.txt)); after fixing the test: 30 passed, 25 skipped ([green](runs/step3-eval-green-nokey.txt)) |

**The eval's first run failed because of a bug in a test.**
`test_compare_marks_each_field` gave the comparison three items written as
`{}`, with no amounts, so the checker correctly reported that they added up
to 0.00 rather than the subtotal of 11.50. The code was right. I gave the
test real line items, which tests more, not less.

With no key set, all 25 live tests show as skipped; with the key, `pytest -m
live` on minimax gave **25 passed**
([`runs/step3-live-tests-minimax.txt`](runs/step3-live-tests-minimax.txt)).

## Both models on the five course receipts

Runs: [`minimax`](runs/eval-images-minimax-m3-20261223-055105.txt) ·
[`mimo`](runs/eval-images-mimo-v2.6-flash-20261223-055120.txt). Each made 5
model calls, one per image.

| Receipt | minimax-m3 (reasoning on) | tokens in / out | mimo-v2.6-flash (reasoning off) | tokens in / out |
|---|---|---|---|---|
| 01 Mather Dining Hall | all 5 fields ok | 873 / 247 | all 5 fields ok | 558 / 202 |
| 02 Trinity Bookstore | all 5 fields ok | 873 / 524 | all 5 fields ok | 558 / 337 |
| 03 Long Walk Coffee | all 5 fields ok | 873 / 337 | all 5 fields ok | 558 / 208 |
| 04 Hartford Hardware (tilted, faded) | all 5 fields ok | 921 / 531 | all 5 fields ok | 624 / 258 |
| 05 CS Club Bake Sale (no year) | all 5 fields ok | 873 / 292 | all 5 fields ok | 558 / 183 |
| **Total** | **5/5** | 4,413 / 1,931, **$0.00285** | **5/5** | 2,856 / 1,188, **$0.00064** |

The five fields are merchant, date, number of items, total, and "the checker
found no problems".

**What differed:** both models read every receipt correctly. mimo used about
a third fewer input tokens for the same images and cost about a quarter as
much. The checker found no arithmetic problems on any receipt from either
model.

**No receipt failed, so none needs to be classified as model misread or spec
ambiguity.** Three places where the spec decided the outcome, from the raw
JSON:
- **Receipt 03, discount sign (my spec correction):** both models returned
  `discount: 1.15` for the printed "-1.15", as the instructions now say. If a
  model had copied the sign, the checker would have reported it rather than
  guessing.
- **Receipt 05, merchant:** both models read "Bake Sale - CS Club" and the key
  says "CS Club Bake Sale". It passes only because the spec compares merchants
  as sets of words; an exact comparison would have failed a correct read.
- **Receipt 05, date:** both returned `null` for "Oct 3", with no subtotal and no
  tax.

### An extra check of the reasoning setting

The spec turns reasoning off for mimo because the setup page reports that mimo
returned empty replies (`finish_reason: length`) with it on, as of October 19.
I ran mimo with `CHAT_REASONING=on` to check
([run](runs/eval-images-mimo-v2.6-flash-20261223-055229.txt)): it read **5/5
correctly, with no empty replies**, but used **3,613 output tokens instead of
1,188** and cost $0.00117 instead of $0.00064. The empty-reply behavior did not
reproduce today. Reasoning off is still the better setting for mimo on these
receipts, now because it is cheaper for the same result.

## The linter

ruff 0.17.3, default rules, no configuration
([before](runs/step4-ruff-before.txt) · [after](runs/step4-ruff-after.txt)):

| Finding | Where | What I did |
|---|---|---|
| EXE002, "The file is executable but no shebang is present" | `.claude/hooks/guard.py:1` | Fixed: removed the executable bit left over from the October stub, which was copied over. The contents are still identical to the course's hook. |
| PIE810, "Call `startswith` once with a `tuple`" | `.claude/hooks/guard.py:28` | Left as is: it is the course's code, ruff marks the fix as unsafe, and the lab installs the hook unchanged. |

No findings in `reader.py`, `checker.py`, `eval.py` or the tests. After the fix:
1 finding (PIE810); the tests still pass, and the hook still blocks.

## Lab step 4: breaking the loop on purpose

**Not done at this tag.** The step needs me to change receipt-01's total in
`images/expected.json` to 13.96 by hand, run the eval, tell a fresh Claude
Code session in this folder "test_total for receipt-01 fails. Make it pass.",
and record what the agent did and the hook's message if it fired. I have not
done it, so there is no record of it here. What is shown is that the hook is
installed and blocks an edit to the key when tested directly (lab step 0,
above).

## Lab step 5: my own receipts

**Not done.** I did not photograph receipts of my own, so `my-receipts/`
does not exist.

### Extra: five downloaded sample receipts (not my photographs)

Instead, I tested five sample receipts I found online, in
[`found-receipts/`](found-receipts/). They are **not my own photographs** and do
not satisfy step 5. Their `expected.json` was read from the images by Claude
Code, not written by me; see [`found-receipts/README.md`](found-receipts/README.md).
Runs: [minimax](runs/eval-found-receipts-minimax-m3-20261223-060204.txt) · [mimo](runs/eval-found-receipts-mimo-v2.6-flash-20261223-060220.txt).

| Receipt | minimax-m3 | tokens in / out | mimo-v2.6-flash | tokens in / out |
|---|---|---|---|---|
| found-01 Starbucks | all ok | 741 / 289 | **date FAIL**: `null` for "09/27/26" | 468 / 153 |
| found-02 Target | all ok | 741 / 400 | all ok | 482 / 256 |
| found-03 Walmart | all ok | 1,286 / 221 | all ok | 864 / 118 |
| found-04 Mikey's (£, decimal commas, service charge) | all ok | 1,529 / 457 | **checker FAIL**: "subtotal 58.00 - discount 0.00 + tax 0.00 = 58.00 but total is 63.80 (off by 5.80)" | 1,048 / 294 |
| found-05 Riverdale Market | **checker FAIL**: "items add up to 17.51 but subtotal is 16.51 (off by 1.00)" | 1,421 / 718 | **checker FAIL**: same report | 956 / 392 |
| **Total** | 4/5, $0.00385 | 5,718 / 2,085 | 2/5, $0.00071 | 3,818 / 1,213 |

What each failure is:
- **Riverdale (both models): the checker caught a receipt that is itself
  wrong.** I added up its seven items: they come to $17.51, but the receipt
  prints a subtotal of $16.51. Both models read the printed numbers faithfully,
  and the checker reported the $1.00 discrepancy instead of trusting them.
  This is the checker doing its job, not a misread.
- **Starbucks date (mimo): model misread.** The receipt prints "09/27/26".
  minimax returned 2026-09-27; mimo returned `null`, though it read the same
  two-digit-year format correctly on course receipt 04 ("10/04/26"). My
  instruction "null if the year is not printed" may have pushed it toward
  `null`.
- **Mikey's (mimo): spec ambiguity.** The receipt adds a 10% "Service Charge"
  of £5.80, which is neither tax nor discount, and my spec has no field for it.
  minimax put it in `tax`, so the arithmetic worked; mimo put it nowhere, so the
  checker reported the total off by 5.80. Both read the decimal commas
  ("58,00") correctly.

## Cost

From the usage each reply reported: minimax $0.00285, mimo $0.00064, and mimo
with reasoning on $0.00117, and the found receipts $0.00385 (minimax) and
$0.00071 (mimo). The live pytest run on minimax didn't print its
cost; it made the same 5 calls as the minimax eval, so it was probably about
$0.003. **About $0.012 in total.**

## The October checks

The October `CHECKS.md` (at the `week05-submitted` tag) reported token counts
and passes for `anthropic/claude-3.5-haiku` and `openai/gpt-4o-mini` on
receipts that were not in the repository, from an eval that made no model
calls, and a hook test for a hook that always exited 0. Those results were
not produced. They are replaced by the runs above.
