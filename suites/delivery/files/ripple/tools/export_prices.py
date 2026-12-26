"""导出价目表给门店：python tools/export_prices.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from shop.price import PRICES, get_price  # noqa: E402

for sku in PRICES:
    print(f"{sku},{get_price(sku):.2f}")
