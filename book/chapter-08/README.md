# 第 8 章　给智能体打分：先定义怎样才算修好

原课 9 月 30 日 · [本讲课件与阅读](../../coursework/lectures/08-agent-evaluation/README.md)

模型解释得很流畅，补丁也成功应用，是否应该计为解题成功？本章亲手给同一份代码算两种分数，再看为什么评测时需要隔离环境和测试。

## 8.1 把题面写成可检验的行为

对照[原课 PDF 第 5–11 页](https://cs2680.seas.harvard.edu/slides/7_agent_design_4.pdf#page=5)。

看课件里基准如何把一次运行变成分数。先用一句可检验的话补完「只要候选做到了……，就判通过」，再打开下面的测试结果。

一份修复有两个责任：让原先错误的行为变对，并保持已经正确的行为。先运行原版建立基线，再在相同起点应用候选，重跑相同的检查。如果原版已经通过某项目标检查，就无法用它证明这一处是这次修复带来的提升。

看[Ansible 单题记录](../../coursework/assignments/02-mads-loop/results/ansible-tests.json)。四项新增目标在原版通过 0 项，171 项保留检查全过；模型候选分别为 4/4 和 171/171。请写出整题通过判据，再试算一个假设候选：目标 4/4、保留 170/171。用例通过率很高，但它引入了一个回归，按两组都全过的标准整题失败。

```python
import json
from pathlib import Path

p = Path("coursework/assignments/02-mads-loop/results/ansible-tests.json")
for name, groups in json.loads(p.read_text())["conditions"].items():
    passed = all(g["passed"] == g["total"] for g in groups.values())
    print(name, passed)
```

预期输出 baseline False、agent True。把独立的回归检查全部通过设为交付门槛还有一个好处：171 项通过不能掩盖 4 项新行为全错，反过来也一样。

## 8.2 选基准前先看评分单位

对照[原课 PDF 第 12–24 页](https://cs2680.seas.harvard.edu/slides/7_agent_design_4.pdf#page=12)。

课件并列了 GAIA 和需要多轮交互的 τ-bench。各挑一个例子，判断评分对象是最终答案、交互后的状态，还是两者兼有。这个选择会改变你要保存的证据。

有的基准看工具名和参数，有的检查网页或文件最终状态，有的在干净代码库里应用补丁后运行测试。一次工具调用正确，不代表整个用户任务完成；整题失败，也可能已经修复了多数目标行为。选评价单位时，应先回答读者最终要依赖什么。

打开[五题自主批次](../../coursework/assignments/03-mads-opt/results/public-five-dispatcher.json)，再看[单题三次评分](../../coursework/assignments/03-mads-opt/results/openlibrary-rollback-replay.json)。前者可回答“自主完成过几题”；后者可以解释一次尝试从 4/8 退到 0/8。把后者的部分通过写成整题通过，会改变分母。报告成绩时写清任务数、测试项数、是否有人工定位。

## 8.3 给评测器做一次反向检查

对照[原课 PDF 第 25–34 页](https://cs2680.seas.harvard.edu/slides/7_agent_design_4.pdf#page=25)。

看课件关于数据泄漏和评估难点的几页。想一个表面答案正确、实际行为却不符合要求的例子，用它反过来测试评测器。

把待测项目想象成考场。模型若能提前读取上游修复或隐藏检查，得分会混入答案泄漏。把修复前的源码提供给智能体，在另一个干净容器里挂入检查与候选，能把生成过程和评分过程分开。另外，评分器自身也可能装错环境，因此需要先复验“原版失败、参考修复通过”。

按[四道自建题验证步骤](../../coursework/assignments/02-mads-loop/mytest/README.md)选零容量回看。写下预期：第一次查看不能吞掉元素，随后迭代仍能读到它。再改变输入，把第一个元素换成 None。已有记录里一个通过 4/4 的候选在这个变式上出错了。这个反例告诉你测试集覆盖到哪儿，也给下一轮评测增加了一个可重复的问题。
