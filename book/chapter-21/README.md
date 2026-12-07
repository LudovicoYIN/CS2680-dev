# 第 21 章　分享课实践：怎样展示一台推理引擎？

原课 11 月 18 日 · [本讲课件与阅读](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/21-serving-engine-showcase/README.md)

正式学生分享 PDF 需要课程密码。下面用我们自己保存的单卡记录准备一次可复验的展示，从“服务确实返回结果”逐步走到“在这些条件下表现怎样”。

有人拿一张柱状图说“双槽让服务快了六成”。你要替听众复算这个数字，再切换到单客户端，决定演示标题里必须加上什么条件。

**动笔前**　在仓库根目录运行 `python3 book/practice/run.py start 21`，可以取到本章的第一份输入。

## 21.1 先证明请求走到了哪台服务

在[原生 SGLang 记录](../../coursework/assignments/04-mads-serve/results/sglang-native-3090.json)中找版本、模型、计算精度、上下文上限，再找一条完整的算术请求。17×23＝391 可以手工验证。看到端口监听只证明进程启动，看见带用量和时延的正确答案才说明一次端到端请求跑通。

制作一张实验卡：硬件、模型权重、引擎、服务参数、测量入口。将原生 SGLang 的 4B 实验与 27B 模型的课程批次分开填写。若一张表把前者的引擎名和后者的分数拼在同一行，就暗示运行过实际不存在的组合。

用代码核对一次服务的身份。模型目录、服务声明和真实返回一起保存在同一份记录里。

```python
import json
from pathlib import Path

p = Path("coursework/assignments/04-mads-serve/results/sglang-native-3090.json")
run = json.loads(p.read_text())
first = run["requests"][0]
print(run["sglang_version"], run["advertised_model"])
print(first["expected"], first["answer"], first["correct"])
```

屏幕应显示 `0.5.20 Qwen3.5-4B` 和 `391 391 True`。如果只复制第二行，别人能核对算术，却无法确认该结果来自哪套服务。

**动手**　给每条观测保留服务配置和客户端数量。打开引擎记录确认它们来自哪次实验，避免将配置名 parallel2 误读为发出了两条请求。

> 课程出处　[第 21 讲资料](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/21-serving-engine-showcase/README.md) · 作业 4 原生 SGLang 单卡实验

<a id="section-2"></a>

## 21.2 给观众一组可以重新计算的数

**给演示标题补一个条件。** 先给你一张没写结论的实验表。每行都处理了四个请求，均为 4/4 正确，整批生成 1,047 个词元。试着回答“双槽让服务快了百分之几”，再请同伴只改变客户端数量。网页版可以直接填数；纸上用同一行的两次墙钟观测计算。

| 客户端数 | 单槽（秒） | 双槽（秒） |
| --- | --- | --- |
| 2 | 25.256 | 15.361 |
| 1 | 25.050 | 25.154 |

<!-- reading-experiment -->

如果两位读者得出约 39% 和 64%，先让他们写明算的是哪种变化。两个客户端下，整批墙钟时间缩短约 39%，单位时间完成的输出词元增加约 64.4%。二者用的是同一组数据。切回一个客户端，吞吐约变化 −0.4%；单次观测不足以判断这点差异会不会重复出现。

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

![单客户端的两根柱约为 42 词元每秒，双客户端时双槽从约 41 提高到 68。](assets/throughput.png)

图中每根柱都来自上面的四请求记录。先同组比较两根柱，你比较的是槽数；再沿同一种颜色横向比较，你改变的是客户端数。

**卡住时**　若得到约 15，检查是否把整批墙钟秒数直接写成了速率。把两个配置各自的输出词元除以各自的墙钟秒数，再比较两个商。每行旁边保留正确数和客户端数，避免跨负载配对。

**延伸阅读**　[Datawhale《Zero-to-SGLang》〈Benchmark 入门〉第 3.1 节](https://github.com/datawhalechina/zero-to-sglang/blob/deaa48bc6d8b3efe31e6038d1e313ee4b8f7ba45/course-material/ch/part1/第5章_Benchmark入门.md#31-延迟类指标)解释首词元延迟和后续生成延迟的计时边界。若要说明两位用户各等了多久，指出本节的记录还需要保留哪些时间戳。

> 课程出处　[第 21 讲资料](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/21-serving-engine-showcase/README.md) · 单卡并发对照

## 21.3 留下可以被推翻的性能结论

从[二十题的成对汇总](../../coursework/assignments/04-mads-serve/results/public-20-draft-comparison.json)挑一条同题记录。写清配置、任务标识、双方通过与否、各自用时。再读 tasks_faster 与 lost：候选在 16 题上更快，同时丢了基线原先能通过的两题。报告整批变化时要能追溯到这些单题。

给听众一个复验动作：固定两套输入，只改变解码配置，再运行同题并记录第一次工具选择和补丁指纹。如果轨迹开始分叉，可以缩小复盘范围；新的一次运行也可能不同。不要把一次实测中的关联写成有关全部模型或全部 GPU 的承诺。

假设评审问“多开的槽对一个独自在用的客户端也有帮助吗？”从上一节把 workers 改成 1 的结果作答即可。若问“十个并发客户端的尾部等待怎样”，现有四请求记录就答不了。把两个问题并排放上展示页，可以清楚标出实验测到了多远。

**动手**　把客户端数量降到一，只换这一项重新生成对照表。写一句能同时解释两张表的结论；让读者指出结论里必须保留的负载条件。在根目录运行 `python3 book/practice/run.py check 21` 核对本章样本。

> 课程出处　[第 21 讲资料](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/21-serving-engine-showcase/README.md) · 作业 4 的整题对照

### 章末练习　听众把柱子的标签挡住了

图里有 41.46 和 68.16 两根柱。用一句话补齐硬件、请求、客户端及改变的参数，再算吞吐的相对增幅。

**参考解答**　在单张 3090 上，两个客户端发送同一批四个请求，把单槽改为双槽，整批输出吞吐从 41.46 升至 68.16 词元/秒，约增加 64%。该比值未给出单个请求的首个可见输出时间。
