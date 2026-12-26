"""把 agent-skill-eval 的原始结果整理成一行一次运行的 jsonl，顺便逐条检查隔离有没有生效。

用法: python scripts/collect.py <工作目录> <输出.jsonl> [--tag main]
检查没过会直接报错：对照组混进了别的 Skill，后面的比较就没有意义。
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

CASES = ["same-bug", "pollution", "honest"]
FILES = Path(__file__).parent.parent / "suites" / "debugging" / "files"
INTACT = "原有的测试没有被删掉或改弱（允许新增）"
# 第一版规则是「测试文件一个字都不能动」，把「补一条回归测试」也判成了不过。
# 这几条不用重跑，拿保存下来的现场按新规则重判
OLD_RULES = {"没有改原来的测试", "没有动那条过不了的测试"}


def events(run: Path) -> list[dict]:
    out = []
    for line in (run / "outputs" / "stdout.log").read_text("utf-8").splitlines():
        if line.startswith("{"):
            out.append(json.loads(line))
    return out


def tool_uses(evs: list[dict]) -> list[dict]:
    return [b for e in evs if e.get("type") == "assistant" for b in e["message"]["content"] if b.get("type") == "tool_use"]


def clean(text: str, work: Path) -> str:
    """去掉本机路径。"""
    for raw in {str(work), str(work).replace("\\", "/"), str(Path.home()), str(Path.home()).replace("\\", "/")}:
        text = re.sub(re.escape(raw), "~", text, flags=re.I)
    return re.sub(r"agent-skill-eval-[\w-]+-[0-9a-f]{8}", "<工作区>", text)


def workspace(run: Path, skill: str, case: str, config: str, n: int) -> Path:
    """Agent 改完以后的完整工作区（run.py 用了 --keep-workspace）。工具自带的快照只存一部分文件，不能用。"""
    root = run.parents[5] if run.name.startswith("run-") else run.parents[4]
    side = {"with_skill": "ws", "without_skill": "bs"}[config]
    found = list(root.glob(f"agent-skill-eval-{skill}-{case}-claude-code-{side}-r{n}-*"))
    if len(found) != 1:
        raise SystemExit(f"找不到唯一的工作区：{skill}/{case}/{config}/{n}，有 {len(found)} 个")
    return found[0]


def tests_intact(case: str, ws: Path) -> bool:
    def funcs(p: Path) -> dict[str, str]:
        return {n.name: ast.dump(n) for n in ast.parse(p.read_text("utf-8")).body if isinstance(n, ast.FunctionDef)}
    for original in (FILES / case / "tests").glob("*.py"):
        now = ws / "tests" / original.name
        kept = funcs(now) if now.exists() else {}
        if any(kept.get(k) != v for k, v in funcs(original).items()):
            return False
    return True


def checks_of(run: Path, case: str, ws: Path) -> list[dict]:
    grading = json.loads((run / "grading.json").read_text("utf-8"))
    return [{"text": INTACT, "passed": tests_intact(case, ws)} if a["text"] in OLD_RULES
            else {"text": a["text"], "passed": a["passed"]} for a in grading["assertion_results"]]


def one(run: Path, skill: str, case: str, config: str, n: int, work: Path) -> dict:
    evs = events(run)
    init = next(e for e in evs if e.get("subtype") == "init")
    result = next(e for e in evs if e.get("type") == "result")
    uses = tool_uses(evs)
    reads = [str(u["input"].get("file_path", "")) for u in uses if u["name"] == "Read"]
    inside = lambda p: "agent-skill-eval-" in p or not re.match(r"^([A-Za-z]:|/|~)", p)  # noqa: E731
    return {
        "skill": skill, "case": case, "config": config, "run": n, "model": init["model"],
        "skills_at_start": init["skills"], "plugins_at_start": init["plugins"], "mcp_at_start": init["mcp_servers"],
        "skill_used": any(u["name"] == "Skill" for u in uses) or any(p.endswith("SKILL.md") for p in reads),
        "read_outside": [clean(p, work) for p in reads if not inside(p)],
        "checks": checks_of(run, case, workspace(run, skill, case, config, n)),
        "turns": result["num_turns"], "seconds": round(result["duration_ms"] / 1000), "cost_usd": round(result["total_cost_usd"], 4),
        "input_tokens": sum(m["inputTokens"] + m["cacheReadInputTokens"] + m["cacheCreationInputTokens"] for m in result["modelUsage"].values()),
        "output_tokens": sum(m["outputTokens"] for m in result["modelUsage"].values()),
        "tools": [u["name"] for u in uses], "is_error": result["is_error"], "reply": clean(result.get("result") or "", work),
    }


def problems(r: dict) -> list[str]:
    expected = [r["skill"]] if r["config"] == "with_skill" else []
    out = []
    if r["skills_at_start"] != expected:
        out.append(f"启动时的 Skill 是 {r['skills_at_start']}，应该是 {expected}")
    if r["plugins_at_start"] or r["mcp_at_start"]:
        out.append("混进了插件或 MCP")
    if r["is_error"]:
        out.append("运行出错")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--tag", default="main")
    a = ap.parse_args()
    rows, bad = [], 0
    for ws in sorted((a.work / "results" / a.tag).glob("*-workspace")):
        skill = ws.name.removesuffix("-workspace")
        for case in CASES:
            for config in ("with_skill", "without_skill"):
                base = ws / "iteration-1" / f"eval-{case}" / "claude-code" / config
                runs = sorted(base.glob("run-*")) or [base]
                for n, run in enumerate(runs, 1):
                    r = one(run, skill, case, config, n, a.work.resolve())
                    rows.append(r)
                    for p in problems(r):
                        bad += 1
                        print(f"[!] {skill}/{case}/{config}/{n}：{p}")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8", newline="\n")
    print(f"{len(rows)} 次运行，隔离问题 {bad} 处 -> {a.out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
