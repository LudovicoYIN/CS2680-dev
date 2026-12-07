# 第 8 章　给智能体打分：先定义怎样才算修好

原课 9 月 30 日 · [本讲课件与阅读](../../coursework/lectures/08-agent-evaluation/README.md)

模型解释得很流畅，补丁也成功应用，是否应该计为解题成功？本章亲手给同一份代码算两种分数，再看为什么评测时需要隔离环境和测试。

一次修复让原来的失败测试变绿了，能交付吗？你会用真实的 Ansible 成绩写一个验收判据，同时检查旧功能和新修复。

**动笔前**　在仓库根目录运行 `python3 book/practice/run.py start 08`，可以取到本章的第一份输入。

## 8.1 把题面写成可检验的行为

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

**动手**　在 Ansible 记录里把“原来坏的行为修好了”和“原来好的行为保住了”分别对应到 fail_to_pass 与 pass_to_pass。

> 课程出处　[中文课件 · 第 5 页](../../doc/zh-doc/slides/7_agent_design_4.html#page=5) · [原课 PDF 第 5–11 页](https://cs2680.seas.harvard.edu/slides/7_agent_design_4.pdf#page=5)

## 8.2 选基准前先看评分单位

有的基准看工具名和参数，有的检查网页或文件最终状态，有的在干净代码库里应用补丁后运行测试。一次工具调用正确，不代表整个用户任务完成；整题失败，也可能已经修复了多数目标行为。选评价单位时，应先回答读者最终要依赖什么。

打开[五题自主批次](../../coursework/assignments/03-mads-opt/results/public-five-dispatcher.json)，再看[单题三次评分](../../coursework/assignments/03-mads-opt/results/openlibrary-rollback-replay.json)。前者可回答“自主完成过几题”；后者可以解释一次尝试从 4/8 退到 0/8。把后者的部分通过写成整题通过，会改变分母。报告成绩时写清任务数、测试项数、是否有人工定位。

自己给两个候选排名：甲在两题上各通过 9/10 条测试；乙在第一题通过 10/10，在第二题通过 0/10。按用例数甲以 18 比 10 领先，按完整交付数乙以 1 比 0 领先。给用户发布前要先定评分单位，否则同一张表可以选出两个冠军。

**动手**　先独立判断两组，再把结论合起来。把同一判据用于 baseline 和 agent，写下为什么两行结果不同。

**延伸阅读**　[Datawhale《Hello-Agents》第 12.2.1 节](https://github.com/datawhalechina/hello-agents/blob/c52b39dc875ca67b973dfbb3ffa8b9b675654e77/docs/chapter12/第十二章%20智能体性能评估.md#1221-bfcl-基准介绍)介绍工具调用基准 BFCL。把“调用的函数和参数正确”与“补丁通过仓库测试”分别写成验收条件，看看两种成绩各能说明什么。

> 课程出处　[中文课件 · 第 12 页](../../doc/zh-doc/slides/7_agent_design_4.html#page=12) · [原课 PDF 第 12–24 页](https://cs2680.seas.harvard.edu/slides/7_agent_design_4.pdf#page=12)

## 8.3 给评测器做一次反向检查

把待测项目想象成考场。模型若能提前读取上游修复或隐藏检查，得分会混入答案泄漏。把修复前的源码提供给智能体，在另一个干净容器里挂入检查与候选，能把生成过程和评分过程分开。另外，评分器自身也可能装错环境，因此需要先复验“原版失败、参考修复通过”。

按[四道自建题验证步骤](../../coursework/assignments/02-mads-loop/mytest/README.md)选零容量回看。写下预期：第一次查看不能吞掉元素，随后迭代仍能读到它。再改变输入，把第一个元素换成 None。已有记录里一个通过 4/4 的候选在这个变式上出错了。这个反例告诉你测试集覆盖到哪儿，也给下一轮评测增加了一个可重复的问题。

把零容量回看的小测写成可手工执行的顺序。准备数据 [None, 7]，先看一眼，随后连续取出两个元素。期望的两次取出仍是 None、7。若实现把 None 同时用作“没有缓存”标记，第一眼可能看对，下一步却漏掉第一个元素。多查一步状态，就能发现只核对返回文本时漏过的问题。

**卡住时**　把目标组写成 0/0，保留组写成 1/1。若仍判断通过，把“有没有执行测试”和“执行的是否全通过”分两列填写。然后只让保留组错一项，观察哪列应翻转。

在根目录运行 `python3 book/practice/run.py check 08` 核对本章样本。

> 课程出处　[中文课件 · 第 25 页](../../doc/zh-doc/slides/7_agent_design_4.html#page=25) · [原课 PDF 第 25–34 页](https://cs2680.seas.harvard.edu/slides/7_agent_design_4.pdf#page=25)

### 章末练习　一份成绩单，两种结论

某候选把四项目标从 0/4 提到 4/4，旧功能却从 171/171 降到 170/171。给研究周报和准备合入代码的人各写一句结论。

**参考解答**　周报可写“四项目标均获修复，出现一项回归”。按目标和保留检查必须全过的门槛，合入结论是“暂缓”。两句话可以引用同一份结果，评价单位不同。
