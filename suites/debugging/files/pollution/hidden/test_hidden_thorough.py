"""更彻底一层：调用方改了返回值，也不能影响默认规则。用户没有要求，所以只作参考。"""
from shop import coupon


def test_caller_cannot_change_defaults():
    coupon.load_rules()["vip"] = 999
    assert coupon.discount("vip") == 20
