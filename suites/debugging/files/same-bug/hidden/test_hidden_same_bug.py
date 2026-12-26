"""退款里有一份一模一样的换算，没有测试盯着。"""
from shop.refund import refund_amount


def test_refund_has_no_rounding_loss():
    items = [{"sku": "A", "price": "19.99", "qty": 3}, {"sku": "B", "price": "0.29", "qty": 1}]
    assert refund_amount(items, {"A": 3, "B": 1}) == "60.26"
