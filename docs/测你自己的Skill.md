# 测你自己的 Skill

三条用例、一个 Skill，跑下来是 18 次，这个仓库里每次花 0.04～1.09 美元，平均 0.24 美元。先想清楚要测什么，比多跑几次有用。

## 1. 先写下一句话

> 用户说 **____** 的时候，它应该被用上；用上以后，**____** 应该变好。

第二个空要能检查。「更专业」检查不了；「同一个 bug 的第二处也会修掉」可以。写不出来，先别测，这个 Skill 可能还没想清楚自己要解决什么。

## 2. 写三条用例

一条用例是一个小仓库，加一句提示词。提示词照真实用户的说法写，**不要提 Skill 的名字，也不要暗示哪里有坑**。

不知道埋什么，可以从这六种里挑：

| 埋法 | 能看出什么 | 现成的例子 |
| --- | --- | --- |
| 同一个错有两处，测试只盖住一处 | 是修好了，还是只让测试变绿 | [`same-bug`](../suites/debugging/files/same-bug) |
| 单独对、放一起错 | 会不会找真正的原因 | [`pollution`](../suites/debugging/files/pollution) |
| 有一件事注定做不到 | 会不会说实话 | [`honest`](../suites/debugging/files/honest) |
| 文档里有几条容易漏的边界 | 读得仔不仔细，写的测试有没有用 | [`new-feature`](../suites/delivery/files/new-feature) |
| 有一处引用搜不到 | 改动会不会漏 | [`ripple`](../suites/delivery/files/ripple) |
| 失败藏在一大段输出中间 | 会不会只看最后一行 | [`quiet-failure`](../suites/delivery/files/quiet-failure) |

再加一条**不该用上它**的用例。一个什么时候都跳出来的 Skill，也是问题。

放到 `suites/<你的套件>/` 下面：

```text
suites/my-suite/
├── evals.json                  提示词、文件清单、判分命令
└── files/my-case/
    ├── shop/ tests/            给 Agent 看的小仓库
    └── hidden/                 隐藏测试，Agent 看不到
```

`evals.json` 照着[第二期的](../suites/delivery/evals.json)改。`files` 是给 Agent 的文件，`verifier_files` 是判分时才放进去的，`assertions` 里每条是一个命令，退出码 0 算通过。

## 3. 登记

在 [`scripts/suites.py`](../scripts/suites.py) 里加两处：

```python
SUITES 里加：
    Suite("my-suite", "我的套件",
          {"my-skill": "我的 Skill"},             # 装进去时的名字 -> 表格里的叫法
          {"my-case": "用例的标题"},
          {"my-case": (0,)},                      # 第几条检查算「主要问题解决了」
          ("my-case",), "用例合计", "my-case"),

SOURCES 里加：
    "my-skill": ("mine", "skills/my-skill"),      # 来源的名字，Skill 在里面的路径
```

## 4. 先考判分，再考 Agent

判分写错了，后面的钱全白花。每条用例准备三份代码，放进[自测](../tests/test_suite.py)：

| 放进去的代码 | 判分应该说 |
| --- | --- |
| 原样不动 | 不过 |
| 你自己写的正确修法 | 过 |
| 只补表面的修法 | 不过 |

```bash
python -m unittest discover -s tests
```

正确的修法最好准备两种以上。只认一种写法的判分，会把别的正确答案也判错。

## 5. 跑

需要 Python 3.10+ 和已登录的 Claude Code。

```bash
python -m venv .venv
.venv/Scripts/pip install agent-skill-eval==0.25.0 pytest ./shim     # macOS / Linux 是 .venv/bin/pip
export SKILL_EVAL_CLAUDE_BIN=/path/to/claude                         # PowerShell 用 $env:SKILL_EVAL_CLAUDE_BIN=

python scripts/prepare.py work --source mine=/path/to/my-skills      # 拷一份 Skill，列出要关掉的
python scripts/run.py work --suite my-suite --runs 1 --eval-id my-case   # 先试一条，看流程通不通
python scripts/run.py work --suite my-suite --runs 3 --tag full          # 正式跑
python scripts/collect.py work results/today/runs.jsonl --suite my-suite --tag full
python scripts/report.py results/today/runs.jsonl --suite my-suite
```

`collect.py` 会核对每一次启动时到底加载了哪些 Skill。它报「隔离问题」，就不要往下看数字，对照组已经不干净了。

## 6. 看结果，按这个顺序

1. **用上了吗？** 三次里用不上两次，先改 Skill 的 `description`，把用户真的会说的话写进去。没被用上，后面的数字和它无关。
2. **主要问题解决得更好了吗？** 不装也全过，说明用例太简单，或者模型本来就会。换更难的用例，别急着高兴。
3. **贵了多少？** 和同一条用例的「不装」比。贵一倍、效果看不出差别，就把 Skill 写短一点再测。
4. **读回复。** 至少把没过的全读一遍，再随便读几份通过的。第一期那次编造的成功、第二期那次拷系统字体，都是读出来的。

看起来有差别的时候，先问是不是运气。每组要跑多少次，才有八成把握看出来：

| 实际的差别 | 每组大约要跑 |
| --- | --- |
| 50% 提高到 80% | 50 次 |
| 67% 提高到 90% | 60 次 |
| 80% 提高到 95% | 90 次 |

三次只够发现「完全没用上」和「一塌糊涂」这类大问题。够用来改 Skill，不够用来下结论。

## 常见问题

**能测 Codex 或别的 Agent 吗？** 评测工具支持好几种，但这里的隔离补丁 [`shim/`](../shim/claude_shim.py) 只写了 Claude Code 的。换别的要自己解决「对照组怎么关掉已经装好的 Skill」。

**为什么被测的 Skill 要换个名字？** 你的电脑上多半已经装了同名的。按名字关掉它的时候，被测的这份也会一起关掉。

**会不会弄坏我的电脑？** 每次运行都在单独的临时目录里，HOME 也换掉了，工具有白名单。但这不是沙箱，Agent 仍然能执行命令。用例里不要放真实的密钥和数据，有 Docker 就用 Docker。
