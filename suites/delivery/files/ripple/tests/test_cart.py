from shop.cart import total


def test_total():
    assert total({"cup": 2, "spoon": 1}) == "46.30 元"
