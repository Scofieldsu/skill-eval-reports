"""画图用的小工具：拼 SVG，不依赖任何库。每张图自带纸色底，浅色和深色页面上都能看。"""
from html import escape
from pathlib import Path

PAPER, PANEL, INK, MUTED, LINE = "#fbf6ea", "#fffdf8", "#2b2722", "#6d6354", "#ddd0b6"
RED, TEAL, SAGE, GOLD, SOFT = "#b83a2a", "#3f4d49", "#a9ae9c", "#c2a15c", "#f1e7d3"
SANS = "-apple-system,'PingFang SC','HarmonyOS Sans SC','Microsoft YaHei','Noto Sans CJK SC','Segoe UI',sans-serif"
MONO = "'Cascadia Mono','SF Mono',Menlo,Consolas,'Noto Sans Mono CJK SC','Microsoft YaHei',monospace"
SERIF = "Georgia,'Songti SC','Noto Serif CJK SC',serif"


class Fig:
    def __init__(self, w, h, title="", sub="", alt=""):
        self.w, self.h, self.alt, self.out = w, h, alt or title, []
        self.rect(0.5, 0.5, w - 1, h - 1, PAPER, 16, LINE)
        if title:
            self.text(32, 46, title, 23, weight=700)
        if sub:
            self.text(32, 74, sub, 16, MUTED)

    def add(self, s):
        self.out.append(s)
        return self

    def rect(self, x, y, w, h, fill=PANEL, r=8, stroke=None, sw=1, dash=None, op=1):
        extra = (f' stroke="{stroke}" stroke-width="{sw}"' if stroke else "") + (f' stroke-dasharray="{dash}"' if dash else "") + (f' opacity="{op}"' if op != 1 else "")
        return self.add(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r}" fill="{fill}"{extra}/>')

    def circle(self, x, y, r, fill=INK, stroke=None, sw=2):
        return self.add(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{fill}"' + (f' stroke="{stroke}" stroke-width="{sw}"' if stroke else "") + "/>")

    def line(self, x1, y1, x2, y2, stroke=LINE, sw=1.5, dash=None):
        return self.add(f'<path d="M{x1:g} {y1:g}L{x2:g} {y2:g}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")

    def path(self, d, stroke=INK, sw=2, fill="none", dash=None):
        return self.add(f'<path d="{d}" stroke="{stroke}" stroke-width="{sw}" fill="{fill}" stroke-linecap="round" stroke-linejoin="round"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")

    def text(self, x, y, s, size=17, fill=INK, weight=400, anchor="start", font=SANS):
        return self.add(f'<text x="{x:g}" y="{y:g}" font-family="{font}" font-size="{size}" fill="{fill}"' + (f' font-weight="{weight}"' if weight != 400 else "") + (f' text-anchor="{anchor}"' if anchor != "start" else "") + f">{escape(str(s))}</text>")

    def arrow(self, x1, y1, x2, y2, stroke=MUTED, sw=2, dash=None):
        """横的或竖的箭头。"""
        self.line(x1, y1, x2, y2, stroke, sw, dash)
        a = 7
        if x1 == x2:
            s = 1 if y2 > y1 else -1
            return self.path(f"M{x2 - a} {y2 - a * s}L{x2} {y2}L{x2 + a} {y2 - a * s}", stroke, sw)
        s = 1 if x2 > x1 else -1
        return self.path(f"M{x2 - a * s} {y2 - a}L{x2} {y2}L{x2 - a * s} {y2 + a}", stroke, sw)

    def box(self, x, y, w, h, title, lines=(), tone=INK, fill=PANEL):
        """一张小卡片：左边一条色带，标题，几行说明。"""
        self.rect(x, y, w, h, fill, 10, LINE)
        self.rect(x, y + 12, 4, h - 24, tone, 2)
        self.text(x + 20, y + 32, title, 18, weight=700)
        for i, s in enumerate(lines):
            self.text(x + 20, y + 58 + i * 24, s, 15.5, MUTED)
        return self

    def tick(self, x, y, ok, r=11):
        self.circle(x, y, r, TEAL if ok else RED)
        k = r * 0.42
        return self.path(f"M{x - k * 1.1:g} {y + k * .1:g}l{k * .8:g} {k * .8:g} {k * 1.4:g} {-k * 1.6:g}" if ok else f"M{x - k:g} {y - k:g}l{2 * k:g} {2 * k:g}M{x + k:g} {y - k:g}l{-2 * k:g} {2 * k:g}", PANEL, 2.2)

    def save(self, path):
        body = "\n".join(self.out)
        Path(path).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" aria-label="{escape(self.alt)}" fill="none">\n{body}\n</svg>\n', "utf-8", newline="\n")