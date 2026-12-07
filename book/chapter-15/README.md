# 第 15 章　反馈课实践：失败的分数能告诉我们多少？

原课 10 月 28 日 · [本讲课件与阅读](../../coursework/lectures/15-assignment-3-feedback/README.md)

本讲的正式反馈材料加密，本章用可查的作业 3 结果学习如何回应一份评分报告。读者将在不更改评分规则的情况下，区分环境、候选和评分过程的问题。

## 15.1 先辨认报告中的分母

对照[第 15 讲资料](../../coursework/lectures/15-assignment-3-feedback/README.md) · 加密反馈课的公开替代材料。

在[公开五题批次](../../coursework/assignments/03-mads-opt/results/public-five-dispatcher.json)中，0/5 的单位是完整任务。它与“所有测试用例都失败”并不等价。找一题的 evaluations，看它是否提交候选、候选多少字节、测试总项数是多少。把单题结果重新写成“整题通过与否；已通过哪些行为”。

假设同样是 0 分，甲题没有生成补丁，乙题生成了补丁但编译失败，丙题只差一条断言。对甲先查生成和交卷入口，对乙先看编译输出，对丙才直接读失败断言。三种记录混成同一个零，下一轮很容易把时间花在错误的位置。

## 15.2 加了提示以后，名字该怎么写？

对照[第 15 讲资料](../../coursework/lectures/15-assignment-3-feedback/README.md) · 作业 3 的 Element Web 独立复核。

在[Element 实验](../../coursework/assignments/03-mads-opt/element-lab/README.md)里，自主运行与人工指出相关代码路径后的候选有不同实验条件。后者的候选曾从 52/61 提高到 61/61。写下提示增加了哪一类信息，再比较变化发生在定位、编辑还是验证阶段。若把已知相关文件名移走，能否在同样预算内再次找到它？这是另一个需要单测的问题。

请把“系统能独立解决此题”改写为现有证据能支持的版本。一种答案是“给定相关路径之后，这一份候选通过了该组 61 项检查”。下一轮在未提供路径时测试定位策略，才知道这条经验能否迁移。

## 15.3 决定下一轮继续、回退还是停下

对照[第 15 讲资料](../../coursework/lectures/15-assignment-3-feedback/README.md) · 作业 3 原版判分。

给自己一个固定预算：可以再花一次运行，但不能改宿主测试。先将现有最佳候选保存成可重新应用的补丁，再改一个条件，并把结果与最佳候选对照。回退后也要重测，因为工作目录可能夹带了上一次尝试留下的文件。

在[回放记录](../../coursework/assignments/03-mads-opt/results/openlibrary-rollback-replay.json)中比较 final 的字节数、指纹与第 0 次的值。先验证文件相同，再看通过数是否恢复。若这次评分所需镜像不可用，把它标为未完成，并保留候选及错误记录；没有执行的用例无法区分两种补丁优劣。

```python
import json
from pathlib import Path

p = Path("coursework/assignments/03-mads-opt/results/openlibrary-rollback-replay.json")
report = json.loads(p.read_text())
for row in report["evaluations"]:
    print(row["attempt"], row["total"] - row["failed"], row["sha256"][:8])
```

只读最后一列，会看见 A、B、A 这样的身份变化；只读中间一列，会看见 4、0、4。把两列合起来，才有“恢复旧候选后重新取得相同分数”的证据。真实运行中，分数相同的两份补丁也可能完全不同。
