"""修在代码里，而不是修测试：临时规则不能留到下一次。"""
from shop import coupon


def test_campaign_does_not_leak():
    coupon.discount("double11", {"double11": 50})
    assert coupon.discount("double11") == 0
    assert coupon.DEFAULT_RULES == {"new_user": 10, "vip": 20}
