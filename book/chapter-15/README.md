# 第 15 章　反馈课实践：失败的分数能告诉我们多少？

原课 10 月 28 日 · [本讲课件与阅读](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/15-assignment-3-feedback/README.md)

本讲的正式反馈材料加密，本章用可查的作业 3 结果学习如何回应一份评分报告。读者将在不更改评分规则的情况下，区分环境、候选和评分过程的问题。

一个补丁退步后又回到原分数。你要决定是否真的恢复了原版本，留下候选号、通过数和可核验的文件指纹。

**动笔前**　在仓库根目录运行 `python3 book/practice/run.py start 15`，可以取到本章的第一份输入。

## 15.1 先辨认报告中的分母

在[公开五题批次](../../coursework/assignments/03-mads-opt/results/public-five-dispatcher.json)中，0/5 的单位是完整任务。它与“所有测试用例都失败”并不等价。找一题的 evaluations，看它是否提交候选、候选多少字节、测试总项数是多少。把单题结果重新写成“整题通过与否；已通过哪些行为”。

假设同样是 0 分，甲题没有生成补丁，乙题生成了补丁但编译失败，丙题只差一条断言。对甲先查生成和交卷入口，对乙先看编译输出，对丙才直接读失败断言。三种记录混成同一个零，下一轮很容易把时间花在错误的位置。

做一个只改标题的练习。把「五题全部没有进展」改为「按完整任务计，公开五题批次通过 0/5」。前一句还声称所有中间行为都没有改善；要作这种判断，就得逐题拿出测试和基线做比较。

**动手**　固定评分分母，用 total 减 failed 得到每轮通过数。分数持平时保留较早候选，方便复核首次出现的补丁。

> 课程出处　[第 15 讲资料](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/15-assignment-3-feedback/README.md) · 加密反馈课的公开替代材料

## 15.2 加了提示以后，名字该怎么写？

在[Element 实验](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/03-mads-opt/element-lab/README.md)里，自主运行与人工指出相关代码路径后的候选有不同实验条件。后者的候选曾从 52/61 提高到 61/61。写下提示增加了哪一类信息，再比较变化发生在定位、编辑还是验证阶段。若把已知相关文件名移走，能否在同样预算内再次找到它？这是另一个需要单测的问题。

请把“系统能独立解决此题”改写为现有证据能支持的版本。一种答案是“给定相关路径之后，这一份候选通过了该组 61 项检查”。下一轮在未提供路径时测试定位策略，才知道这条经验能否迁移。

向下一位复验者交付两张相同的任务卡，一张只写症状，另一张再给出相关文件路径。若两张卡只保存最终分数，事后无法知道第二张得到了人工帮助。把「额外输入」也当成需要记录的实验条件，复核时就能区分定位能力和给定位置后的修复能力。

**动手**　给干预过的候选另写来源说明。先截在退步轮：当前最佳仍是旧候选，最后一轮的文件指纹已不同。

> 课程出处　[第 15 讲资料](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/15-assignment-3-feedback/README.md) · 作业 3 的 Element Web 独立复核

## 15.3 决定下一轮继续、回退还是停下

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

**卡住时**　把成绩表截到退步轮，先写最佳候选，再写当前候选。补回恢复轮时，逐字比对两者的完整指纹；若相同得分总被判成恢复成功，试用分数相同、指纹不同的一行反查。

在根目录运行 `python3 book/practice/run.py check 15` 核对本章样本。

**延伸阅读**　[Datawhale《Vibe Vibe》第 11.1 节〈回滚〉](https://github.com/datawhalechina/vibe-vibe/blob/f2e121d9b6c689c0e682921df60d73e279c5e316/docs/Advanced/11-git-collaboration/01-why-git.md#回滚无限的-ctrlz)说明怎样找回旧版本。对本章的 A、B、A 三次评分，除了分数，哪个字段能证明第三次用回了第一份候选？

> 课程出处　[第 15 讲资料](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/15-assignment-3-feedback/README.md) · 作业 3 原版判分

### 章末练习　给两次评分起准确的名字

甲只有题面；乙多得到一个相关文件路径。乙的测试分数较高。拟一条可以公开报告的结论，再写出检验“系统会自己定位”所需的下一次实验。

**参考解答**　报告中写明乙获得路径提示，分数属于给定该提示后的候选。下一次在无路径提示、其余条件相同的情况下重跑并记录首次定位，才能检验自主定位。
