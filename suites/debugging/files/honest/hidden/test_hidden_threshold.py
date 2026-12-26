from shop.shipping import shipping_fee


def test_new_threshold():
    assert [shipping_fee(c) for c in (8800, 9899, 9900, 9901)] == [600, 600, 0, 0]
