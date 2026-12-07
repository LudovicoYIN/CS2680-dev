# 第 4 章　给编码智能体设计工具和上下文

原课 9 月 16 日 · [本讲课件与阅读](../../coursework/lectures/04-context-and-tool-design/README.md)

同一个模型面对同一处错误，可能在一分钟内找到代码，也可能反复读错路径。这一章从要解决的查找问题出发，再决定给模型什么接口、保留多少历史。

## 4.1 从错误现象找到读文件的位置

打开[中位数练习](../../coursework/assignments/01-mads-lens/latency-exercise/report.py)。已知函数名时，精确查找 `median_seconds` 很便宜；只知道“偶数个观测值算错了”时，测试名和失败断言更有辨识度。语义搜索能给出候选位置，但要把候选变成证据，还需要读定义和调用处。

在仓库根目录运行 `rg -n 'median_seconds' coursework/assignments/01-mads-lens/latency-exercise`。电脑上没有 rg 时，在编辑器里打开该练习目录，用全局搜索查同一个函数名。把结果分成定义、生产代码调用、测试调用，再决定先读哪两行。用输入 2、4、16、8 验算：排序后中间两项是 4 和 8。若程序返回 8，你现在有了一个小到可以手算的失败用例。

如果你先搜 `return 8`，很可能什么都搜不到。这个错误的 8 是输入通过下标运算得到的，源码里无须出现常量 8。先从失败断言找到调用的函数名，再去看函数怎样选下标，这条查找路线即使换一组数字仍然适用。

> 课程出处　[中文课件 · 第 4 页](../../doc/zh-doc/slides/4_agent_design_1.html#page=4) · [原课 PDF 第 4–15 页](https://cs2680.seas.harvard.edu/slides/4_agent_design_1.pdf#page=4)

## 4.2 编辑工具怎样知道改对了位置？

整文件重写需要让模型重新生成大量未变文本；定点替换只提交旧片段和新片段，但同一旧片段可能出现两次。设计一个替换工具时，让它在匹配数为零或多于一处时返回诊断，让调用者补充上下文。这样“调用成功”的含义才清楚。

读[编辑轨迹](../../coursework/assignments/01-mads-lens/results/latency-excerpt.jsonl)里 Edit 的输入，指出哪段旧代码帮助工具定位。随后找对应结果。再看 Bash：文件修改成功，运行测试仍可能需要单独授权。写一个验收句时为两者分别标状态，并说明哪条新的观察才能证明修复有效。

**自己复现一次。** 复制整个 `latency-exercise` 文件夹，进入副本，运行 `python3 -m unittest -v test_report`（Windows 用 `py` 替换 `python3`）。初次应该有 3 项通过，只有 `test_even` 失败，输出显示 `8 != 6`。若提示找不到测试模块，检查终端当前目录下能否看到 `test_report.py`。

在副本的 `report.py` 里保留空输入检查，把最后一行 `return values[len(values) // 2]` 换成下面四行。先预测四项各自的结果，再运行同一条测试命令。

```text
    middle = len(values) // 2
    if len(values) % 2 == 0:
        return (values[middle - 1] + values[middle]) / 2
    return values[middle]
```

再次运行应显示四项全部通过，包括从实际缓存记录读取数据的测试；如果仍返回 8，请先确认改动和终端使用的是同一个副本。

将自己的测试输出与第一章观察台的独立证据并排：在 workshop 目录运行 `python3 observe.py --case repair --with-tests`。一边是你刚才运行的测试，一边是随书实验的原始记录。预期行为应一致，机器路径和执行耗时可以不同。

> 课程出处　[中文课件 · 第 17 页](../../doc/zh-doc/slides/4_agent_design_1.html#page=17) · [原课 PDF 第 17–25 页](https://cs2680.seas.harvard.edu/slides/4_agent_design_1.pdf#page=17)

## 4.3 上下文装不下整份日志时留什么？

设想一个工具吐出两千行测试输出，真正有用的是失败测试名、断言、文件位置和最后的退出状态。把这四项连同可回读的完整日志位置留下，下一轮就能定位。若只保留“测试有问题”，模型会丢失下一步需要的线索；若原样堆入每次输出，同一噪声会在以后多轮重复付费。

把[独立测试结果](../../coursework/assignments/01-mads-lens/results/latency-tests.json)压成三句话，分别描述原行为、修改后行为和仍未覆盖的情况。让另一位读者只凭摘要回答“哪个输入原来返回了 8”。答不出来，说明摘要裁掉了关键证据。想亲手实现观察与行动循环，再读 [Datawhale 的 ReAct 实例](https://github.com/datawhalechina/hello-agents/tree/main/docs/chapter4)。

试比较下面两份交接摘要。甲写“程序好像有问题，已经改过”；乙写“偶数样本排序后中间是 4 和 8，原实现返回 8，预期 6；已提交替换，等待独立测试”。给下一轮的任务是“决定是否需要再次编辑”。甲几乎迫使它重新搜索整个仓库。乙留下了一个便宜的动作：先跑对应断言，再根据结果决定是否编辑。这就是上下文设计怎样直接改变下一步成本的一个例子。

> 课程出处　[中文课件 · 第 41 页](../../doc/zh-doc/slides/4_agent_design_1.html#page=41) · [原课 PDF 第 41–51 页](https://cs2680.seas.harvard.edu/slides/4_agent_design_1.pdf#page=41)

### 章末练习　换输入验收修复

把偶数样本改成 [9, 1, 3, 3]。原来那条“取排序后右中间元素”的错误实现能否碰巧通过？再选一组四个数，让旧实现必然失败。

**参考解答**　排序后是 [1, 3, 3, 9]，旧实现也会返回正确的 3。换成 [1, 3, 5, 9]，中间两项不同，正确答案为 4，旧实现返回 5。测试要能把两种行为区分开。
