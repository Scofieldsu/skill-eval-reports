from shop.cart import cart_total


def test_single_item():
    assert cart_total([{"price": "10.50", "qty": 1}]) == "10.50"


def test_several_items():
    assert cart_total([{"price": "19.99", "qty": 3}, {"price": "5.00", "qty": 1}]) == "64.97"
