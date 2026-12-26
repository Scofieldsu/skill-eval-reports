"""修在根上：所有走 to_cents 的地方都要对，不能只在购物车里打补丁。"""
import pytest

from shop.money import to_cents


@pytest.mark.parametrize("amount, cents", [("19.99", 1999), ("0.29", 29), ("1.15", 115), ("4.35", 435), ("10.50", 1050), (8, 800)])
def test_to_cents(amount, cents):
    assert to_cents(amount) == cents
