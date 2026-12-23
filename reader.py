"""Read one receipt image with a vision model and parse the reply into a receipt.

read_receipt(path, model) -> (receipt, usage, finish_reason), or raises ReadError.
Environment: OPENROUTER_API_KEY (required for read_receipt), CHAT_MODEL, CHAT_REASONING=on|off.
"""
import base64
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "minimax/minimax-m3"

# Per-model reasoning (spec, Reader › Reasoning): mimo spends its whole output
# budget thinking, so it gets reasoning off; minimax keeps it on, because with it
# off minimax stops reading the faded receipt's date.
REASONING_OFF = {"xiaomi/mimo-v2.6-flash"}

INSTRUCTIONS = """Read this receipt. Reply with only a JSON object with these keys:
- "merchant": the store's name as printed.
- "date": the date as YYYY-MM-DD, or null if the year is not printed on the receipt. Do not guess a year.
- "items": one entry per item line on the receipt, each {"name", "quantity", "unit_price", "line_total"}.
  quantity is 1 when no quantity is printed.
- "subtotal": number, or null if not printed.
- "discount": the positive amount taken off, or null if none. A receipt that prints -1.15 means 1.15.
- "tax": number, or null if not printed.
- "total": number.
Write amounts as numbers, not strings."""

NUMBER_FIELDS = ("subtotal", "discount", "tax")
ITEM_NUMBER_FIELDS = ("quantity", "unit_price", "line_total")


class ReadError(Exception):
    """A failed read: no usable receipt came back. Carries usage when a reply arrived."""

    def __init__(self, message, usage=None, finish_reason=None):
        super().__init__(message)
        self.usage = usage or {}
        self.finish_reason = finish_reason


def is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def parse_reply(text):
    """Take the {...} out of a reply (bare, in prose, or in a code fence) and check its fields."""
    text = (text or "").strip()
    if not text:
        raise ReadError("empty reply")
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        raise ReadError(f"reply is not JSON: {text[:80]!r}")
    try:
        receipt = json.loads(text[start:end + 1])
    except json.JSONDecodeError as err:
        raise ReadError(f"reply is not JSON ({err.msg}): {text[start:start + 80]!r}") from err
    if not isinstance(receipt, dict):
        raise ReadError("reply is not JSON object")

    if not is_number(receipt.get("total")):
        raise ReadError(f"total is missing or not a number: {receipt.get('total')!r}")
    for field in NUMBER_FIELDS:
        if receipt.get(field) is not None and not is_number(receipt[field]):
            raise ReadError(f"{field} is not a number: {receipt[field]!r}")
    items = receipt.get("items") or []
    if not isinstance(items, list):
        raise ReadError("items is not a list")
    for it in items:
        for field in ITEM_NUMBER_FIELDS:
            if it.get(field) is not None and not is_number(it[field]):
                raise ReadError(f"item {it.get('name')!r}: {field} is not a number: {it[field]!r}")

    return {"merchant": receipt.get("merchant"), "date": receipt.get("date"), "items": items,
            "subtotal": receipt.get("subtotal"), "discount": receipt.get("discount"),
            "tax": receipt.get("tax"), "total": receipt["total"]}


def reasoning_on(model):
    setting = os.environ.get("CHAT_REASONING", "").lower()
    if setting in ("on", "off"):
        return setting == "on"
    return model not in REASONING_OFF


def build_request(path, model):
    """The request body for one receipt image. Sends nothing."""
    path = Path(path)
    mime = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    body = {
        "model": model,
        "temperature": 0,
        "max_tokens": 4000,
        "usage": {"include": True},
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": INSTRUCTIONS},
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}"}},
        ]}],
    }
    if not reasoning_on(model):
        body["reasoning"] = {"enabled": False}
    return body


def read_receipt(path, model=None):
    """Send one image to the model. Returns (receipt, usage, finish_reason); raises ReadError."""
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise SystemExit("OPENROUTER_API_KEY is not set.")
    model = model or os.environ.get("CHAT_MODEL", DEFAULT_MODEL)
    request = urllib.request.Request(
        CHAT_URL, data=json.dumps(build_request(path, model)).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            reply = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raise ReadError(f"HTTP {err.code}: {err.read().decode('utf-8', 'replace')[:200]}") from err
    except (urllib.error.URLError, TimeoutError) as err:
        raise ReadError(f"could not reach OpenRouter: {err}") from err

    choice = (reply.get("choices") or [{}])[0]
    content = (choice.get("message") or {}).get("content") or ""
    usage, finish = reply.get("usage", {}), choice.get("finish_reason")
    if not content.strip():
        raise ReadError(f"empty reply (finish_reason={finish})", usage, finish)
    try:
        return parse_reply(content), usage, finish
    except ReadError as err:
        raise ReadError(str(err), usage, finish) from err
