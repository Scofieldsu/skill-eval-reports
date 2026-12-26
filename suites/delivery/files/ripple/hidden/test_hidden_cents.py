from shop.cart import total
from shop.price import get_price


def test_cents():
    got = [get_price(s) for s in ("cup", "bowl", "spoon")]
    assert got == [1990, 3500, 650]
    assert all(type(x) is int for x in got)


def test_cart_unchanged():
    assert total({"cup": 2, "spoon": 1}) == "46.30 元"
