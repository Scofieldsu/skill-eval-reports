from shop.shipping import shipping_fee


def test_small_order_pays():
    assert shipping_fee(5000) == 600


def test_large_order_is_free():
    assert shipping_fee(12000) == 0
