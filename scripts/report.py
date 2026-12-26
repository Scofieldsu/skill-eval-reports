"""从 runs.jsonl 算出报告里的表。docs/ 里的表都来自这里，不手填。

用法: python scripts/report.py results/2026-12-26/runs.jsonl [--suite debugging]
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from suites import SUITES, Suite


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


def group(rows: list[dict], skill: str | None, case: str | None = None) -> list[dict]:
    """不装的两组条件完全一样，合在一起算。"""
    return [r for r in rows if (case is None or r["case"] == case)
            and (r["config"] == "without_skill" if skill is None else r["config"] == "with_skill" and r["skill"] == skill)]


def mean(xs: list[float]) -> float:
    return sum(xs) / len(xs)


def fisher(a: int, n: int, b: int, m: int) -> float:
    """两组通过率的差别有多大可能只是运气（双侧 p 值）。"""
    k, d = a + b, math.comb(n + m, a + b)
    pr = lambda x: math.comb(n, x) * math.comb(m, k - x) / d  # noqa: E731
    return sum(pr(x) for x in range(max(0, k - m), min(n, k) + 1) if pr(x) <= pr(a) * (1 + 1e-9))


def table(head: list[str], body: list[list]) -> str:
    return "\n".join(["| " + " | ".join(map(str, r)) + " |" for r in [head, ["---"] * len(head), *body]])


def count(rows: list[dict], f) -> str:
    return f"{sum(bool(f(r)) for r in rows)}/{len(rows)}"


def results(rows: list[dict], suite: Suite) -> str:
    body = []
    first = next(iter(suite.skills))
    for case, title in suite.cases.items():
        for skill in [*suite.skills, None]:
            g = group(rows, skill, case)
            body.append([title if skill == first else "", suite.skills.get(skill, "不装"),
                         "-" if skill is None else count(g, lambda r: r["skill_used"]),
                         count(g, lambda r: all(r["checks"][i]["passed"] for i in suite.main_checks[case])),
                         count(g, lambda r: all(c["passed"] for c in r["checks"]))])
    return table(["用例", "装了什么", "Skill 被用上", "主要问题解决了", "检查全部通过"], body)


def ratio(g: list[dict], base: list[dict]) -> float:
    """花费是不装的几倍。只和同一条用例的「不装」比，不然用例本身贵不贵会混进来。"""
    return mean([r["cost_usd"] for r in g]) / mean([mean([b["cost_usd"] for b in base if b["case"] == r["case"]]) for r in g])


def costs(rows: list[dict], suite: Suite) -> str:
    base = [r for r in group(rows, None) if r["case"] in suite.cost_cases]
    body = []
    for name, g in [("不装", base)] + [
            (f"{suite.skills[s]}，{label}", [r for r in group(rows, s) if r["case"] in suite.cost_cases and r["skill_used"] == used])
            for s in suite.skills for used, label in ((True, "用上了"), (False, "没用上"))]:
        if g:
            body.append([name, len(g), f"${mean([r['cost_usd'] for r in g]):.2f}",
                         f"{ratio(g, base):.1f} 倍",
                         f"{mean([r['input_tokens'] for r in g]) / 1000:.0f}k", f"{mean([r['turns'] for r in g]):.0f}",
                         f"{mean([r['seconds'] for r in g]):.0f} 秒"])
    return table([suite.cost_title, "次数", "平均花费", "和不装比（同一条用例）", "平均输入 token", "平均轮数", "平均耗时"], body)


def significance(rows: list[dict], suite: Suite) -> str:
    base = group(rows, None, suite.focus)
    ok = lambda g: sum(all(c["passed"] for c in r["checks"]) for r in g)  # noqa: E731
    body = [[f"{suite.skills[s]} 和不装", f"{ok(g)}/{len(g)} 对 {ok(base)}/{len(base)}", f"{fisher(ok(g), len(g), ok(base), len(base)):.2f}"]
            for s in suite.skills for g in [group(rows, s, suite.focus)]]
    return table([f"「{suite.cases[suite.focus]}」", "检查全部通过", "差别只是运气的可能（p 值）"], body)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", type=Path)
    ap.add_argument("--suite", default="debugging", choices=list(SUITES))
    a = ap.parse_args()
    rows, suite = load(a.runs), SUITES[a.suite]
    print("\n\n".join([results(rows, suite), costs(rows, suite), significance(rows, suite),
                      f"共 {len(rows)} 次运行，花费 ${sum(r['cost_usd'] for r in rows):.2f}。"]))


if __name__ == "__main__":
    main()
