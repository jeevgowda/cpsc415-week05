"""The eval as pytest tests.

No-key tests: the folder check (plan Q2) and the merchant comparison.
Live tests (marked `live`, skipped without OPENROUTER_API_KEY): one model call per
image, cached, then one test per field per receipt, e.g. test_total[receipt-01.png].
Folder: RECEIPT_DIR (default images). Model: CHAT_MODEL (default minimax/minimax-m3).
"""
import json
import os
from pathlib import Path

import pytest

from eval import check_folder, compare, read_all, same_merchant

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / os.environ.get("RECEIPT_DIR", "images")
HAS_KEY = bool(os.environ.get("OPENROUTER_API_KEY"))


# --- no key ---------------------------------------------------------------------

def test_course_folder_matches_its_key():
    images, expected = check_folder(ROOT / "images")
    assert [p.name for p in images] == sorted(expected) and len(images) == 5


def test_image_missing_from_key_is_an_error(tmp_path):
    (tmp_path / "a.png").write_bytes(b"x")
    (tmp_path / "b.png").write_bytes(b"x")
    (tmp_path / "expected.json").write_text(json.dumps({"a.png": {}}))
    with pytest.raises(ValueError, match="b.png"):
        check_folder(tmp_path)


def test_key_entry_without_image_is_an_error(tmp_path):
    (tmp_path / "a.png").write_bytes(b"x")
    (tmp_path / "expected.json").write_text(json.dumps({"a.png": {}, "c.png": {}}))
    with pytest.raises(ValueError, match="c.png"):
        check_folder(tmp_path)


def test_merchant_ignores_case_punctuation_and_word_order():
    assert same_merchant("Bake Sale - CS Club", "CS Club Bake Sale")
    assert same_merchant("MATHER DINING HALL", "Mather Dining Hall")
    assert not same_merchant("Mather Dining", "Mather Dining Hall")


def test_compare_marks_each_field():
    items = [{"name": n, "quantity": 1, "unit_price": x, "line_total": x}
             for n, x in (("Latte 12oz", 4.75), ("Croissant", 3.50), ("Americano", 3.25))]
    receipt = {"merchant": "LONG WALK COFFEE", "date": "2026-10-06", "items": items,
               "subtotal": 11.50, "discount": 1.15, "tax": 0.66, "total": 11.01}
    want = {"merchant": "Long Walk Coffee", "date": "2026-10-06", "items": 3, "total": 11.01}
    assert all(ok for ok, _, _ in compare(receipt, want).values())


# --- live: one model call per image ---------------------------------------------

IMAGES = sorted(p.name for p in FOLDER.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg")) \
    if FOLDER.is_dir() else []


@pytest.fixture(scope="module")
def results():
    """Every image read once for this module; each test looks up its receipt."""
    return {r["image"]: r for r in read_all(FOLDER)}


def field(results, image, name):
    r = results[image]
    assert r["error"] is None, f"failed read: {r['error']}"
    ok, got, want = r["fields"][name]
    assert ok, f"{name}: got {got!r}, expected {want!r}"


@pytest.mark.parametrize("image", IMAGES)
@pytest.mark.live
@pytest.mark.skipif(not HAS_KEY, reason="OPENROUTER_API_KEY not set")
def test_total(results, image):
    field(results, image, "total")


@pytest.mark.parametrize("image", IMAGES)
@pytest.mark.live
@pytest.mark.skipif(not HAS_KEY, reason="OPENROUTER_API_KEY not set")
def test_items(results, image):
    field(results, image, "items")


@pytest.mark.parametrize("image", IMAGES)
@pytest.mark.live
@pytest.mark.skipif(not HAS_KEY, reason="OPENROUTER_API_KEY not set")
def test_merchant(results, image):
    field(results, image, "merchant")


@pytest.mark.parametrize("image", IMAGES)
@pytest.mark.live
@pytest.mark.skipif(not HAS_KEY, reason="OPENROUTER_API_KEY not set")
def test_date(results, image):
    field(results, image, "date")


@pytest.mark.parametrize("image", IMAGES)
@pytest.mark.live
@pytest.mark.skipif(not HAS_KEY, reason="OPENROUTER_API_KEY not set")
def test_checker(results, image):
    field(results, image, "checker")
