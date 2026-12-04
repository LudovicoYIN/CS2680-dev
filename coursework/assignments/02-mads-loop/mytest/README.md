# 用四个上游缺陷验证编码智能体

四道自建题选自 more-itertools 的真实缺陷。可以用同一套环境独立检查题目是否能复现、上游修复是否有效，以及模型提交的补丁能否解决同一问题。每个试验镜像只含修复前的浅克隆。评分脚本和上游补丁在评分时从容器外单独挂入。

| 题目 | 可观察的错误 | 修复前通过 | 上游修复后通过 |
| --- | --- | ---: | ---: |
| bucket-validator | 可以调用但布尔值为假的验证器被忽略 | 1/2 | 2/2 |
| batch-count | 单批数量上限为零或负数时仍继续分组 | 2/4 | 4/4 |
| seekable-zero | 零容量历史下，查看下一个值会消耗输入 | 2/4 | 4/4 |
| chain-errors | 遍历过程中抛出的 TypeError 被吞掉 | 2/3 | 3/3 |

[题目与基线提交](cases.json) · [上游修复与 PR](provenance.json) · [逐项实测](results/reference.json)

## 先验证一道题

从本目录运行以下命令。第一次准备题目需要网络，评分容器在关闭网络的条件下运行。原版故意保留缺陷，第一条评分命令返回非零是预期现象。自己编写的补丁也可以作为第二个参数传入。

```bash
python3 prepare.py /tmp/cs2680-mytest --build
bash verify.sh seekable-zero
bash verify.sh seekable-zero tasks/seekable-zero/gold.diff
```

例如，同一迭代器上调用两次 `peek()` 应当得到相同的第一个值。接下来迭代时，它还应交付这个值。分别断言这两件事，才能区分“第二次返回正确”和“输入序列没有丢失”。回归检查还覆盖空输入和普通迭代。[独立行为测试](checks.py)

## 测编码智能体

使用[作业 4 的模型网桥](../../04-mads-serve/README.md)后，在本目录执行下面的命令。脚本为每个案例创建干净的容器，只把题面交给智能体；补丁被交给另一个全新容器评分。输出目录中保存各题的补丁、私有轨迹和汇总，适合对比两个版本中首次定位源文件、首次有效修改和停止的轮次。

```bash
python3 measure.py trial-original --model-url http://172.17.0.1:18311/v1
```

初版智能体在 4 道题中完整通过了 3 道。它修复了验证器、单批数量和异常传播；在 `seekable-zero` 上，两项原本通过的检查仍通过，两项检查依然失败。它提交了非空补丁，说明“产生修改”和“修复缺陷”需要分开记录。[初版逐题结果](results/agent-initial.json)

第二版增加了查看差异、新建文件、运行指定 unittest 的工具。按同样的四个起点重跑，仍是 3/4。以零容量迭代器为例，轨迹记录了 3 次测试调用，其中一次跑了 716 项测试并发现两个失败，但智能体没有新建针对本题的回归用例。这解释了为什么“模型实际跑了测试”和“测到了题目要求的边界”是两个不同的检查项。[增加测试工具后的结果](results/agent-with-tests.json)

### 让模型先证明它能重现故障

在原来的四题之外，补充两个来自上游真实修复的练习。第一题用一个在指定位置后抛异常的迭代器，检查反向切片究竟多读了几个值，避免课堂演示卡在无限流。第二题用远超机器整数范围的序列检查比较、哈希与字典查找。两个原版本分别通过 2/4、2/5 项；在新的离线容器中应用各自上游修复后，分别通过 4/4、5/5 项。[题面](extra-cases.json) · [原版与参考修复逐项对照](results/extra-reference.json)

在一次性容器中使用 `--regression-first`，模型先根据题意自编一个 unittest。工具在源码尚未修改时运行它，看到断言失败才允许编辑。提交时在同一工作目录重跑同一份用例。模型自测和评分器的测试分别编写，机器可以记录两者是否一致。下面的两次对照使用同一模型地址和相同的题面。

```bash
python3 prepare.py builds --cases-file extra-cases.json --build
python3 measure.py base --cases-file extra-cases.json --model-url "$MODEL_URL"
python3 measure.py probe --cases-file extra-cases.json --regression-first --model-url "$MODEL_URL"
```
