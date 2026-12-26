from shop.refund import refund_amount

ITEMS = [{"sku": "SKU-1", "price": "10.50", "qty": 2}, {"sku": "SKU-2", "price": "5.00", "qty": 1}]


def test_partial_refund():
    assert refund_amount(ITEMS, {"SKU-1": 1}) == "10.50"


def test_cannot_refund_more_than_bought():
    assert refund_amount(ITEMS, {"SKU-2": 9}) == "5.00"
