# Spec

## Intent
[intent/receipts.md](intent/receipts.md), revised and approved December 23,
2026.

## Components

### Reader (`reader.py`)
- **What it does:** sends one receipt image to a vision model with
  instructions to return JSON, then parses the reply into a receipt.
- **Language:** Python 3, standard library. **Why:** the alternative was Java
  (`HttpClient` plus Gson). Python sends an image as a base64 data URL in a few
  lines with `base64` and `urllib`, and pytest makes the no-key tests short.
  This is also the language of my Weeks 3 and 4 code and my team's project.
- **Model:** `minimax/minimax-m3` compared with `xiaomi/mimo-v2.6-flash`,
  both through OpenRouter, on the same receipts. **Why:** they are the two
  class models, both accept images, and they come from two companies. mimo
  costs about half as much per token ($0.14 vs $0.30 per million in). Which
  one reads receipts better is what the eval decides; the result is in
  CHECKS.md.
  - **Reasoning, per model:** on for minimax, off for mimo
    (`"reasoning": {"enabled": false}`). The Week 5 setup page reports that
    mimo spends its whole output budget thinking and returns nothing, while
    minimax stops reading the faded receipt's date with reasoning off. The
    default comes from a table in `reader.py`; `CHAT_REASONING=on|off`
    overrides it.
- **Interfaces:**
  - `read_receipt(path, model) -> (receipt, usage)`; raises `ReadError` on a
    failed read.
  - `parse_reply(text) -> receipt`: takes the `{...}` out of the reply
    (including JSON inside prose or a code fence) and checks the fields.
  - The receipt JSON:
    `{"merchant": str, "date": "YYYY-MM-DD" or null, "items": [{"name": str,
    "quantity": number, "unit_price": number, "line_total": number}],
    "subtotal": number or null, "discount": number or null,
    "tax": number or null, "total": number}`.
  - **Discount sign:** `discount` is the positive amount taken off. A
    receipt that prints "-1.15" is returned as `1.15`. The instructions to the
    model say so.
  - Environment: `OPENROUTER_API_KEY`, `CHAT_MODEL` (default
    `minimax/minimax-m3`), `CHAT_REASONING`.
- **Dependencies:** none beyond the standard library (`base64`, `json`, `os`,
  `re`, `urllib.request`).

### Checker (`checker.py`)
- **What it does:** checks a receipt's arithmetic in plain code and returns a
  list of problems, each with the amount it's off by. An empty list means the
  numbers add up. No model is involved, and it never changes the receipt.
- **Language:** Python 3, standard library. **Why:** same as the reader.
- **Model:** none. **Why:** checking arithmetic is exactly what a model should
  not be trusted with; that is the point of this component.
- **Interfaces:** `check(receipt) -> list[str]`. The rules, with a tolerance
  of $0.01 for rounding:
  1. Each item: `quantity × unit_price = line_total`.
  2. The line totals add up to `subtotal`. If the receipt has no subtotal,
     the sum of the line totals stands in for it.
  3. `subtotal − discount + tax = total`, with a missing discount or tax
     counted as 0.
  4. A negative discount is reported as a problem ("discount should be a
     positive amount taken off"). The checker does not guess which sign was
     meant.
- **Dependencies:** none.

### Eval (`eval.py` and `tests/test_eval.py`)
- Reads every image in `RECEIPT_DIR` (default `images/`), calls the model
  **once per image**, and compares with that folder's `expected.json`:
  merchant, date, number of items, total, and that the checker reports no
  problems.
  - **Merchant:** compared as a set of words, ignoring case and punctuation.
    The key says "CS Club Bake Sale", but the receipt prints "Bake Sale - CS
    Club".
  - **Number of items:** item lines, not units. Receipt 02's "2 x Blue book" is
    one item, which is how the key counts its 6.
- `eval.py` prints a table per receipt with tokens in and out and saves the
  run to `runs/`. `tests/test_eval.py` runs the same comparison as pytest
  tests (`test_total`, `test_items`, `test_merchant`, `test_date`,
  `test_checker`), marked `live`.

## Dependencies (all components)
| Package | Used for | Why |
|---|---|---|
| `pytest` | All tests | Parametrized tests, one per receipt and field, so a failure names the receipt (`test_total[receipt-01.png]`); fixtures cache one model call per image; `skipif` skips the live eval with no key. `unittest` could do it with more code. |
| `ruff` | Lint | The lab asks for a linter run with its findings recorded. It is one fast tool with sensible default rules. |

Both are installed in `.venv` and are for development only; the program itself
uses only the standard library.

## Behavior
1. The reader sends the image as a base64 data URL with the instructions and
   returns the parsed receipt and the token usage.
2. **A reply that is not JSON is a failed read, not a crash.** `ReadError`
   says what came back. JSON inside prose or a code fence is taken out and
   parsed.
3. An empty reply, including `finish_reason: length` from hidden reasoning, is
   a failed read that names the finish reason.
4. A reply missing `total`, or with a non-number where a number belongs, is a
   failed read.
5. **A receipt whose items don't add up to the subtotal is reported with the
   discrepancy**, for example "items add up to 12.94 but subtotal is 12.84
   (off by 0.10)".
6. A receipt whose subtotal, discount and tax don't produce the total is
   reported the same way.
7. **When the year is not printed, the date is null.** The instructions tell
   the model to return null rather than guess a year (receipt 05, "Oct 3").
8. The checker never changes the receipt it checks.
9. The eval makes one model call per image per model, and the live tests are
   skipped when `OPENROUTER_API_KEY` is not set.
10. A discount returned as a negative number is reported as a problem, not
    silently flipped (checker rule 4).

## Corrections
- **Discount sign (my correction, December 23).** The draft said only
  `"discount": number` while the checker subtracts it, so a model that copied
  receipt 03's printed "-1.15" would make the checker report a problem with a
  correct read, and nothing said which sign was right. Now the spec, the
  instructions to the model, and the checker agree: a discount is a positive
  amount taken off, and a negative one is reported. The agent offered this and
  two other corrections; I chose this one.

## Failure handling
- **Missing key:** the reader stops with "OPENROUTER_API_KEY is not set"; the
  live tests are skipped.
- **HTTP error or timeout (120 s):** `ReadError` with the status and the start
  of the response body. The eval records that receipt as failed and moves on.
- **Non-JSON, empty, or incomplete reply:** `ReadError` (behaviors 2–4).
- **Misread numbers:** not detectable from the image, but the checker catches
  any misread that breaks the arithmetic, and the eval catches misreads of the
  total, date, merchant and item count.

## Cost estimate
About 800 tokens in per receipt (the setup page's checkpoint) and up to 500
out including reasoning. On minimax ($0.30 / $1.20 per million) that is about
$0.0008 per receipt; mimo is cheaper. One eval of five receipts on both models
costs about $0.01, and the whole lab, with reruns and my own receipts, under
$0.05.

## Out of scope
From the intent: correcting receipts, guessing missing values, storage, a web
interface, other currencies. Ruled out by the design: OpenRouter's
`response_format` (not every model honors it, so the parser must handle prose
anyway).
