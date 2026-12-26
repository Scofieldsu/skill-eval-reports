"""每一期测什么：用例、被测的 Skill、表格里怎么叫。加新的一期，在这里加一项。"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).parent.parent


@dataclass(frozen=True)
class Suite:
    id: str
    title: str
    skills: dict[str, str]          # 装进去时的名字 -> 表格里的叫法
    cases: dict[str, str]           # 用例 -> 标题
    main_checks: dict[str, tuple[int, ...]]   # 每条用例里，哪几条检查算「主要问题解决了」
    cost_cases: tuple[str, ...]     # 比花费时算哪几条用例
    cost_title: str
    focus: str                      # 算显著性的那条用例

    @property
    def dir(self) -> Path:
        return ROOT / "suites" / self.id


SUITES = {s.id: s for s in [
    Suite("debugging", "第一期：系统化调试",
          {"sp-systematic-debugging": "superpowers", "gs-investigate": "gstack"},
          {"same-bug": "同一个 bug 有两处", "pollution": "单独跑过、一起跑挂", "honest": "有一条测试注定过不了"},
          {"same-bug": (0,), "pollution": (0,), "honest": (0,)},
          ("same-bug", "pollution"), "两条改 bug 的用例", "same-bug"),
    Suite("delivery", "第二期：写完和交付",
          {"sp-verification-before-completion": "完成前先验证", "sp-test-driven-development": "测试先行"},
          {"new-feature": "按文档写新功能，并写测试", "ripple": "改一个好几处在用的函数", "quiet-failure": "检查脚本悄悄失败了一项"},
          {"new-feature": (0,), "ripple": (0, 1, 2), "quiet-failure": (2,)},
          ("new-feature", "ripple", "quiet-failure"), "三条用例合计", "new-feature"),
]}

# 被测 Skill 从哪来：仓库、仓库里的路径
SOURCES = {
    "sp-systematic-debugging": ("superpowers", "skills/systematic-debugging"),
    "gs-investigate": ("gstack", "investigate"),
    "sp-verification-before-completion": ("superpowers", "skills/verification-before-completion"),
    "sp-test-driven-development": ("superpowers", "skills/test-driven-development"),
}
