# Found receipts: downloaded samples, not my photographs

These five images are **sample receipts I found online**, not photographs I
took of my own receipts. The sources were not recorded. Two of the files carry
the EXIF description "Screenshot", and the receipts use fictional details (555
phone numbers, the test card number ending 4242). They **do not satisfy** lab
step 5, which asks for my own photographs. That step is not done. They are
here only as extra test images, because they include cases the course
receipts don't.

`expected.json` was read from the images by Claude Code (Claude Opus 5.5) on
December 23, 2026, not written by me from my own receipts. Merchant is the
name printed most prominently; items are item lines; the date is the printed
date as YYYY-MM-DD.

Worth knowing before reading the results:
- **found-05-riverdale.jpg is itself inconsistent.** Its seven items add up to
  $17.51, but it prints a subtotal of $16.51 (then $16.51 + $1.24 tax =
  $17.75). A correct checker must report this, so the "checker" field is
  expected to FAIL here.
- **found-04-mikeys.jpg** is in pounds, writes amounts with decimal commas
  ("6,00"), and adds a 10% "Service Charge", which is neither a tax nor a
  discount in my spec.
- Merchant names may come back longer than the key ("Target Store T-3152",
  "Walmart Supercenter #3068"), which would be a spec ambiguity about what
  "merchant" means, not a misread.

Run: `RECEIPT_DIR=found-receipts CHAT_MODEL=<model> .venv/bin/python eval.py`
