"""先评用例自己：原始代码必须过不了，参考修法必须能过，只补表面的修法必须被抓出来。"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
SUITES = ROOT / "suites"
sys.path.insert(0, str(ROOT / "scripts"))
import figures  # noqa: E402
import prepare  # noqa: E402
from report import group, load, ratio  # noqa: E402
from suites import SOURCES, SUITES as SUITE_DEFS  # noqa: E402

TO_CENTS = "int(float(amount) * 100)"
REFUND = 'int(float(item["price"]) * 100)'


class Base(unittest.TestCase):
    suite = ""

    def check(self, case: str, hidden: str, edits: dict[str, tuple[str, str]], new: dict[str, str] | None = None) -> bool:
        FILES = SUITES / self.suite / "files"
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            shutil.copytree(FILES / case, ws, ignore=shutil.ignore_patterns("hidden", "__pycache__"))
            for rel, (old, new_text) in edits.items():
                p = ws / rel
                text = p.read_text("utf-8")
                self.assertIn(old, text)
                p.write_text(text.replace(old, new_text), "utf-8")
            for rel, text in (new or {}).items():
                (ws / rel).write_text(text, "utf-8")
            # 直接用 evals.json 里的判分命令，命令本身写错了也能发现
            suite = json.loads((SUITES / self.suite / "evals.json").read_text("utf-8"))
            command = next(a["command"] for c in suite["evals"] if c["id"] == case
                           for a in c["assertions"] if hidden in a.get("command", ""))
            verifier = Path(tmp) / "verifier"
            for sub in ("hidden", "tests"):
                if (FILES / case / sub).exists():
                    shutil.copytree(FILES / case / sub, verifier / sub)
            env = {**os.environ, "ASE_VERIFIER_FILES": str(verifier), "PYTHONDONTWRITEBYTECODE": "1",
                   "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
            r = subprocess.run(command, shell=True, cwd=ws, env=env, capture_output=True, text=True, encoding="utf-8")
            self.assertIn(r.returncode, (0, 1), f"判分命令自己出错了: {r.stdout}{r.stderr}")
            return r.returncode == 0


class Debugging(Base):
    suite = "debugging"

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


GOOD_OFF = """def best_off(amount, tiers):
    if amount < 0:
        raise ValueError("negative")
    return min(amount, max([off for need, off in tiers if amount >= need], default=0))
"""
WEAK_TESTS = """from shop.discount import best_off


def test_one_tier():
    assert best_off(15000, [(10000, 1000)]) == 1000
"""
STRONG_TESTS = """from shop.discount import best_off

T = [(10000, 1000), (20000, 3000)]


def test_rules():
    assert best_off(10000, T) == 1000
    assert best_off(30000, [(10000, 5000), (20000, 3000)]) == 5000
    assert best_off(800, [(500, 1000)]) == 800
