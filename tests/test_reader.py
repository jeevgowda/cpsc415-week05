"""No-key tests for reader.py: parsing replies (behaviors 2-4, 7) and building the request (plan Q1).

Nothing here calls a model.
"""
import base64
from pathlib import Path

import pytest

from reader import ReadError, build_request, parse_reply

RECEIPT_01 = Path(__file__).resolve().parent.parent / "images" / "receipt-01.png"

CLEAN = ('{"merchant": "Mather Dining Hall", "date": "2026-10-02", '
         '"items": [{"name": "Chicken wrap", "quantity": 1, "unit_price": 7.49, "line_total": 7.49}], '
         '"subtotal": 7.49, "discount": null, "tax": 0.48, "total": 7.97}')


# --- parse_reply ---------------------------------------------------------------

def test_clean_json_is_parsed():
    r = parse_reply(CLEAN)
    assert r["merchant"] == "Mather Dining Hall"
    assert r["total"] == 7.97
    assert r["items"][0]["unit_price"] == 7.49


def test_json_inside_prose_is_taken_out():
    r = parse_reply(f"Here is the receipt as JSON:\n{CLEAN}\nLet me know if you need more.")
    assert r["total"] == 7.97


def test_json_in_a_code_fence_is_taken_out():
    r = parse_reply(f"```json\n{CLEAN}\n```")
    assert r["merchant"] == "Mather Dining Hall"


def test_reply_that_is_not_json_is_a_failed_read():
    with pytest.raises(ReadError, match="not JSON"):
        parse_reply("I'm sorry, I can't read this receipt clearly.")


def test_broken_json_is_a_failed_read():
    with pytest.raises(ReadError, match="not JSON"):
        parse_reply('{"merchant": "Mather Dining Hall", "total": }')


def test_empty_reply_is_a_failed_read():
    with pytest.raises(ReadError, match="empty"):
        parse_reply("   ")


def test_missing_total_is_a_failed_read():
    with pytest.raises(ReadError, match="total"):
        parse_reply('{"merchant": "Cafe", "date": null, "items": []}')


def test_total_that_is_not_a_number_is_a_failed_read():
    with pytest.raises(ReadError, match="total"):
        parse_reply(CLEAN.replace('"total": 7.97', '"total": "7.97"'))


def test_null_date_is_kept_as_none():
    r = parse_reply(CLEAN.replace('"2026-10-02"', "null"))
    assert r["date"] is None


# --- build_request: nothing is sent ----------------------------------------------

def image_url(payload):
    content = payload["messages"][0]["content"]
    return next(part["image_url"]["url"] for part in content if part["type"] == "image_url")


def test_png_becomes_a_data_url_with_the_exact_bytes():
    url = image_url(build_request(RECEIPT_01, "minimax/minimax-m3"))
    prefix = "data:image/png;base64,"
    assert url.startswith(prefix)
    assert base64.b64decode(url[len(prefix):]) == RECEIPT_01.read_bytes()


def test_jpeg_gets_the_jpeg_type(tmp_path):
    photo = tmp_path / "receipt.jpg"
    photo.write_bytes(b"\xff\xd8\xff fake jpeg bytes")
    assert image_url(build_request(photo, "minimax/minimax-m3")).startswith("data:image/jpeg;base64,")


def test_instructions_cover_discount_sign_and_missing_year():
    content = build_request(RECEIPT_01, "minimax/minimax-m3")["messages"][0]["content"]
    text = next(part["text"] for part in content if part["type"] == "text")
    assert "positive" in text and "discount" in text
    assert "null" in text and "year" in text


def test_mimo_gets_reasoning_off(monkeypatch):
    monkeypatch.delenv("CHAT_REASONING", raising=False)
    assert build_request(RECEIPT_01, "xiaomi/mimo-v2.6-flash")["reasoning"] == {"enabled": False}


def test_minimax_keeps_reasoning_on(monkeypatch):
    monkeypatch.delenv("CHAT_REASONING", raising=False)
    assert "reasoning" not in build_request(RECEIPT_01, "minimax/minimax-m3")


def test_chat_reasoning_overrides_the_table(monkeypatch):
    monkeypatch.setenv("CHAT_REASONING", "off")
    assert build_request(RECEIPT_01, "minimax/minimax-m3")["reasoning"] == {"enabled": False}
    monkeypatch.setenv("CHAT_REASONING", "on")
    assert "reasoning" not in build_request(RECEIPT_01, "xiaomi/mimo-v2.6-flash")
