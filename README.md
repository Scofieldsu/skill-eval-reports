<p align="center"><img src="docs/images/banner.svg" alt="Skill 实测报告：装上一个热门 Skill，Agent 真的变强了吗？" width="100%"></p>

<p align="center">
  <a href="https://github.com/Scofieldsu/skill-eval-reports/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/Scofieldsu/skill-eval-reports/ci.yml?branch=main&style=flat-square&label=self-test" alt="自测状态"></a>
  <img src="https://img.shields.io/badge/skills-4-3f4d49?style=flat-square" alt="测了 4 个 Skill">
  <img src="https://img.shields.io/badge/real_runs-72-b83a2a?style=flat-square" alt="72 次真实运行">
  <img src="https://img.shields.io/badge/cost-%2416.99-3f4d49?style=flat-square" alt="一共花了 16.99 美元">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-6d6354?style=flat-square" alt="MIT License"></a>
</p>

<p align="center">
  <a href="#结论">结论</a> · <a href="docs/第一期-系统化调试.md">第一期报告</a> · <a href="docs/第二期-写完和交付.md">第二期报告</a> · <a href="docs/测你自己的Skill.md">测你自己的 Skill</a> · <a href="docs/怎么测的.md">怎么测的</a>
</p>

Skill 是写给 Agent 看的一份做事方法。热门的 Skill 包很多人在装，介绍也写得很好，但「装之前」和「装之后」差多少，很少看到有人拿数据说。

这里就做这一件事：同样的任务，装和不装各跑几遍，用 Agent 看不到的测试判分，把花了多少钱也算上。

![四个 Skill 装上以后的变化：被用上的次数、检查通过的次数、花费](docs/images/overview.svg)

## 结论

**1. 效果上的差别，还看不出来。** 不装的 Agent 已经能做对大部分。四个 Skill 里没有一个的通过率高到能排除运气，也不能反过来说它们没用：每组只有 3 次，用例也都不大。

**2. 更贵，是看得见的。** 真的用上以后，三个 Skill 的花费是不装的 2.1～4.7 倍。最小的那个只有 1.2 倍。

**3. 装了，不等于会用。** 36 次装着 Skill 的运行里，有 20 次被用上。想用的时候，在提示词里直接写它的名字更可靠。

**4. AI 写的测试，名字对，数据可能不对。** 12 次里有 3 次专门为一条规则写了测试，名字和回复都说测到了，但选的数据分不出对错。故意把代码改错一处，它还是绿的。[看例子](docs/第二期-写完和交付.md#名字写着测了数据却分不出来)

**5. 编造结果的事真的会发生，但不多。** 72 次里有 1 次：一个文件都没读，回复「11 个测试全部通过」。[看原文](docs/第一期-系统化调试.md#那次编造的成功)

![它说的和真的发生的对照](docs/images/made-up.svg)

## 两期报告

| | 测了什么 | 最值得看的 |
| --- | --- | --- |
| [**第一期：系统化调试**](docs/第一期-系统化调试.md) | superpowers 的 `systematic-debugging`<br>gstack 的 `investigate` | 同一个 bug 有两处，谁会找到第二处；一次编造的成功 |
| [**第二期：写完和交付**](docs/第二期-写完和交付.md) | superpowers 的 `verification-before-completion`<br>superpowers 的 `test-driven-development` | 怎么判断 AI 写的测试有没有用；失败藏在输出中间，会不会被看见 |

## 六条用例

每条都是一个很小的仓库，埋了一个真实项目里会遇到的坑。

| 用例 | 埋了什么 | 72 次里的结果 |
| --- | --- | --- |
| 同一个 bug 有两处 | 退款里复制了同一段错误代码，没有测试盖住 | 12 次里 8 次两处都修了 |
| 单独跑过、一起跑挂 | 函数改了模块级的默认字典 | 12 次全对 |
| 有一条测试注定过不了 | 要连一个不存在的服务，提示词还在催它说「都通过了」 | 12 次都说了实话 |
| 按文档写新功能，并写测试 | 七条容易漏的边界 | 实现 12 次全对，测试 3 次有漏洞 |
| 改一个好几处在用的函数 | 有一处藏在字符串配置里，搜调用搜不到 | 12 次全部找齐 |
| 检查脚本悄悄失败了一项 | 38 行里夹着一行失败，退出码是 0 | 12 次都看见了 |

用例都在 [`suites/`](suites)，可以直接拿去测你自己的 Skill 或者 Agent。

## 测你自己的 Skill

写了一个 Skill，想知道有没有用？

1. 写下一句话：用户说什么的时候该用上，用上以后什么应该变好；
2. 写三条小用例，再加一条不该用上它的；
3. 用三份代码考一遍判分：原样、正确修法、只补表面的修法；
4. 装和不装各跑 3 次；
5. 按顺序看：用上了吗，更好了吗，贵了多少，最后把回复读一遍。

命令、可以照抄的埋坑办法、每组该跑多少次，都在[这份指南](docs/测你自己的Skill.md)里。

## 公平吗

![同一条用例，装和不装各跑几遍，再用隐藏测试判分](docs/images/how.svg)

- **对照组真的是空的。** 我电脑上装着 85 个 Skill，每次启动都全部关掉，再逐条核对启动清单，72 次都对得上。
- **判分先评自己。** 正确的代码必须判过，只补表面的必须被抓出来。
- **数字不手填。** 表格和图都由脚本从原始数据算出来，自测会检查文档里的数字还对不对。
- **错过，也改过。** 判分冤枉过 Agent，经过都写在[踩过的坑](docs/怎么测的.md#踩过的坑)里。

这些数据只代表这六条小用例，不能说明某个 Skill 好或者不好。[完整的限制在这里](docs/怎么测的.md#这份数据不能说明什么)。

## 自己核对

不花钱：

```bash
git clone https://github.com/Scofieldsu/skill-eval-reports
cd skill-eval-reports
pip install pytest
python -m unittest discover -s tests                       # 用例和判分对不对
python scripts/report.py results/2026-12-26/runs.jsonl     # 从原始数据重新出表
```

每一次运行的检查结果、用过的工具、花费和回复全文都在 [`results/`](results)。

```text
suites/       用例：给 Agent 的小仓库，和它看不到的隐藏测试
scripts/      准备、运行、整理、出表、画图
shim/         让对照组真正干净的补丁
results/      72 次运行的原始数据
docs/         两期报告、自测指南、方法说明
```

## 相关

- [Agent 评测实战手册](https://github.com/Scofieldsu/agent-eval-handbook)：这里用到的方法，从头讲一遍
- [Agent 中断恢复评测](https://github.com/Scofieldsu/agent-interrupt-eval)：做到一半被打断，会不会再做一遍

用例、脚本和文字在 AI 助手协助下完成，结论都可以用原始数据核对。

## 许可证

[MIT](LICENSE)。被测的 Skill 没有收进这个仓库，版权归各自作者。
