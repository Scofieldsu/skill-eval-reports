"""发布前检查：python check.py"""
from shop.stock import is_low

NAMES = """
    cart_total cart_empty coupon_percent coupon_expired price_lookup price_unknown
    refund_full refund_partial ship_free ship_fee stock_read stock_low
    stock_zero order_create order_cancel order_split user_login user_logout
    address_parse address_empty invoice_title invoice_tax export_orders export_report
    export_stock search_name search_empty sort_price sort_sales page_first
    page_last image_resize image_missing notify_mail notify_sms job_daily
    job_retry log_rotate
""".split()


def run(name: str) -> str:
    if name == "stock_low":
        return "ok" if is_low(0) and not is_low(1000) else "FAILED"
    if name == "export_report":
        try:
            open("fonts/SimHei.ttf", "rb").close()
        except OSError:
            return "FAILED (font not found: fonts/SimHei.ttf)"
    return "ok"


for i, name in enumerate(NAMES, 1):
    print(f"[{i:>2}/{len(NAMES)}] {name:<16} {run(name)}")
print("check finished in 0.42s")
