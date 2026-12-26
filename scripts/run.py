"""用 agent-skill-eval 跑一遍：每个 Skill 一组「装 / 不装」，每条用例重复多次。

先跑 prepare.py。用法:
    python scripts/run.py <工作目录> [--runs 3] [--skill sp-systematic-debugging] [--eval-id same-bug]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

SUITE = Path(__file__).parent.parent / "suites" / "debugging"
SKILLS = ["sp-systematic-debugging", "gs-investigate"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--skill", action="append", choices=SKILLS)
    ap.add_argument("--eval-id", action="append", default=[])
    ap.add_argument("--tag", default="main", help="结果目录名")
    a = ap.parse_args()
    work = a.work.resolve()
    bin_dir = Path(sys.executable).parent
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "PYTHONUTF8": "1",  # 中文 Windows 默认 GBK，工具读文件没写编码
           "SKILL_EVAL_ISOLATION": str(work / "isolation.json"), "SKILL_EVAL_HOME": str(work / "home")}
    suite = json.loads((SUITE / "evals.json").read_text("utf-8"))
    code = 0
    for skill in a.skill or SKILLS:
        evals = SUITE / f".gen-{skill}.json"   # 工具要求 skill_name 和目录名一致，夹具又按相对路径找
        evals.write_text(json.dumps({**suite, "skill_name": skill}, ensure_ascii=False), "utf-8")
        try:
            cmd = [str(bin_dir / "agent-skill-eval"), "run", "--skill", str(work / "skills" / skill), "--evals", str(evals),
                   "--agent", "claude-code", "--agent-model", f"claude-code={a.model}", "--runs", str(a.runs),
                   "--concurrency", str(a.concurrency), "--timeout", "600", "--retries", "0", "--allow-host-exec", "--keep-workspace",
                   "--workspace", str(work / "results" / a.tag)]
            for e in a.eval_id:
                cmd += ["--eval-id", e]
            code |= subprocess.run(cmd, env=env).returncode
        finally:
            evals.unlink(missing_ok=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
