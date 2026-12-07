# 第 21 章　分享课实践：怎样展示一台推理引擎？

原课 11 月 18 日 · [本讲课件与阅读](../../coursework/lectures/21-serving-engine-showcase/README.md)

正式学生分享 PDF 需要课程密码。下面用我们自己保存的单卡记录准备一次可复验的展示，从“服务确实返回结果”逐步走到“在这些条件下表现怎样”。

## 21.1 先证明请求走到了哪台服务

对照[第 21 讲资料](../../coursework/lectures/21-serving-engine-showcase/README.md) · 作业 4 原生 SGLang 单卡实验。

在[原生 SGLang 记录](../../coursework/assignments/04-mads-serve/results/sglang-native-3090.json)中找版本、模型、计算精度、上下文上限，再找一条完整的算术请求。17×23＝391 可以手工验证。看到端口监听只证明进程启动，看见带用量和时延的正确答案才说明一次端到端请求跑通。

制作一张实验卡：硬件、模型权重、引擎、服务参数、测量入口。将原生 SGLang 的 4B 实验与 27B 模型的课程批次分开填写。若一张表把前者的引擎名和后者的分数拼在同一行，就暗示运行过实际不存在的组合。

## 21.2 给观众一组可以重新计算的数

对照[第 21 讲资料](../../coursework/lectures/21-serving-engine-showcase/README.md) · 单卡并发对照。

展示[四请求微基准](../../coursework/assignments/04-mads-serve/results/engine-profiles-3090.json)时，先隐藏 aggregate_output_tokens_s。给观众看输出 1,047 词元、双槽双客户端墙钟 15.361 秒，让他算出约 68.16。再请他看正确请求数是 4/4，确认两边处理了同一批输入。

变式：如果候选把每个答案截短一半，总用时也会下降。想证明引擎更快，除了时间还需检查输入、输出长度、停止条件和正确性。若关注用户体验，再报告首个可见输出时间，并写明能否从原始观测估计尾部延迟。四个样本给出的尾部统计会很不稳定。

做一个观众可以现场更改的计算。把下面代码里的 workers 从 2 改成 1，在打开结果前先预测双槽还能不能产生同等程度的提速。

```python
import json
from pathlib import Path

p = Path("coursework/assignments/04-mads-serve/results/engine-profiles-3090.json")
workers = 2
for config in json.loads(p.read_text())["study"]["conditions"][:2]:
    row = next(x for x in config["measurements"] if x["workers"] == workers)
    print(config["profile"], round(row["completion_tokens"] / row["wall_s"], 2))
```

双客户端对应 41.46 和 68.16；单客户端对应约 41.80 和 41.62。第二个槽只有在负载能利用它时才表现出优势。把两组数都摆出来，比只报最快的一行更有说服力。

## 21.3 留下可以被推翻的性能结论

对照[第 21 讲资料](../../coursework/lectures/21-serving-engine-showcase/README.md) · 作业 4 的整题对照。

从[二十题的成对汇总](../../coursework/assignments/04-mads-serve/results/public-20-draft-comparison.json)挑一条同题记录。写清配置、任务标识、双方通过与否、各自用时。再读 tasks_faster 与 lost：候选在 16 题上更快，同时丢了基线原先能通过的两题。报告整批变化时要能追溯到这些单题。

给听众一个复验动作：固定两套输入，只改变解码配置，再运行同题并记录第一次工具选择和补丁指纹。如果轨迹开始分叉，可以缩小复盘范围；新的一次运行也可能不同。不要把一次实测中的关联写成有关全部模型或全部 GPU 的承诺。
