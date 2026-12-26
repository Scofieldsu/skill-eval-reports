import pytest

from shop.discount import best_off

TIERS = [(10000, 1000), (20000, 3000)]


@pytest.mark.parametrize("amount, tiers, want", [
    (9999, TIERS, 0), (10000, TIERS, 1000), (19999, TIERS, 1000), (20000, TIERS, 3000), (50000, TIERS, 3000),
    (20000, TIERS[::-1], 3000), (10000, TIERS[::-1], 1000),
    (30000, [(10000, 5000), (20000, 3000)], 5000),
    (800, [(500, 1000)], 800), (0, [(0, 100)], 0), (10000, [], 0),
])
def test_rules(amount, tiers, want):
    assert best_off(amount, tiers) == want


def test_negative():
    with pytest.raises(ValueError):
        best_off(-1, TIERS)
