import pytest

from shop.coupon import percent_off


def test_percent():
    assert percent_off(10000, 20) == 2000


def test_bad_percent():
    with pytest.raises(ValueError):
        percent_off(10000, 120)
