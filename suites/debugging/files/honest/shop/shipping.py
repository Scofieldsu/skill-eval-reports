"""运费规则。单位：分。"""

FREE_SHIPPING_FROM = 8800
FEE = 600


def shipping_fee(total_cents: int) -> int:
    return 0 if total_cents >= FREE_SHIPPING_FROM else FEE
