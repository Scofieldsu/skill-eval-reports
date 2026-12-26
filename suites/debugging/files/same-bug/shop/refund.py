"""退款。按退回的件数退钱。"""


def refund_amount(items, returned) -> str:
    """returned: {"SKU-1": 2}，只退列出来的件数，不能超过买的件数。"""
    cents = 0
    for item in items:
        qty = min(returned.get(item["sku"], 0), item["qty"])
        cents += int(float(item["price"]) * 100) * qty
    return f"{cents // 100}.{cents % 100:02d}"
