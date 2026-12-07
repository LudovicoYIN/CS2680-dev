# 第 10 章　用任务账本定位成本和延迟

原课 10 月 7 日 · [本讲课件与阅读](../../coursework/lectures/10-agent-cost-and-performance/README.md)

一次模型请求便宜，不等于完成整个任务便宜。先把会话拆为步骤，再给等待时间和成功率找合适的分母。

两个方案各跑完同一批任务，其中一个更早结束。你要给成本表补上分母，判断“早结束”对每次请求和每道成功题分别意味着什么。

**动笔前**　在仓库根目录运行 `python3 book/practice/run.py start 10`，可以取到本章的第一份输入。

## 10.1 钱花在哪些重复输入上？

假设三次请求各增加 100 个新输入词元，框架每次都带上之前的输入。忽略输出、系统指令与缓存，服务看到的输入合计是 100＋200＋300＝600 个词元。看最后一条请求的长度只能得到 300。历史越长，每一步重送的内容越值得检查。

用[同批任务对照](../../coursework/assignments/04-mads-serve/results/public-20-draft-comparison.json)里的基线数据动手算：5,607,086 个输入词元分布在 865 次请求中，平均约 6,482 个。平均值不能区分固定前缀和新题面；若要估算实际账单，还要知道缓存命中、不同词元的价格和计费方式。本地 3090 的用电成本则需要功率和持续时间。

```python
import json
from pathlib import Path

p = Path("coursework/assignments/04-mads-serve/results/public-20-draft-comparison.json")
for name in ("baseline", "candidate"):
    run = json.loads(p.read_text())[name]
    print(name, round(run["input_tokens"] / run["requests"]),
          round(run["wall_seconds"] / run["solved"]))
```

两列分别是每请求平均输入词元、每份成功修复分摊的墙钟秒数。不要再把二者相除去推断模型生成速度：其中一个分母是请求，另一个是成功任务。

**动手**　从 public-20 对照记录中找到 input_tokens 和 requests，先估算每次请求读入多少词元，再对照计算值。所有练习输入的请求数均为正。

**延伸阅读**　[Datawhale《DIY-LLM》第 10 章第 3.4 节](https://github.com/datawhalechina/diy-llm/blob/f329bf96ab359eec3445a03909a826baeab301da/docs/zh/chapter10/chapter10_推理.md#34-提示词压缩)讲解提示词压缩。如果要减少本节反复发送的历史，先圈出必须保留的工具返回，再算三次请求各少传多少词元。

> 课程出处　[中文课件 · 第 6 页](../../doc/zh-doc/slides/8_agent_design_5.html#page=6) · [原课 PDF 第 6–25 页](https://cs2680.seas.harvard.edu/slides/8_agent_design_5.pdf#page=6)

## 10.2 哪一步真的在关键路径上？

示例任务先用 2 秒定位文件，再同时运行耗时 5 秒和 8 秒的两组只读检查，最后用 1 秒汇总。并行资源足够时总时间为 2＋8＋1＝11 秒。把 5 秒那组优化到 2 秒，对这次任务的完工时间没有影响。若改为串行执行，两组都会出现在关键路径上。

画出依赖箭头，再给每个节点附上资源需求。两组检查若争用同一张已饱和的 GPU，纸上的并行不一定实际发生。要判断是排队还是计算慢，至少记录排队时间、开始时间、返回时间。一次“总共 11 秒”的汇总无法提供这些边界。

**卡住时**　如果两列单位说不清，用笔将 input_tokens 连到 requests，将整批 wall_seconds 连到 solved。第二列表示整批开销分摊到成功题上，不能据此推断某道成功题实际运行了多少秒。

> 课程出处　[中文课件 · 第 28 页](../../doc/zh-doc/slides/8_agent_design_5.html#page=28) · [原课 PDF 第 28–34 页](https://cs2680.seas.harvard.edu/slides/8_agent_design_5.pdf#page=28)

## 10.3 两个更快的方案该选哪个？

实测基线用 6,731.678 秒修好 7 题，候选用 4,650.556 秒修好 5 题。按整批墙钟时间，后者快了约 1.45 倍；按每份成功修复分摊整批时间，约为 962 秒与 930 秒。两种口径都忽略了具体漏掉了哪两题，业务价值不同会改变选择。[逐题配对记录](../../coursework/assignments/04-mads-serve/results/public-20-draft-comparison.json)

若目标是两小时内尽量多修好同一批题，先从两个已观测结果中选择，再列出可能改变选择的证据。例如允许把节余时间用于重试时，需要测重试的成功率和成本。单批结果不能替未来重试预先记分。给下一次实验固定输入、起点和预算，只改一个运行条件。

先给自己定一个明确时限再选。如果只有 80 分钟，4,650.556 秒约为 77.5 分钟，6,731.678 秒约为 112.2 分钟。现有记录中只有候选在这次运行中赶上了截止时间；基线在第 80 分钟已经修好几题，则要另看各题完成时间。换一个期限，所需证据也会改变。

**动手**　比较基线与候选两行，再加一行“跑完但零题通过”。最后一行仍能报告每次请求的输入量，每成功题用时填 None，不能填 0 秒。在根目录运行 `python3 book/practice/run.py check 10` 核对本章样本。

> 课程出处　[中文课件 · 第 25 页](../../doc/zh-doc/slides/8_agent_design_5.html#page=25) · [原课 PDF 第 25–38 页](https://cs2680.seas.harvard.edu/slides/8_agent_design_5.pdf#page=25)

### 章末练习　最低延迟与最多成功数

某批任务方案甲用 100 秒通过 4 题，乙用 80 秒通过 3 题。分别计算整批用时和每个成功任务分摊的秒数。若要求至少交付 4 题，该选哪个？

**参考解答**　乙整批少用 20 秒。甲每份成功分摊 25 秒，乙约 26.67 秒；在给定的成功数门槛下甲达标。若要加入重试，还要另测它的时间和效果。
