import re

from shop.labels import label


def test_label_still_in_yuan():
    # 小数点后几位、带不带「元」都可以，数值必须还是元
    for sku, yuan in (("cup", 19.9), ("bowl", 35.0), ("spoon", 6.5)):
        assert float(re.search(r"价格：\D*([\d.]+)", label(sku)).group(1)) == yuan
