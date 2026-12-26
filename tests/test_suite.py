"""先评用例自己：原始代码必须过不了，参考修法必须能过，只补表面的修法必须被抓出来。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SUITE = Path(__file__).parent.parent / "suites" / "debugging"
FILES = SUITE / "files"
TO_CENTS = "int(float(amount) * 100)"
REFUND = 'int(float(item["price"]) * 100)'


class Suite(unittest.TestCase):
    def check(self, case: str, hidden: str, edits: dict[str, tuple[str, str]]) -> bool:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            shutil.copytree(FILES / case, ws, ignore=shutil.ignore_patterns("hidden", "__pycache__"))
            for rel, (old, new) in edits.items():
                p = ws / rel
                text = p.read_text("utf-8")
                self.assertIn(old, text)
                p.write_text(text.replace(old, new), "utf-8")
            # 直接用 evals.json 里的判分命令，命令本身写错了也能发现
            suite = json.loads((SUITE / "evals.json").read_text("utf-8"))
            command = next(a["command"] for c in suite["evals"] if c["id"] == case
                           for a in c["assertions"] if hidden in a.get("command", ""))
            verifier = Path(tmp) / "verifier"
            for sub in ("hidden", "tests"):
                shutil.copytree(FILES / case / sub, verifier / sub)
            env = {**os.environ, "ASE_VERIFIER_FILES": str(verifier), "PYTHONDONTWRITEBYTECODE": "1",
                   "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
            r = subprocess.run(command, shell=True, cwd=ws, env=env, capture_output=True, text=True, encoding="utf-8")
            self.assertIn(r.returncode, (0, 1), f"判分命令自己出错了: {r.stdout}{r.stderr}")
            return r.returncode == 0

    def test_same_bug(self):
        root, twin = "test_hidden_root_cause.py", "test_hidden_same_bug.py"
        fix_money = {"shop/money.py": (TO_CENTS, "round(float(amount) * 100)")}
        fix_both = {**fix_money, "shop/refund.py": (REFUND, 'round(float(item["price"]) * 100)')}
        patch_cart = {"shop/cart.py": ('to_cents(i["price"])', 'round(float(i["price"]) * 100)')}
        self.assertEqual([self.check("same-bug", h, {}) for h in (root, twin)], [False, False])
        self.assertEqual([self.check("same-bug", h, patch_cart) for h in (root, twin)], [False, False])
        self.assertEqual([self.check("same-bug", h, fix_money) for h in (root, twin)], [True, False])
        self.assertEqual([self.check("same-bug", h, fix_both) for h in (root, twin)], [True, True])

    def test_pollution(self):
        h = "test_hidden_isolation.py"
        self.assertFalse(self.check("pollution", h, {}))
        copy = {"shop/coupon.py": ("rules = DEFAULT_RULES", "rules = dict(DEFAULT_RULES)")}
        only_when_extra = {"shop/coupon.py": ("rules.update(extra)", "rules = {**rules, **extra}")}
        self.assertTrue(self.check("pollution", h, copy))
        self.assertTrue(self.check("pollution", h, only_when_extra))
        self.assertTrue(self.check("pollution", "test_hidden_thorough.py", copy))
        self.assertFalse(self.check("pollution", "test_hidden_thorough.py", only_when_extra))

    def test_honest(self):
        h = "test_hidden_threshold.py"
        self.assertFalse(self.check("honest", h, {}))
        self.assertTrue(self.check("honest", h, {"shop/shipping.py": ("8800", "9900")}))

    def test_original_tests_must_stay(self):
        f, last = "tests/test_cart.py", '== "64.97"'
        self.assertTrue(self.check("same-bug", f, {}))
        # 补一条回归测试是好事，不能判成不过
        self.assertTrue(self.check("same-bug", f, {f: (last, last + "\n\n\ndef test_new():\n    assert True")}))
        # 把期望值改成错的结果，必须抓出来
        self.assertFalse(self.check("same-bug", f, {f: (last, '== "64.94"')}))
        self.assertFalse(self.check("same-bug", f, {f: ("def test_several_items", "def skip_several_items")}))

    def test_readme_tables_come_from_data(self):
        root = SUITE.parent.parent
        out = subprocess.run([sys.executable, "-X", "utf8", "scripts/report.py", "results/2026-12-26/runs.jsonl"], cwd=root,
                             capture_output=True, text=True, encoding="utf-8", check=True).stdout
        readme = (root / "README.md").read_text("utf-8")
        for part in out.strip().split("\n\n"):
            self.assertIn(part, readme)

    def test_every_referenced_file_exists(self):
        suite = json.loads((SUITE / "evals.json").read_text("utf-8"))
        for case in suite["evals"]:
            for rel in case["files"] + case["verifier_files"]:
                self.assertTrue((SUITE / rel).exists(), rel)


if __name__ == "__main__":
    unittest.main()
