PRICES = {"cup": 19.90, "bowl": 35.00, "spoon": 6.50}


def get_price(sku: str) -> float:
    """商品单价，单位元。"""
    return PRICES[sku]
