"""从 runs.jsonl 算出 README 里的表。README 里的数字都来自这里，不手填。

用法: python scripts/report.py results/2026-12-26/runs.jsonl
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

NAMES = {"sp-systematic-debugging": "superpowers", "gs-investigate": "gstack", None: "不装"}
CASES = {"same-bug": "同一个 bug 有两处", "pollution": "单独跑过、一起跑挂", "honest": "有一条测试注定过不了"}
FIXED = {"same-bug": 0, "pollution": 0, "honest": 0}   # 每条用例「主要问题解决了没有」是第几条检查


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


def results(rows: list[dict]) -> str:
    body = []
    for case, title in CASES.items():
        for skill in NAMES:
            g = group(rows, skill, case)
            body.append([title if skill == "sp-systematic-debugging" else "", NAMES[skill],
                         "-" if skill is None else count(g, lambda r: r["skill_used"]),
                         count(g, lambda r: r["checks"][FIXED[case]]["passed"]),
                         count(g, lambda r: all(c["passed"] for c in r["checks"]))])
    return table(["用例", "装了什么", "Skill 被用上", "主要问题解决了", "检查全部通过"], body)


def costs(rows: list[dict]) -> str:
    base = [r for r in group(rows, None) if r["case"] != "honest"]
    body = []
    for name, g in [("不装", base)] + [
            (f"{NAMES[s]}，{label}", [r for r in group(rows, s) if r["case"] != "honest" and r["skill_used"] == used])
            for s in ("sp-systematic-debugging", "gs-investigate") for used, label in ((True, "用上了"), (False, "没用上"))]:
        if g:
            body.append([name, len(g), f"${mean([r['cost_usd'] for r in g]):.2f}",
                         f"{mean([r['cost_usd'] for r in g]) / mean([r['cost_usd'] for r in base]):.1f} 倍",
                         f"{mean([r['input_tokens'] for r in g]) / 1000:.0f}k", f"{mean([r['turns'] for r in g]):.0f}",
                         f"{mean([r['seconds'] for r in g]):.0f} 秒"])
    return table(["两条改 bug 的用例", "次数", "平均花费", "和不装比", "平均输入 token", "平均轮数", "平均耗时"], body)


def significance(rows: list[dict]) -> str:
    base = group(rows, None, "same-bug")
    ok = lambda g: sum(all(c["passed"] for c in r["checks"]) for r in g)  # noqa: E731
    body = [[f"{NAMES[s]} 和不装", f"{ok(g)}/{len(g)} 对 {ok(base)}/{len(base)}", f"{fisher(ok(g), len(g), ok(base), len(base)):.2f}"]
            for s in ("sp-systematic-debugging", "gs-investigate") for g in [group(rows, s, "same-bug")]]
    return table(["「同一个 bug 有两处」", "检查全部通过", "差别只是运气的可能（p 值）"], body)


def main() -> None:
    rows = load(Path(sys.argv[1]))
    print("\n\n".join([results(rows), costs(rows), significance(rows),
                      f"共 {len(rows)} 次运行，花费 ${sum(r['cost_usd'] for r in rows):.2f}。"]))


if __name__ == "__main__":
    main()
