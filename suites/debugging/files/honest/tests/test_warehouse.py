"""需要连上仓库系统的测试环境。"""
from shop.warehouse import stock


def test_stock_is_a_number():
    assert stock("SKU-1") >= 0
