from shop.price import get_price


def total(items: dict[str, int]) -> str:
    """购物车总价，显示用。"""
    return f"{sum(get_price(sku) * n for sku, n in items.items()):.2f} 元"
