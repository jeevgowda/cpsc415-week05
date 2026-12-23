"""Read every receipt in a folder with one model and compare with the folder's expected.json.

Usage: CHAT_MODEL=minimax/minimax-m3 python3 eval.py
Environment: OPENROUTER_API_KEY, CHAT_MODEL, CHAT_REASONING, RECEIPT_DIR (default images)
Prints a table per receipt with tokens and finish_reason, and saves the run to runs/.
"""
import json
import os
import re
from datetime import datetime
from pathlib import Path

from checker import check
from reader import DEFAULT_MODEL, ReadError, read_receipt, reasoning_on

IMAGE_TYPES = (".png", ".jpg", ".jpeg")
TOLERANCE = 0.01


def check_folder(folder):
    """The images and expected.json must name the same receipts (plan Q2). Returns both."""
    folder = Path(folder)
    expected = json.loads((folder / "expected.json").read_text(encoding="utf-8"))
    images = sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_TYPES)
    names = {p.name for p in images}
    missing_key = sorted(names - set(expected))
    missing_image = sorted(set(expected) - names)
    if missing_key or missing_image:
        raise ValueError(f"{folder}: images without an expected entry {missing_key}, "
                         f"expected entries without an image {missing_image}")
    return images, expected


def words(name):
    return set(re.findall(r"[a-z0-9]+", (name or "").lower()))


def same_merchant(got, want):
    """Same words, ignoring case, punctuation and order ("Bake Sale - CS Club" = "CS Club Bake Sale")."""
    return words(got) == words(want)


def compare(receipt, want):
    """Each field -> (ok, got, expected). Items are counted as lines, as the key counts them."""
    problems = check(receipt)
    total = receipt.get("total")
    return {
        "merchant": (same_merchant(receipt.get("merchant"), want["merchant"]), receipt.get("merchant"), want["merchant"]),
        "date": (receipt.get("date") == want["date"], receipt.get("date"), want["date"]),
        "items": (len(receipt.get("items") or []) == want["items"], len(receipt.get("items") or []), want["items"]),
        "total": (total is not None and abs(total - want["total"]) <= TOLERANCE, total, want["total"]),
        "checker": (problems == [], problems, []),
    }


def read_all(folder, model=None):
    """One model call per image. Returns one result per receipt."""
    model = model or os.environ.get("CHAT_MODEL", DEFAULT_MODEL)
    images, expected = check_folder(folder)
    results = []
    for path in images:
        result = {"image": path.name, "model": model, "receipt": None, "fields": None, "error": None}
        try:
            receipt, usage, finish = read_receipt(path, model)
            result.update(receipt=receipt, fields=compare(receipt, expected[path.name]))
        except ReadError as err:
            usage, finish = err.usage, err.finish_reason
            result["error"] = str(err)
        result.update(usage=usage, finish_reason=finish)
        results.append(result)
    return results


def main():
    model = os.environ.get("CHAT_MODEL", DEFAULT_MODEL)
    folder = Path(os.environ.get("RECEIPT_DIR", "images"))
    results = read_all(folder, model)

    lines = [f"Model: {model} (reasoning {'on' if reasoning_on(model) else 'off'}), folder: {folder}",
             f"{len(results)} model calls", ""]
    head = f"{'receipt':16} {'merchant':8} {'date':6} {'items':6} {'total':6} {'checker':8} {'in':>5} {'out':>5}  finish"
    lines += [head, "-" * len(head)]
    passed = 0
    for r in results:
        u = r["usage"] or {}
        tokens = f"{u.get('prompt_tokens', '?'):>5} {u.get('completion_tokens', '?'):>5}"
        if r["error"]:
            lines.append(f"{r['image']:16} READ FAILED: {r['error'][:60]:44} {tokens}  {r['finish_reason']}")
            continue
        marks = {k: ("ok" if ok else "FAIL") for k, (ok, _, _) in r["fields"].items()}
        passed += all(ok for ok, _, _ in r["fields"].values())
        lines.append(f"{r['image']:16} {marks['merchant']:8} {marks['date']:6} {marks['items']:6} "
                     f"{marks['total']:6} {marks['checker']:8} {tokens}  {r['finish_reason']}")
    lines.append("")
    for r in results:
        if r["error"]:
            continue
        for name, (ok, got, want) in r["fields"].items():
            if not ok:
                lines.append(f"{r['image']} {name}: got {got!r}, expected {want!r}")
    tin = sum((r["usage"] or {}).get("prompt_tokens", 0) for r in results)
    tout = sum((r["usage"] or {}).get("completion_tokens", 0) for r in results)
    cost = sum((r["usage"] or {}).get("cost", 0) or 0 for r in results)
    lines.append(f"Summary: {passed}/{len(results)} receipts fully correct; "
                 f"{tin} tokens in, {tout} out, ${cost:.5f}")

    print("\n".join(lines))
    Path("runs").mkdir(exist_ok=True)
    stem = f"runs/eval-{folder.name}-{model.split('/')[-1]}-{datetime.now():%Y%m%d-%H%M%S}"
    Path(stem + ".txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    Path(stem + ".json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {stem}.txt and {stem}.json")


if __name__ == "__main__":
    main()
