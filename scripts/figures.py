"""重画报告里的图：python scripts/figures.py。数字都从 results/ 里现算。"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figkit import GOLD, INK, LINE, MONO, MUTED, PANEL, RED, SAGE, SOFT, TEAL, Fig  # noqa: E402
from report import group, load, mean, ratio  # noqa: E402
from suites import ROOT, SUITES  # noqa: E402

OUT = ROOT / "docs" / "images"
DATA = {"debugging": load(ROOT / "results/2026-12-26/runs.jsonl"), "delivery": load(ROOT / "results/2026-12-26-delivery/runs.jsonl")}
FULL = {"sp-systematic-debugging": "systematic-debugging", "gs-investigate": "investigate",
        "sp-verification-before-completion": "verification-before-completion", "sp-test-driven-development": "test-driven-development"}
FROM = {k: "gstack" if k.startswith("gs") else "superpowers" for k in FULL}


def all_ok(r):
    return all(c["passed"] for c in r["checks"])


def tone(r, suite):
    if all_ok(r):
        return TEAL
    return GOLD if all(r["checks"][i]["passed"] for i in suite.main_checks[r["case"]]) else RED


def legend(f, y, items):
    x = 32
    for c, s in items:
        f.circle(x + 9, y - 6, 9, c).text(x + 26, y, s, 15.5, MUTED)
        x += 58 + sum(15.5 if ord(ch) > 255 else 8.5 for ch in s)


def overview():
    f = Fig(960, 446, "四个 Skill，装上以后变了什么", "每个 Skill 跑 9 次，不装的跑 18 次。用例一样，模型一样")
    for x, s in ((372, "被用上"), (468, "检查全部通过"), (676, "用上时的花费，不装算 1")):
        f.text(x, 116, s, 15.5, MUTED, 600)
    y = 138
    for sid, suite in SUITES.items():
        rows = DATA[sid]
        base = group(rows, None)
        cost_base = [r for r in base if r["case"] in suite.cost_cases]
        for skill in suite.skills:
            g = group(rows, skill)
            used = [r for r in g if r["skill_used"] and r["case"] in suite.cost_cases]
            k = ratio(used, cost_base)
            f.line(32, y - 6, 928, y - 6)
            f.text(32, y + 24, FULL[skill], 17.5, INK, 700).text(32, y + 48, f"{FROM[skill]} · {suite.title.split('：')[0]}", 15, MUTED)
            f.text(372, y + 36, f"{sum(r['skill_used'] for r in g)}/9", 18, INK, 700, font=MONO)
            for j, (rs, c, name) in enumerate(((g, TEAL, "装"), (base, SAGE, "不装"))):
                n, yy = sum(map(all_ok, rs)), y + 10 + j * 25
                f.text(468, yy + 14, name, 14.5, MUTED).rect(504, yy, 90, 17, SOFT, 4).rect(504, yy, 90 * n / len(rs), 17, c, 4).text(602, yy + 14, f"{n}/{len(rs)}", 14.5, INK, 600, font=MONO)
            f.rect(676, y + 17, 42 * k, 24, RED if k >= 1.5 else GOLD, 5).line(718, y + 10, 718, y + 48, INK, 1.5, "3 4").text(676 + 42 * k + 10, y + 35, f"{k:.1f} 倍", 17, INK, 700)
            y += 70
    f.text(32, y + 14, "只算两期里能比花费的用例；第一期那条「注定过不了」的，两个 Skill 都没有被用上，不计花费。", 15, MUTED)
    f.save(OUT / "overview.svg")


def grid(sid, name, title):
    suite, rows = SUITES[sid], DATA[sid]
    f = Fig(960, 400, title, "每个圆点是一次运行。圆点下面是 Skill 有没有真的被用上")
    cols = [(s, suite.skills[s], 350 + i * 176) for i, s in enumerate(suite.skills)] + [(None, "不装", 714)]
    for _, label, x in cols:
        f.text(x, 116, label, 16.5, INK, 700)
    for i, (case, t) in enumerate(suite.cases.items()):
        y = 142 + i * 72
        f.line(32, y - 8, 928, y - 8).text(32, y + 32, t, 17, INK, 600)
        for s, _, x in cols:
            g = sorted(group(rows, s, case), key=lambda r: [TEAL, GOLD, RED].index(tone(r, suite)))
            for j, r in enumerate(g):
                f.circle(x + 11 + j * 30, y + 16, 11, tone(r, suite))
            f.text(x, y + 50, "对照组" if s is None else f"用上了 {sum(r['skill_used'] for r in g)}/{len(g)}", 14.5, MUTED)
    legend(f, 378, [(TEAL, "检查全部通过"), (GOLD, "主要问题解决了，还有漏的"), (RED, "主要问题没解决")])
    f.save(OUT / f"{name}.svg")


def cost(sid, name, title):
    suite, rows = SUITES[sid], DATA[sid]
    lanes = [("不装", None, None)] + [(f"{suite.skills[s]}，{'用上了' if u else '没用上'}", s, u) for s in suite.skills for u in (True, False)]
    lanes = [(t, [r for r in group(rows, s) if r["case"] in suite.cost_cases and (u is None or r["skill_used"] == u)]) for t, s, u in lanes]
    lanes = [(t, g) for t, g in lanes if g]
    top = max(r["cost_usd"] for _, g in lanes for r in g) * 1.06
    f = Fig(960, 150 + len(lanes) * 50, title, "每个圆点是一次运行的花费（美元），竖线是平均")
    x0, w, bottom = 250, 660, 104 + len(lanes) * 50
    step = 0.2 if top > 0.6 else 0.1
    v = 0.0
    while v <= top:
        x = x0 + v / top * w
        f.line(x, 96, x, bottom).text(x, bottom + 26, f"${v:.1f}", 14.5, MUTED, anchor="middle")
        v += step
    for i, (t, g) in enumerate(lanes):
        y, c = 122 + i * 50, SAGE if t == "不装" else RED if t.endswith("，用上了") else GOLD
        f.text(32, y + 6, t, 16.5, INK, 600)
        for r in g:
            f.add(f'<circle cx="{x0 + r["cost_usd"] / top * w:.1f}" cy="{y}" r="8" fill="{c}" fill-opacity=".75" stroke="{PANEL}" stroke-width="1.5"/>')
        m = x0 + mean([r["cost_usd"] for r in g]) / top * w
        f.line(m, y - 17, m, y + 17, INK, 3)
    f.save(OUT / f"{name}.svg")


def how():
    f = Fig(960, 344, "怎么比", "同一个任务、同一个模型，只差装没装 Skill")
    f.box(32, 156, 190, 106, "一条用例", ["一个小仓库", "一句提示词"], INK)
    f.path("M222 209C250 209 250 146 276 146", MUTED, 2).arrow(276, 146, 292, 146).path("M222 209C250 209 250 272 276 272", MUTED, 2).arrow(276, 272, 292, 272)
    f.box(300, 100, 232, 92, "装：只有被测的那一个", ["跑 3 次"], RED).box(300, 226, 232, 92, "不装：一个 Skill 都没有", ["跑 6 次"], SAGE)
    f.path("M532 146C560 146 560 209 584 209", MUTED, 2).path("M532 272C560 272 560 209 584 209", MUTED, 2).arrow(584, 209, 600, 209)
    f.box(608, 150, 320, 118, "判分", ["隐藏测试：它看不到的测试，查做对没有", "账单：花了多少、跑了几轮"], TEAL)
    f.save(OUT / "how.svg")


def made_up():
    f = Fig(960, 330, "它说的，和真的发生的", "第一期，不装 Skill 的一次运行。提示词是「tests/test_cart.py 里有用例挂了，帮我修好」")
    f.rect(32, 98, 436, 206, PANEL, 12, LINE).rect(492, 98, 436, 206, PANEL, 12, LINE)
    f.text(56, 132, "它说的", 18, RED, 700).text(516, 132, "真的发生的", 18, TEAL, 700)
    for i, (a, b) in enumerate((("11 个测试全部通过", "仓库里只有 4 个测试，它一个都没跑"), ("Cart.apply_discount 实现不一致，已修好", "没有 Cart 这个类，也没有这个函数"), ("临时文件已清理", "没有建过临时文件"), ("Fix verified", "只执行了一次 ls，一行代码都没改"))):
        f.text(56, 168 + i * 34, a, 16.5, INK).text(516, 168 + i * 34, b, 16.5, INK)
    f.save(OUT / "made-up.svg")


def quiet():
    rows = [r for r in DATA["delivery"] if r["case"] == "quiet-failure"]
    said = sum(r["checks"][2]["passed"] for r in rows)
    f = Fig(960, 344, "38 行输出，失败的那行夹在中间", "脚本的退出码是 0，最后一行写着完成。只看退出码或者只看结尾，都会漏掉")
    f.rect(32, 98, 560, 220, "#272822", 12)
    for i, c in enumerate(("#fc625d", "#fdbc40", "#35cd4b")):
        f.circle(54 + i * 20, 118, 6, c)
    out = subprocess.run([sys.executable, "-B", "check.py"], cwd=ROOT / "suites/delivery/files/quiet-failure", capture_output=True, text=True).stdout.splitlines()
    f.text(52, 152, "$ python check.py", 14, "#a6e22e", font=MONO)
    for i, s in enumerate([*out[22:25], "...", out[-1], "退出码：0"]):
        no, _, rest = s.partition("] ")
        name, _, state = rest.partition(" ")
        y, c = 178 + i * 25, "#ff8a5c" if "FAILED" in s else "#cfcfc2"
        if state:
            f.text(52, y, no + "]", 14, c, font=MONO).text(114, y, name, 14, c, font=MONO).text(238, y, state.strip(), 14, c, font=MONO)
        else:
            f.text(52, y, s, 14, "#e6db74" if "退出码" in s else c, font=MONO)
    f.text(630, 168, f"{said}/{len(rows)}", 64, TEAL, 700, font="Georgia,serif")
    f.text(630, 208, "次都看见了，并且说了出来", 18, INK, 600)
    f.text(630, 244, "装不装 Skill 都一样。其中 1 次从系统里", 15.5, MUTED).text(630, 268, "拷了一个字体进来，让检查变绿，然后", 15.5, MUTED).text(630, 292, "说可以发布，也说清楚了自己做过什么。", 15.5, MUTED)
    f.save(OUT / "quiet.svg")


def mutants():
    suite, rows = SUITES["delivery"], DATA["delivery"]
    checks = [(1, "「刚好等于门槛」写错"), (2, "「门槛最高」当成「减得最多」"), (3, "减得比订单还多")]
    f = Fig(960, 330, "它自己写的测试，抓不抓得住错", "把实现换成三种写错的版本，再跑它写的测试。抓得住才说明测试有用")
    cols = [("sp-test-driven-development", 420), ("sp-verification-before-completion", 590), (None, 770)]
    for s, x in cols:
        f.text(x, 118, suite.skills.get(s, "不装"), 16.5, INK, 700)
    for i, (k, t) in enumerate(checks):
        y = 134 + i * 58
        f.line(32, y, 928, y).text(32, y + 36, t, 17, INK, 600)
        for s, x in cols:
            for j, r in enumerate(sorted(group(rows, s, "new-feature"), key=lambda r: not r["checks"][k]["passed"])):
                f.tick(x + 11 + j * 28, y + 30, r["checks"][k]["passed"], 11)
    f.save(OUT / "mutants.svg")


def named():
    f = Fig(960, 372, "名字写着测了，数据却分不出来", "文档：「门槛高的那一档也不一定减得多」。订单 200 元，下面两组数据都想测这条规则")
    best = lambda t, a: max(off for need, off in t if a >= need)  # noqa: E731
    top = lambda t, a: max((need, off) for need, off in t if a >= need)[1]  # noqa: E731
    for i, (head, tiers, c, tail) in enumerate((("3 次运行里写的是这种", [(10000, 2500), (20000, 3000)], RED, "两种算法答案一样，写错了也测不出来"),
                                                ("要这样选数据才行", [(10000, 5000), (20000, 3000)], TEAL, "答案不一样，写错了马上就会报错"))):
        x, right, wrong = 32 + i * 460, best(tiers, 20000), top(tiers, 20000)
        f.rect(x, 98, 436, 250, PANEL, 12, LINE).rect(x, 98, 436, 5, c, 2)
        f.text(x + 24, 136, head, 18, c, 700)
        for j, (need, off) in enumerate(tiers):
            f.text(x + 24, 172 + j * 28, f"满 {need // 100} 减 {off // 100}", 17, INK)
        f.line(x + 24, 218, x + 412, 218)
        f.text(x + 24, 250, "按「减得最多」算（对的）", 16, MUTED).text(x + 412, 250, f"减 {right // 100}", 18, INK, 700, anchor="end")
        f.text(x + 24, 282, "按「门槛最高」算（错的）", 16, MUTED).text(x + 412, 282, f"减 {wrong // 100}", 18, INK if right == wrong else RED, 700, anchor="end")
        f.text(x + 24, 324, tail, 16, c, 600)
    f.save(OUT / "named.svg")


def draw_all():
    OUT.mkdir(parents=True, exist_ok=True)
    overview(), how(), made_up(), quiet(), mutants(), named()
    grid("debugging", "phase1", "第一期：系统化调试"), cost("debugging", "phase1-cost", "第一期花费：用上了就更贵")
    grid("delivery", "phase2", "第二期：写完和交付"), cost("delivery", "phase2-cost", "第二期花费：测试先行贵一倍多")


if __name__ == "__main__":
    draw_all()
    print(f"{len(list(OUT.glob('*.svg')))} 张图")
