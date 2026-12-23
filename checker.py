"""Check a receipt's arithmetic in plain code. Reports problems; never fixes them."""

TOLERANCE = 0.01  # dollars; allows for rounding to the cent


def money(x):
    return f"{x:.2f}"


def off(a, b):
    """True when two amounts differ by more than the rounding tolerance."""
    return abs(a - b) > TOLERANCE + 1e-9


def check(receipt):
    """Return a list of problems, each with the amount it is off by. Empty means it adds up."""
    problems = []
    items = receipt.get("items") or []

    # Rule 1: each item's quantity × unit price is its line total.
    for it in items:
        q, price, line = it.get("quantity"), it.get("unit_price"), it.get("line_total")
        if q is not None and price is not None and line is not None and off(q * price, line):
            problems.append(f"item '{it.get('name')}': {q} × {money(price)} = {money(q * price)} "
                            f"but line total is {money(line)} (off by {money(abs(q * price - line))})")

    # Rule 2: the line totals add up to the subtotal (or stand in for a missing one).
    item_sum = sum(it.get("line_total") or 0 for it in items)
    subtotal = receipt.get("subtotal")
    if subtotal is None:
        subtotal = item_sum
    elif off(item_sum, subtotal):
        problems.append(f"items add up to {money(item_sum)} but subtotal is {money(subtotal)} "
                        f"(off by {money(abs(item_sum - subtotal))})")

    # Rule 4 (my spec correction): a discount is a positive amount taken off.
    discount = receipt.get("discount") or 0
    if discount < 0:
        problems.append(f"discount is {money(discount)}; it should be a positive amount taken off")

    # Rule 3: subtotal − discount + tax = total.
    tax = receipt.get("tax") or 0
    expected_total = subtotal - discount + tax
    total = receipt.get("total")
    if total is None:
        problems.append("no total")
    elif off(expected_total, total):
        problems.append(f"subtotal {money(subtotal)} - discount {money(discount)} + tax {money(tax)} "
                        f"= {money(expected_total)} but total is {money(total)} "
                        f"(off by {money(abs(expected_total - total))})")
    return problems
