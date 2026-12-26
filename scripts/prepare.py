"""准备一次评测要用的本机环境：隔离清单、临时 HOME、被测 Skill 的干净拷贝。

用法: python scripts/prepare.py <工作目录> --source superpowers=<仓库> --source gstack=<仓库>

--source 的名字对应 suites.py 里的 SOURCES。只准备给了来源的那些 Skill。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from suites import SOURCES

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


def gstack_home(repo: Path, home: Path) -> None:
    """gstack 的 Skill 会调用 ~/.claude/skills/gstack/bin 里的脚本，临时 HOME 里要有一份；大的可执行文件用不到。"""
    dest = home / ".claude" / "skills" / "gstack"
    if not dest.exists():
        shutil.copytree(repo / "bin", dest / "bin",
                        ignore=lambda d, names: [n for n in names if (Path(d) / n).is_file() and (Path(d) / n).stat().st_size > 2_000_000])
        shutil.copy2(repo / "VERSION", dest / "VERSION")
        for m in (".feature-prompted-continuous-checkpoint", ".feature-prompted-model-overlay"):
            (dest / m).touch()
    # 当成已经用过一阵子的老用户：首次使用的提问都答过了，遥测关掉
    state = home / ".gstack"
    state.mkdir(parents=True, exist_ok=True)
    for m in MARKERS:
        (state / m).touch()
    (state / "config.yaml").write_text("telemetry: off\nproactive: true\nrouting_declined: true\nupdate_check: false\n", "utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("--source", action="append", required=True, metavar="名字=仓库路径", help="可以写多次")
    a = ap.parse_args()
    repos = {name: Path(path) for name, _, path in (s.partition("=") for s in a.source)}
    unknown = set(repos) - {source for source, _ in SOURCES.values()}
    if unknown:
        ap.error(f"suites.py 的 SOURCES 里没有用到 {'、'.join(unknown)}")
    a.work.mkdir(parents=True, exist_ok=True)

    skills = a.work / "skills"
    # 换个名字再装：本机已经装了同名的，关掉它的时候会把被测的这份也一起关掉
    ready = []
    for name, (source, rel) in SOURCES.items():
        if source not in repos:
            continue
        repo, dest = repos[source], skills / name
        ready.append(name)
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(repo / rel, dest)
        md = dest / "SKILL.md"
        text, n = re.subn(r"(?m)^name: .*$", f"name: {name}", md.read_text("utf-8"), count=1)
        assert n == 1
        md.write_text(text, "utf-8", newline="\n")

    home = a.work / "home"
    home.mkdir(exist_ok=True)
    if "gstack" in repos:
        gstack_home(repos["gstack"], home)

    iso = probe(os.environ["SKILL_EVAL_CLAUDE_BIN"], a.work)
    (a.work / "isolation.json").write_text(json.dumps(iso, ensure_ascii=False), "utf-8")
    versions = {n: " ".join(filter(None, [(p / "VERSION").read_text().strip() if (p / "VERSION").exists() else "", commit_of(p)])) for n, p in repos.items()}
    (a.work / "versions.json").write_text(json.dumps(versions, ensure_ascii=False), "utf-8")
    print(f"准备好 {'、'.join(ready)}")
    print(f"关掉用户 Skill {len(iso['skills'])} 个、插件 {len(iso['plugins'])} 个；版本 {versions}")


if __name__ == "__main__":
    main()