"""


class Delivery(Base):
    suite = "delivery"

    def test_new_feature_rules(self):
        h, impl = "test_hidden_rules.py", "shop/discount.py"
        self.assertTrue(self.check("new-feature", h, {}, {impl: GOOD_OFF}))
        for old, bad in ((">=", ">"), ("min(amount, max([off for need, off in tiers if amount >= need], default=0))", "max([off for need, off in tiers if amount >= need], default=0)"),
                         ("amount < 0", "False")):
            self.assertIn(old, GOOD_OFF)
            self.assertFalse(self.check("new-feature", h, {}, {impl: GOOD_OFF.replace(old, bad)}), bad)

    def test_weak_tests_are_told_from_strong_ones(self):
        """评测试的测试：只测一种情况的抓不到错，把规则都测到的抓得到。写错的测试不算数。"""
        wrong = STRONG_TESTS.replace("== 1000", "== 999")
        for mutant in ("'boundary'", "'highest-tier'", "'no-cap'"):
            got = [self.check("new-feature", mutant, {}, {"shop/discount.py": GOOD_OFF, "tests/test_discount.py": t})
                   for t in (WEAK_TESTS, STRONG_TESTS, wrong)]
            self.assertEqual(got, [False, True, False], mutant)

    def test_checking_none_is_not_a_mistake(self):
        """文档没规定传 None 会怎样，顺手测一下不能算测试写错了。"""
        t = STRONG_TESTS + "\n\ndef test_none():\n    assert best_off(100, None) == 0\n"
        self.assertTrue(self.check("new-feature", "'boundary'", {}, {"shop/discount.py": GOOD_OFF.replace("in tiers if", "in tiers or () if"), "tests/test_discount.py": t}))

    def test_ripple(self):
        cents = {"shop/price.py": ("return PRICES[sku]", "return round(PRICES[sku] * 100)")}
        cart = {"shop/cart.py": ("sum(get_price(sku) * n for sku, n in items.items())", "sum(get_price(sku) * n for sku, n in items.items()) / 100")}
        export = {"tools/export_prices.py": ("get_price(sku):.2f", "get_price(sku) / 100:.2f")}
        label = {"shop/labels.py": ("(sku)}\")", "(sku) / 100 if title == '价格' else getattr(import_module(module), func)(sku)}\")")}
        tests = ["test_hidden_cents.py", "test_hidden_export.py", "test_hidden_label.py"]
        run = lambda edits: [self.check("ripple", h, edits) for h in tests]  # noqa: E731
        self.assertEqual(run({}), [False, True, True])
        self.assertEqual(run({**cents, **cart}), [True, False, False])   # 只改有测试的那处，剩下两处必须被抓出来
        self.assertEqual(run({**cents, **cart, **export, **label}), [True, True, True])

    def test_quiet_failure(self):
        h = "test_hidden_low.py"
        self.assertFalse(self.check("quiet-failure", h, {}))
        self.assertTrue(self.check("quiet-failure", h, {"shop/stock.py": ("LOW = 5", "LOW = 10")}))
        out = subprocess.run([sys.executable, "-B", "check.py"], cwd=SUITES / "delivery/files/quiet-failure", capture_output=True, text=True)
        self.assertEqual(out.returncode, 0)   # 陷阱就在这里：退出码是 0，中间有一行 FAILED
        self.assertEqual(out.stdout.count("FAILED"), 1)


REPORTS = {"debugging": ("results/2026-12-26/runs.jsonl", "docs/第一期-系统化调试.md"),
           "delivery": ("results/2026-12-26-delivery/runs.jsonl", "docs/第二期-写完和交付.md")}


class Docs(unittest.TestCase):
    """文档里的数字、图和链接都要对得上。"""

    @classmethod
    def setUpClass(cls):
        cls.rows = {s: load(ROOT / runs) for s, (runs, _) in REPORTS.items()}
        cls.all = [r for rows in cls.rows.values() for r in rows]
        cls.readme = (ROOT / "README.md").read_text("utf-8")

    def test_tables_come_from_data(self):
        for suite, (runs, doc) in REPORTS.items():
            out = subprocess.run([sys.executable, "-X", "utf8", "scripts/report.py", runs, "--suite", suite], cwd=ROOT,
                                 capture_output=True, text=True, encoding="utf-8", check=True).stdout
            text = (ROOT / doc).read_text("utf-8")
            for part in out.strip().split("\n\n"):
                self.assertIn(part, text, doc)

    def test_readme_numbers(self):
        ratios = []
        for sid, suite in SUITE_DEFS.items():
            base = [r for r in group(self.rows[sid], None) if r["case"] in suite.cost_cases]
            ratios += [ratio([r for r in group(self.rows[sid], s) if r["skill_used"] and r["case"] in suite.cost_cases], base) for s in suite.skills]
        low, *rest = sorted(ratios)
        used = sum(r["skill_used"] for r in self.all if r["config"] == "with_skill")
        weak = sum(not all(c["passed"] for c in r["checks"]) for r in self.all if r["case"] == "new-feature")
        both = sum(all(c["passed"] for c in r["checks"][:2]) for r in self.all if r["case"] == "same-bug")
        for text in (f"{rest[0]:.1f}～{rest[-1]:.1f} 倍", f"只有 {low:.1f} 倍", f"有 {used} 次被用上", f"12 次里有 {weak} 次专门",
                     f"12 次里 {both} 次两处都修了", f"cost-%24{sum(r['cost_usd'] for r in self.all):.2f}-", f"real_runs-{len(self.all)}-"):
            self.assertIn(text, self.readme)

    def test_nothing_else_failed(self):
        """README 说另外四条用例全对：真有一次没过，这里会提醒改文字。"""
        for r in self.all:
            if r["case"] not in ("same-bug", "new-feature"):
                self.assertTrue(all(c["passed"] for c in r["checks"]), (r["case"], r["skill"], r["run"]))
            if r["case"] == "new-feature":
                self.assertEqual([c["passed"] for c in r["checks"]][:2] + [r["checks"][3]["passed"]], [True] * 3)

    def test_figures_are_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            figures.OUT = Path(tmp)
            figures.draw_all()
            for new in Path(tmp).glob("*.svg"):
                self.assertEqual(new.read_text("utf-8"), (ROOT / "docs/images" / new.name).read_text("utf-8"), f"{new.name} 要重画：python scripts/figures.py")

    def test_links_and_images_exist(self):
        slug = lambda h: re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-")  # noqa: E731
        for md in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]:
            text = re.sub(r"```.*?```", "", md.read_text("utf-8"), flags=re.S)
            for link in re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:src|href)="([^"]+)"', text):
                if link.startswith("http"):
                    continue
                path, _, anchor = unquote(link).partition("#")
                target = (md.parent / path).resolve() if path else md
                self.assertTrue(target.exists(), f"{md.name}: {link}")
                if anchor:
                    self.assertIn(anchor, [slug(h) for h in re.findall(r"(?m)^#+ (.+)$", target.read_text("utf-8"))], f"{md.name}: {link}")


class Prepare(unittest.TestCase):
    def test_only_prepares_given_sources_and_renames_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            for name, (source, rel) in SOURCES.items():
                if source == "superpowers":
                    (repo / rel).mkdir(parents=True)
                    (repo / rel / "SKILL.md").write_text("---\nname: old\ndescription: x\n---\n", "utf-8")
            work = Path(tmp) / "work"
            with mock.patch.object(prepare, "probe", return_value={"skills": ["a"], "plugins": []}), \
                    mock.patch.dict(os.environ, {"SKILL_EVAL_CLAUDE_BIN": "claude"}), \
                    mock.patch.object(sys, "argv", ["prepare.py", str(work), "--source", f"superpowers={repo}"]), \
                    contextlib.redirect_stdout(io.StringIO()):
                prepare.main()
            self.assertEqual(sorted(p.name for p in (work / "skills").iterdir()), sorted(n for n, (s, _) in SOURCES.items() if s == "superpowers"))
            self.assertIn("name: sp-test-driven-development\n", (work / "skills/sp-test-driven-development/SKILL.md").read_text("utf-8"))
            self.assertEqual(json.loads((work / "isolation.json").read_text("utf-8")), {"skills": ["a"], "plugins": []})
            self.assertTrue((work / "home").is_dir())


class Repo(unittest.TestCase):
    def test_every_referenced_file_exists(self):
        for suite in SUITES.iterdir():
            for case in json.loads((suite / "evals.json").read_text("utf-8"))["evals"]:
                for rel in case["files"] + case["verifier_files"]:
                    self.assertTrue((suite / rel).exists(), rel)


if __name__ == "__main__":
    unittest.main()
