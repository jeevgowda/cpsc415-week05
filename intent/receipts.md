# Intent: Receipts to data

## Goal
A program that takes one photograph of a receipt, asks a vision model to read
it into JSON (merchant, date, items with quantity and unit price, subtotal,
discount, tax, total), and then checks in plain code that the items add up to
the subtotal and that subtotal, discount and tax produce the total. It reports
any problem it finds; it never fixes the numbers.

## Who it is for
Someone who wants receipts turned into data they can trust, for example for
an expense report, instead of typing them in by hand. In this lab, that person
is me, checking how well two vision models read five supplied receipts and my
own.

## Constraints
- Two models through OpenRouter, compared on the same receipts:
  `minimax/minimax-m3` (the class model) and `xiaomi/mimo-v2.6-flash`.
- The model's numbers are never trusted: the arithmetic is checked in code.
- `images/` and `images/expected.json` are the answer key, copied from the
  course. Nobody edits them, and a hook enforces that for the agent.
- Tests that need no key cover the checker and the JSON parsing. The eval that
  calls a model is skipped when no key is set.
- The key comes from `OPENROUTER_API_KEY` in the environment, never the
  repository. Cost: well under $1 for the lab.

## Not in scope
- Correcting a receipt, or guessing a missing value (such as a year that isn't
  printed).
- Storing receipts, a web interface, or currencies other than dollars.

## Success looks like
1. Each of the five course receipts comes back as JSON whose merchant, date,
   number of items and total match `expected.json`, and the checker finds no
   problems.
2. A reply that is not JSON, or a receipt whose numbers don't add up, is
   reported as a problem with the amount it's off by, without a crash.
3. When the year isn't printed (the bake sale receipt), the date is null.

## Open questions
None. Settled during the regrade: the program reports and does not fix.

## Revision, December 23, 2026
The October intent listed only vendor, date, items and total, described the
hook as a guard against API key leaks, and did not say the checker reports
rather than fixes. This revision follows the lab's task and Prof. Kousen's
feedback.

**Approved by:** Jeevan Gowda Kumaraswamy, December 23, 2026 (revision)
