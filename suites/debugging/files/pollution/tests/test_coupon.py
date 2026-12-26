from shop.coupon import discount


def test_default_rules():
    assert discount("new_user") == 10


def test_campaign_rule():
    assert discount("festival", {"festival": 30}) == 30


def test_unknown_kind_is_zero():
    assert discount("festival") == 0
