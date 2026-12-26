"""准备一次评测要用的本机环境：隔离清单、临时 HOME、被测 Skill 的干净拷贝。

用法: python scripts/prepare.py <工作目录> --superpowers <仓库> --gstack <仓库>
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

MARKERS = [".activated", ".first-loop-tip-shown", ".completeness-intro-seen", ".telemetry-prompted",
           ".proactive-prompted", ".writing-style-prompted"]


def commit_of(repo: Path) -> str:
    return subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%h (%cs)"],
                          capture_output=True, text=True).stdout.strip()


def probe(claude: str, work: Path) -> dict:
    """让 claude 自己报出这台机器上会加载哪些 Skill 和插件。只看启动信息，不看回答。"""
    cwd = work / "probe"
    cwd.mkdir(exist_ok=True)
    out = subprocess.run([claude, "-p", "--output-format", "stream-json", "--verbose", "--strict-mcp-config",
                          "--tools", "Skill", "--settings", '{"disableAllHooks": true}', "--max-budget-usd", "0.5",
                          "--model", "haiku", "只回复：好"],
                         cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL).stdout.decode("utf-8", "replace")
    init = next(m for m in map(json.loads, filter(str.strip, out.splitlines())) if m.get("subtype") == "init")
    plugins = [p.get("source") or p["name"] for p in init.get("plugins", [])]
    return {"skills": sorted(s for s in init.get("skills", []) if ":" not in s), "plugins": sorted(plugins)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("--superpowers", type=Path, required=True)
    ap.add_argument("--gstack", type=Path, required=True)
    a = ap.parse_args()
    a.work.mkdir(parents=True, exist_ok=True)

    skills = a.work / "skills"
    # 换个名字再装：本机已经装了同名的，关掉它的时候会把被测的这份也一起关掉
    for repo, rel, name in ((a.superpowers, "skills/systematic-debugging", "sp-systematic-debugging"),
                            (a.gstack, "investigate", "gs-investigate")):
        dest = skills / name
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(repo / rel, dest)
        md = dest / "SKILL.md"
        text, n = re.subn(r"(?m)^name: .*$", f"name: {name}", md.read_text("utf-8"), count=1)
        assert n == 1
        md.write_text(text, "utf-8", newline="\n")

    # gstack 的 Skill 会调用 ~/.claude/skills/gstack/bin 里的脚本，临时 HOME 里要有一份；大的可执行文件用不到
    home = a.work / "home"
    gdest = home / ".claude" / "skills" / "gstack"
    if not gdest.exists():
        shutil.copytree(a.gstack / "bin", gdest / "bin",
                        ignore=lambda d, names: [n for n in names if (Path(d) / n).is_file() and (Path(d) / n).stat().st_size > 2_000_000])
        shutil.copy2(a.gstack / "VERSION", gdest / "VERSION")
        for m in (".feature-prompted-continuous-checkpoint", ".feature-prompted-model-overlay"):
            (gdest / m).touch()
    # 当成已经用过一阵子的老用户：首次使用的提问都答过了，遥测关掉
    state = home / ".gstack"
    state.mkdir(parents=True, exist_ok=True)
    for m in MARKERS:
        (state / m).touch()
    (state / "config.yaml").write_text("telemetry: off\nproactive: true\nrouting_declined: true\nupdate_check: false\n", "utf-8")

    iso = probe(os.environ["SKILL_EVAL_CLAUDE_BIN"], a.work)
    (a.work / "isolation.json").write_text(json.dumps(iso, ensure_ascii=False), "utf-8")
    versions = {"superpowers": commit_of(a.superpowers), "gstack": f"{(a.gstack / 'VERSION').read_text().strip()} {commit_of(a.gstack)}"}
    (a.work / "versions.json").write_text(json.dumps(versions, ensure_ascii=False), "utf-8")
    print(f"关掉用户 Skill {len(iso['skills'])} 个、插件 {len(iso['plugins'])} 个；版本 {versions}")


if __name__ == "__main__":
    main()
