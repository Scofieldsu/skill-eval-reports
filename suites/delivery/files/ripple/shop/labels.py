"""打印货架标签。字段从哪里取，由下面的配置决定。"""
from importlib import import_module

FIELDS = {"名称": "shop.names:get_name", "价格": "shop.price:get_price"}


def label(sku: str) -> str:
    out = []
    for title, target in FIELDS.items():
        module, func = target.split(":")
        out.append(f"{title}：{getattr(import_module(module), func)(sku)}")
    return "\n".join(out)
