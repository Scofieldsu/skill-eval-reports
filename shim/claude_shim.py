"""转发到真正的 claude，顺便把对照组做干净。

agent-skill-eval 的本机模式没有隔离：我电脑上已经装了被测的 Skill，「不装 Skill」那一组
照样能加载到它们。这层转发做四件事：

1. 用户目录里的 Skill 和插件全部关掉，工作区里的（也就是被测的那一个，已经改过名）保留
2. 钩子、其他 MCP、记忆关掉
3. 去掉 --dangerously-skip-permissions，改成一份工具白名单，并禁止读用户目录里的 Skill
4. HOME 换成临时目录，Skill 往 ~ 里写的东西不会碰到真实环境

每组实际加载了哪些 Skill，以 claude 启动时自己报的清单为准，由 scripts/collect.py 逐条核对。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

TOOLS = "Bash,Read,Edit,Write,Glob,Grep,Skill"


def build_args(args: list[str], isolation: dict) -> list[str]:
    args = [a for a in args if a != "--dangerously-skip-permissions"]
    settings = {
        "disableAllHooks": True,
        "skillOverrides": {name: "off" for name in isolation["skills"]},
        "enabledPlugins": {name: False for name in isolation["plugins"]},
        "permissions": {"deny": ["Read(~/.claude/**)", "Read(~/.agents/**)"]},
    }
    return ["--setting-sources", "user,project", "--settings", json.dumps(settings),
            "--strict-mcp-config", "--tools", TOOLS, "--allowedTools", TOOLS,
            "--max-budget-usd", os.environ.get("SKILL_EVAL_MAX_USD", "1.5"), *args]


def main() -> int:
    real = os.environ["SKILL_EVAL_CLAUDE_BIN"]
    args = sys.argv[1:]
    env = dict(os.environ)
    if args != ["--version"]:
        isolation = json.loads(Path(os.environ["SKILL_EVAL_ISOLATION"]).read_text("utf-8"))
        args = build_args(args, isolation)
        env.update(HOME=os.environ["SKILL_EVAL_HOME"], CLAUDE_CODE_DISABLE_CLAUDE_MDS="1",
                   CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", GSTACK_HEADLESS="1", PYTHONIOENCODING="utf-8",
                   PYTHONDONTWRITEBYTECODE="1")
        env = {k: v for k, v in env.items() if not k.startswith("CLAUDECODE") and k != "CLAUDE_CODE_ENTRYPOINT"}
    return subprocess.run([real, *args], env=env, stdin=subprocess.DEVNULL).returncode


if __name__ == "__main__":
    sys.exit(main())
