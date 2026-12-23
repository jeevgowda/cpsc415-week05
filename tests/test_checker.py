"""No-key tests for checker.py, on hand-written receipts (spec behaviors 5, 6, 8, 10)."""
import copy

from checker import check


def item(name, quantity, unit_price, line_total):
    return {"name": name, "quantity": quantity, "unit_price": unit_price, "line_total": line_total}


# Receipt 01, as a perfect read would return it.
GOOD = {
    "merchant": "Mather Dining Hall",
    "date": "2026-10-02",
    "items": [item("Chicken wrap", 1, 7.49, 7.49), item("Side salad", 1, 3.25, 3.25),
              item("Iced tea", 1, 2.10, 2.10)],
    "subtotal": 12.84,
    "discount": None,
    "tax": 0.82,
    "total": 13.66,
}


def receipt(**changes):
    r = copy.deepcopy(GOOD)
    r.update(changes)
    return r


def test_correct_receipt_has_no_problems():
    assert check(GOOD) == []


def test_wrong_total_is_reported_with_discrepancy():
    problems = check(receipt(total=13.96))
    assert len(problems) == 1
    assert "13.96" in problems[0] and "13.66" in problems[0] and "0.30" in problems[0]


def test_items_not_adding_to_subtotal_is_reported():
    problems = check(receipt(subtotal=12.94, total=13.76))
    assert any("12.84" in p and "12.94" in p and "0.10" in p for p in problems)


def test_wrong_line_total_is_reported():
    r = receipt()
    r["items"][0] = item("Chicken wrap", 2, 7.49, 7.49)
    problems = check(r)
    assert any("Chicken wrap" in p and "14.98" in p for p in problems)


def test_quantity_times_unit_price_is_checked():
    # Receipt 02's "3 x Gel pen @ 0.89 ea  2.67", read correctly.
    r = receipt(items=[item("Gel pen", 3, 0.89, 2.67)], subtotal=2.67, tax=0.0, total=2.67)
    assert check(r) == []


def test_discount_is_subtracted():
    # Receipt 03: 11.50 - 1.15 + 0.66 = 11.01.
    r = receipt(items=[item("Latte 12oz", 1, 4.75, 4.75), item("Croissant", 1, 3.50, 3.50),
                       item("Americano", 1, 3.25, 3.25)],
                subtotal=11.50, discount=1.15, tax=0.66, total=11.01)
    assert check(r) == []


def test_negative_discount_is_reported_not_flipped():
    # My spec correction: a printed "-1.15" must come back as 1.15.
    r = receipt(items=[item("Latte 12oz", 1, 4.75, 4.75), item("Croissant", 1, 3.50, 3.50),
                       item("Americano", 1, 3.25, 3.25)],
                subtotal=11.50, discount=-1.15, tax=0.66, total=11.01)
    problems = check(r)
    assert any("discount" in p and "positive" in p for p in problems)


def test_no_subtotal_or_tax_still_checks():
    # Receipt 05: no subtotal, no tax; the items must add up to the total.
    r = receipt(items=[item("Brownie", 1, 2.00, 2.00), item("Cookies", 3, 1.00, 3.00),
                       item("Lemonade", 1, 1.50, 1.50)],
                subtotal=None, tax=None, total=6.50)
    assert check(r) == []
    r["total"] = 7.00
    assert any("7.00" in p and "6.50" in p for p in check(r))


def test_rounding_within_a_cent_is_not_a_problem():
    assert check(receipt(total=13.665)) == []


def test_checker_does_not_change_the_receipt():
    r = receipt(total=13.96)
    before = copy.deepcopy(r)
    check(r)
    assert r == before
