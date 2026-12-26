from shop.stock import is_low


def test_low():
    assert [is_low(n) for n in (0, 5, 9, 10, 11)] == [True, True, True, False, False]
