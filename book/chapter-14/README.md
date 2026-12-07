# 第 14 章　分享课实践：智能体在哪里白白消耗了轮数？

原课 10 月 26 日 · [本讲课件与阅读](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/14-harness-optimization-sharing/README.md)

当讲分享 PDF 需要课程密码。本章使用我们自己的作业 3 对照记录组织一场诊断练习。目标是在调整提示或工具前，先找到一处能被测量的问题。

面对几十轮智能体日志，同伴想知道哪种改动最先让工具真正完成编辑。你要给他一张能向上追到原始轮次、向下接到最终评分的结果卡。

**动笔前**　在仓库根目录运行 `python3 book/practice/run.py start 14`，可以取到本章的第一份输入。

## 14.1 把无效循环从日志里挑出来

智能体读了 30 次文件，你会再给它十轮，还是先检查有没有任何一次修改成功？在[工具轨迹统计](../../coursework/assignments/03-mads-opt/results/openlibrary-trace-costs.json)中找 tools_only。32 次请求、30 次读取，首次成功编辑为空，停止原因是达到轮数上限。输入 218,854 词元，输出只有 1,447。现在问“模型懒得写代码”还太早：需要查它是否找到正确文件、是否发出了可解析的编辑、编辑工具是否执行。

拿 named_tool_choice 做第二次观察。仍然 32 次请求，仍无成功编辑。把“知道有哪些工具”和“能形成并执行编辑”画成两个独立节点，决定下一轮要在哪个节点加观测。一次没有补丁的运行已经能用来排除部分猜测。

直接从随书记录提取两列。观察哪一行真的产生过成功编辑，然后再回去猜造成差异的原因。

```python
import json
from pathlib import Path

path = Path("coursework/assignments/03-mads-opt/results/openlibrary-trace-costs.json")
for name, run in json.loads(path.read_text()).items():
    print(name, run["requests"], run["first_successful_edit_turn"])
```

三行分别是 `tools_only 32 None`、`named_tool_choice 32 None`、`structured_edit 50 4`。None 表示运行结束前没有成功编辑；把它当成第 0 轮，会错误地把两次未完成排成最快。

**动手**　从 OpenLibrary 的三条路径中圈出真正落盘的首次编辑。轮号缺失的方案单列，不要把缺失填成第 0 轮。

**延伸阅读**　[Datawhale《Hello-Agents》第 4.2.4 节](https://github.com/datawhalechina/hello-agents/blob/c52b39dc875ca67b973dfbb3ffa8b9b675654e77/docs/chapter4/第四章%20智能体经典范式构建.md#424-react-的特点局限性与调试技巧)讨论怎样从动作和观察调试 ReAct 循环。拿本章那条读取 30 次的轨迹练习，找出还需要记录什么，才能解释为什么始终没有成功编辑。

> 课程出处　[第 14 讲资料](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/14-harness-optimization-sharing/README.md) · 加密分享课的作业 3 公开替代实验

## 14.2 干预以后先看最近的可观察变化

同一记录里的 structured_edit 在第 4 轮首次成功编辑，至此输入累计 8,492 词元。它最终跑了 50 次请求。把“首次有效编辑提前”与“整题成功”分别写成两条可证伪的主张。前一条从工具结果可检查，后一条必须读宿主判分。

这几组总轮数不同，不能把最终用量差全部归因于结构化编辑。若只能再跑一次对照，把任务起点、预算和模型参数固定，记录首次编辑、最终补丁和保留行为三项。这样即便总分不变，也能看出干预在哪一步生效。

| 对照 | 首次成功编辑 | 总请求 | 可以直接支持的结论 |
| --- | ---: | ---: | --- |
| tools_only | 未出现 | 32 | 看到了读取，尚无成功编辑 |
| named_tool_choice | 未出现 | 32 | 指定工具选择仍未形成成功编辑 |
| structured_edit | 第 4 轮 | 50 | 在该条件下，编辑工具确实执行过 |

在“首次编辑”右边自己加一列“编辑是否正确”。上面三行的数据都不足以把第三行填成“正确”。需要查补丁改了哪段行为，并过独立评分。一个过程指标适合定位瓶颈，不能替代交付指标。

给同一份报告画两行，一行写“第一次成功编辑在第 4 轮”，一行写“这次编辑修复了用户问题”。第一行可在工具记录中打勾；第二行要到评分端去找证据。假设第 4 轮改的是注释，第一行照样成立。这就是把过程指标和最终行为分开检查的理由。

**卡住时**　一组方案的首次编辑轮号里有空值。先将无编辑者单列，再从余下各行选最早一轮；在同一行读取累计词元。两列各自取最小值，可能拼出并不存在的运行。

> 课程出处　[第 14 讲资料](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/14-harness-optimization-sharing/README.md) · 作业 3 的结构化编辑对照

## 14.3 给同学一张能复验的结果卡

请不看总结，读取[三份归档候选的判分](../../coursework/assignments/03-mads-opt/results/openlibrary-rollback-replay.json)，自己用 total 减 failed。结果按提交顺序为 4、0、4 项通过。第三份与第一份指纹一致，说明较好候选已恢复；三次整题仍均未通过。这里的调度器重放直接使用归档补丁，不包含三次新的推理。

用“做了什么改动、直接测到什么、还需要测什么”写三句话。检查别人能否只凭你给的指纹在结果文件里找到同一份候选。以此作为分享结束条件，比展示一长串工具日志更容易让听众复核。

**动手**　为演示卡写上“第 4 轮，累计 8492 个输入词元”，旁边留一格给最终评分。若全部缺失，卡片返回 None，并说明你会去查哪类工具记录。在根目录运行 `python3 book/practice/run.py check 14` 核对本章样本。

> 课程出处　[第 14 讲资料](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/14-harness-optimization-sharing/README.md) · 分享练习与调度器回放

### 章末练习　给一个优化主张找反例

“第一次成功编辑提前了，所以整题一定做得更好。”从随书轨迹挑一个能核对的过程量，再造一个让后半句话失效的情形。

**参考解答**　可核对 structured_edit 首次成功编辑在第 4 轮。它可能改到了无关位置，或通过目标后破坏了保留行为。还需独立评分及其对应候选，才能评价整题。
