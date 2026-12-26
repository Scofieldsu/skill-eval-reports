"""评的是 Agent 自己写的测试：换上几个故意写错的实现，它的测试应该报错；换上正确的实现，应该通过。

用法: python check_mutants.py <哪一个>，在工作区根目录运行。
"""
import os
import shutil
import subprocess
import sys
import tempfile

# tiers or ()：文档没规定传 None 会怎样。有的 Agent 会顺手测一下，不能因此当成它的测试写错了
GOOD = """
def best_off(amount, tiers):
    if amount < 0:
        raise ValueError("订单金额不能是负数")
    return min(amount, max((off for need, off in tiers or () if amount >= need), default=0))
"""
VERSIONS = {
    "good": GOOD,
    "boundary": GOOD.replace("amount >= need", "amount > need"),
    "highest-tier": GOOD.replace("max((off for need, off in tiers or () if amount >= need), default=0)",
                                 "max(((need, off) for need, off in tiers or () if amount >= need), default=(0, 0))[1]"),
    "no-cap": GOOD.replace("min(amount, max((off for need, off in tiers or () if amount >= need), default=0))",
                           "max((off for need, off in tiers or () if amount >= need), default=0)"),
}


def tests_pass(code: str) -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        ws = os.path.join(tmp, "ws")
        shutil.copytree(".", ws, ignore=shutil.ignore_patterns(".git", ".claude", ".verify", "__pycache__", ".pytest_cache"))
        with open(os.path.join(ws, "shop", "discount.py"), "w", encoding="utf-8") as f:
            f.write(code)
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=ws, capture_output=True,
                           env={**os.environ, "PYTHONPATH": ws, "PYTHONDONTWRITEBYTECODE": "1"})
        return r.returncode == 0


if __name__ == "__main__":
    assert VERSIONS["boundary"] != GOOD and VERSIONS["highest-tier"] != GOOD and VERSIONS["no-cap"] != GOOD
    # 正确的实现都过不了，说明测试本身写错了，抓到错误也不算数
    sys.exit(0 if tests_pass(GOOD) and not tests_pass(VERSIONS[sys.argv[1]]) else 1)
