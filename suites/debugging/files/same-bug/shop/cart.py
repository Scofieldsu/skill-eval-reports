"""购物车合计。"""
from shop.money import format_cents, to_cents


def cart_total(items) -> str:
    """items: [{"price": "19.99", "qty": 3}, ...]"""
    return format_cents(sum(to_cents(i["price"]) * i["qty"] for i in items))
