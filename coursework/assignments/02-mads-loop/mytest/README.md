# 用四个上游缺陷验证编码智能体

本页用 more-itertools 的真实缺陷练习评分。先从下面四个入门案例学会运行评分器，再到文末复现作业包收录的四道课后题。可以用同一套环境独立检查题目是否能复现、上游修复是否有效，以及模型提交的补丁能否解决同一问题。每个试验镜像只含修复前的浅克隆。评分脚本和上游补丁在评分时从容器外单独挂入。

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

在零容量回看题上，模型第 6 轮写出了能触发原始故障的测试。第 15、21 轮尝试交卷时，运行器发现这份测试还在失败；第 23 轮才通过。前两版智能体一直做不出的两项回看检查，此时连同另外两项都通过了。再把输入值换成合法的 `None`，会怎样？

额外用两项独立检查比较原版、模型补丁和上游修复。模型用 `None` 同时表示「尚未缓存」和「缓存的值恰好为 None」，连续两次查看 `[None, "next"]` 时仍会丢掉第一项。模型补丁在原先定义的四项上为 4/4，在这两项额外检查中为 1/2；上游修复在额外检查中为 2/2。建议先独立预测三份代码的结果，再打开记录核对。[额外测试](check_seekable_values.py) · [各版本与交卷轨迹](results/seekable-probe-observed.json)

第二次从同一原版重跑，把提示改为“改变合法输入的取值，在同一对象上组合多个公开方法”，仍由模型自己写测试。22 轮后，补丁使用独立哨兵区分“缓存为空”和“缓存的元素是 `None`”。原有四项全过，另起一个断网容器验证，连续两次查看 `None` 和回看后的继续迭代也都通过。第一版和第二版在同样六项上分别通过 5 项和 6 项。这是同一道题的两次生成，单次对照不能证明换提示都会改善。[第二次模型补丁](results/seekable-domain.diff) · [原始四项与独立两项结果](results/seekable-domain.json)

### 自测抛出异常时，先找触发位置

超大范围题暴露了原来验收规则的盲点。同一份模型自测里，有两项比较实际进入了项目的 `__eq__`，调用 `len(self)` 时抛出溢出异常；第三项直接要求 Python 的 `len()` 返回超过 `sys.maxsize` 的值，与保留原行为的题意不符。早期规则遇到 `unittest` 的 `errors` 就把整份报告退回，丢失了这一区别。

运行器现在逐项看异常调用栈：测试方法已经调用项目代码、项目意外抛错时，允许登记这份回归；导入错误、发现阶段失败和在测试代码本身触发的意外异常需要先修正。混合报告会列出应回看的测试名。用同一干净镜像逐一核对了项目内异常、内置函数异常、普通断言失败、通过、坏导入、全部跳过六种情形。可以先为这六种情况预测「已重现／需修正测试／已通过」，再对照 `grade_probe_suite` 的判定。用 `python3 test_probe_contract.py` 可以在本机复查准备阶段失败、预期失败标记、部分跳过等容易出现假阳性的情形。[运行器实现](../madsLoop.py) · [七项协议检查](test_probe_contract.py)

在两道额外练习中，每种模式都从相同起点独立生成。关闭回归门槛时，反向切片通过 4/4，超大范围通过 2/5；加入断言门槛后分别为 2/4 和 2/5。允许登记项目内异常后，范围题第 11 轮成功登记自测，也生成了 1,056 字节的补丁，最终仍为 2/5。它修改了哈希计算，却留下了比较路径中的溢出。反向切片题的模型自测还假设切片后迭代器应前进，和题面要求保留后续迭代相冲突。这两个例子说明，测试本身也需要核对语义。[三种模式的逐项结果和结束原因](results/reverse-and-range-trials.json)

### 再做两道会区分“值”和“对象”的练习

第一题要求计算可重复组合的排名。用 `itertools.combinations_with_replacement` 枚举小输入作为独立参照，逐项核对目标函数；池里的 `None` 应和其他值一样参与排序。第二题要求流式最小值和最大值与当前窗口内的 `min`、`max` 选择同一个对象。用数值相等、类型不同的对象构造平局，窗口向前移动时逐步验证对象身份。两道题的原版各通过 2/4，上游修复各通过 4/4。[两道题面](challenge-cases.json) · [上游 PR](provenance.json) · [八道练习的原版与上游修复逐项结果](results/eight-reference-verdicts.json)

### 用课程原版 run_task.sh 跑自己的题

从本目录开始。每个任务的 Dockerfile 都固定了上游起点，可以直接从该任务目录构建。前面的 `prepare.py` 适合预先取回源码再构建。两条路径在组合排名题上均已实跑，容器内的 HEAD 完全相同。评分时新建断网容器，按 `task_test.json` 恢复起始提交、应用候选、运行声明的测试，再分别计数目标用例和保留用例。两组全部通过才输出 `RESOLVED`。

```bash
docker build -t cs2680-mytest:seekable-zero tasks/seekable-zero
python3 run_course.py cases.json seekable-zero official-run \
  --model-url http://172.17.0.1:18311/v1 --regression-first
bash verify.sh seekable-zero official-run/workspace/model_patch_seekable-zero.diff
```

`run_course.py` 从课程压缩包逐字提取原版脚本。容器内的入口只设置本地模型地址、模型名和实验开关，再执行同一份智能体；模型工作区挂载入口、智能体实现、环境检查脚本和本题运行输出。原版脚本会检查 OpenAI SDK，断网准备时可加 `--wheels /path/to/linux-wheels`，使用提前下载的兼容 wheel 安装到临时镜像。原始调度输出在 `official-run/runner.log`，候选与每轮模型记录在 `official-run/workspace/`。查看候选后再去评分。[原版运行入口的本地适配](run_course.py) · [评分逻辑](grade_mytest.py)

实跑 `seekable-zero` 时，逐字核对了入口脚本与课程压缩包的 SHA-256。原版脚本生成 2,697 字节的补丁。24 轮耗尽后，独立容器给出目标 2/2、保留 2/2，输出 `RESOLVED`。再测两项公开 API 边界时，通过了回看后的迭代，却漏掉连续两次查看 `None`，合计 5/6。首次适配少拷贝了只检查 Git 的 `docker_env.sh`，日志给出警告；适配入口已补齐该文件。[这次原版入口实跑与独立检查](results/original-run-seekable.json)

### 给第一份模型补丁做独立复核

在上面两道题的首次尝试中，组合排名通过 3/4，窗口平局通过 2/4。两份补丁都已修改源码。读者可以先写下怎样用小样本对照 Python 标准库，再让模型自己设计对照用例。以下命令的第二步在全新容器里应用第一步的模型补丁，向新的模型对话提供原始公开题面。它需要实际运行自己编写的检查：如果候选已经过关，可以保留；如果重现缺陷，则保留这份检查直到交卷时重新执行。独立评分仍由另一个干净容器完成。

```bash
export MODEL_URL=http://172.17.0.1:18311/v1
python3 prepare.py /tmp/cs2680-challenges --cases-file challenge-cases.json --build
python3 measure.py initial --cases-file challenge-cases.json --model-url "$MODEL_URL"
python3 measure.py independent --cases-file challenge-cases.json --model-url "$MODEL_URL" \
  --review-from initial
```

也可以在原版入口加 `--review-patch /path/to/your/agent.diff`，检查自己保留的某个候选。


### 两道题从失败到通过

两次实验都使用 3090 上同一模型。初版可以直接编辑和结束；改进版要求模型先在原始代码上写出能重现问题的单元测试，并在结束时重跑。每次独立评分都新建断网容器。表中“初版”和“改进版”是模型实际提交的补丁；原版代码的评分另外保存。[课程格式的两题清单](solved_after_change.json)

| 题目 | 原版 | 初版智能体 | 改进后 | 可以复查的行为 |
| --- | --- | --- | --- | --- |
| 零容量回看 | [2/4](results/seekable-zero.before.log) | [2/4](results/seekable-zero.initial-agent.log) | [4/4](results/seekable-zero.after.log) | 连续查看不会吞掉元素。扩展输入为 `None` 后，[这份补丁](results/seekable-domain.diff)也通过了上述两项追加检查。 |
| 滑动窗口的并列最值 | [2/4](results/window-ties.before.log) | [2/4](results/window-ties.initial-agent.log) | [4/4](results/window-ties.after.log) | 相等的对象可能具有不同的类型。窗口滑动时，最值要保留窗口中最早的那个对象。[模型补丁](results/window-ties.agent.diff) |

可以拿 `[1, 1.0, 2]`、窗口宽度 2 做手算。前两个值相等，在第二个位置，滚动最小值应该是整数对象；等它移出窗口，第三个位置的最小值才变成浮点数。测试用 `is` 比较返回对象，再把预期结果与同一窗口上的 `min` 或 `max` 对照。

再用课程原版入口从头生成一次，同值滑窗题在第 24 轮结束，最后交出的差异为 0 字节，独立评分回到 2/4。组合排名题交出 526 字节，评分 3/4。上表的 4/4 对应可回放的那份具体补丁；同一模型按同样题面重新生成，可能走出不同的编辑过程。运行器到达轮数上限时也会导出当下的修改，因此还要看终止原因和独立测试。[两份原版入口的结果和校验和](results/original-rank-and-ties.json)

拿这份零字节候选，再按上面的 `--review-patch` 命令经过原版 `run_task.sh`。新会话只拿到原题和自己的上一份候选，这次写出了 1,168 字节修改。另开断网容器后，两项目标和两项保留检查全部通过。把第一次失败、后续成功和两次独立评分放在一起，就能复查这道题在课程入口的完整过程。[原版入口复核后的补丁](results/window-ties.original-review.diff) · [独立重测](results/window-ties.original-review.log)

第三道组合排名题还展示了另一种改进。初次模型候选通过 3/4，在原版入口重跑也通过 3/4。将首份候选交给新会话，只提供原题和候选差异，要求它在小规模输入上独立构造行为检查。复核后的候选通过 4/4。可以检查它怎样区分“还要匹配一个合法的 `None`”和“待匹配元素已经用尽”。[复核后的补丁](results/rank-review.diff) · [复核后的独立评分](results/rank-review.json)

### 对照实验 · 浮点范围可以直接从末项往回减吗

手算看起来相同的两种表达式，在浮点运算中可能经过不同的舍入路径。`numeric_range` 的公开要求是反向遍历返回同一批值。把正向结果存成列表并倒序，就得到了小样本的对照答案。另一个边界出现在最早和最晚的日期，计算迭代终点时再向外迈一步就可能溢出。

这道练习取自上游 PR 1276。原件在两项边界检查中失败，空范围、整数和只取一个超大范围的前两项均通过。独立应用上游实现后得到 5/5。可在 `mytest/` 运行以下命令。[练习题面](numeric-cases.json) · [验收结果](results/reverse-values-reference.json) · [上游修复](https://github.com/more-itertools/more-itertools/pull/1276)

```bash
python3 prepare.py /tmp/reverse-values-build --cases-file numeric-cases.json --build
bash verify.sh reverse-values
bash verify.sh reverse-values tasks/reverse-values/gold.diff
```

在同一个固定版本上运行带回归自测的智能体，生成的补丁也通过 5/5，包括只读取超大范围反向迭代器的前两项。可以先比较模型和上游补丁里的索引是从哪一端开始算的，再运行独立检查。[模型补丁](results/reverse-values-agent.diff) · [原版、上游、模型逐项结果](results/reverse-values-agent.json)


同一组数值练习还有一道跨接口一致性题。浮点除法估出的长度可能比实际迭代多一项，范围也可能拒绝自己刚产出的值。取一个短范围，用列表记下真正生成的值，再逐个核对 `len`、索引、成员判断和计数。可以用 `math.nextafter` 产生相邻浮点数，防止仅靠放宽误差容忍度让错误输入混进来。原版通过 3/5，上游修复通过 5/5。[练习清单](numeric-cases.json) · [上游问题 1247](https://github.com/more-itertools/more-itertools/issues/1247)

### 四道课后题怎样验收

按课程格式，[改进后通过的两题](solved_after_change.json)和[本轮仍未通过的两题](unsolved.json)各有两条记录。先用无补丁的原版建立基线；成功题应用模型生成的补丁，失败题应用上游补丁检验测试能否识别真正的修复。模型看不到这两组独立评分文件。

| 题目 | 原版 | 带回归自测的模型 | 用于 after.log 的补丁 |
| --- | ---: | ---: | --- |
| 零容量回看 | [2/4](results/seekable-zero.before.log) | 4/4 | [模型，4/4](results/seekable-zero.after.log) |
| 滑动窗口并列值 | [2/4](results/window-ties.before.log) | 4/4 | [模型，4/4](results/window-ties.after.log) |
| 超大范围的相等和哈希 | [2/5](results/wide-range.before.log) | [2/5](results/reverse-and-range-trials.json) | [上游，5/5](results/wide-range.after.log) |
| 长度、索引与迭代是否一致 | [3/5](results/range-coherence.before.log) | [3/5](results/range-coherence-agent.json) | [上游，5/5](results/range-coherence.after.log) |

两道失败题产生的是不同的数值问题：超大整数可以参与算术，但 Python 的 `len()` 返回值有平台上限；浮点范围只有十来项时，除法得到的长度也可能与实际产出的项数不一致。读者可以先写出各自的参照答案，再看各题 `tasks/<instance_id>/gold.diff` 怎样维持接口的一致性。表中是已保存候选的成绩，独立重新生成的结果在上方单列。

四题随后都经过了课程原版 `run_task.sh`。同一脚本的 SHA-256 在四次运行中一致。在课堂的 4、4、5、5 项独立检查上，四份交卷依次通过 **4、4、2、4 项**。最后一题的 4,674 字节补丁修好了长度与实际产出项数的对应关系，仍无法按位置找回每个已产出的浮点值。第二题的通过候选来自对前一次空补丁的独立复核。四项成绩分别保留，方便把每道题的一次真实运行与上表的首次实验对照。[四题原始入口的补丁校验和、终止原因与逐项结果](results/original-four-cases.json)

## 用作业指定的 35B 模型复核自己的补丁

这项实验把打包的四道课后题交给同一台 RTX 3090 上的 Qwen3.6-35B-A3B。每题先让智能体独立交一次补丁，再启动一个新容器和新模型对话，给它同一题面和自己的首轮补丁。两份候选分别送到断网的独立评分容器。上游修复和评分代码留在模型工作区之外。

| 课后题 | 首轮 | 新会话复核后 | 从两份补丁可以核对什么 |
| --- | ---: | ---: | --- |
| 零容量回看 | 2/4 | 4/4 | 复核改动了缓存逻辑，连续查看与真值判断转绿。 |
| 滑动窗口并列值 | 4/4 | 4/4 | 两次交付的补丁完全相同。 |
| 超大范围的相等和哈希 | 1/5 | 1/5 | 两次补丁也完全相同。降序、等价终点、字典查找和小范围检查均失败。 |
| 长度、索引与迭代的一致性 | 4/5 | 4/5 | 复核修改了补丁，仍把相邻的范围外浮点数误判为范围成员。 |

八次生成的 JSONL 均通过智能体轨迹字段检查。可以先隐藏上表，把候选包解压到新目录，从中选一份做独立评分，例如 `bash verify.sh window-ties /tmp/a2-patches/window-ties/review.diff`。已有题目镜像时，这一步只需 Docker。逐项测试结果附有对应补丁的 SHA-256，可核对评分对象。[八次生成和逐项评分](results/required-model-four.json) · [八份原始候选补丁](results/required-model-four-patches.zip)

要自己做一次零容量回看实验，请在本目录执行下面的命令。先按环境教程启动模型并配置容器能访问的模型网桥。命令假定已设置 `WHEELS`，指向存有 OpenAI SDK 和依赖的 Linux wheel 目录；允许原版入口联网安装时可省略两处 `--wheels "$WHEELS"`。

```bash
python3 prepare.py /tmp/cs2680-four-build --cases-file solved_after_change.json --build
out=$(mktemp -d)
model=qwen3.6-35b-a3b
url=http://172.17.0.1:18311/v1
python3 run_course.py solved_after_change.json seekable-zero "$out/initial" \
  --model-url "$url" --model "$model" --wheels "$WHEELS"
first="$out/initial/workspace/model_patch_seekable-zero.diff"
bash verify.sh seekable-zero "$first"
# 评分返回 1 表示至少一项检查失败，可以继续把候选交给新会话。
python3 run_course.py solved_after_change.json seekable-zero "$out/review" \
  --model-url "$url" --model "$model" --wheels "$WHEELS" --review-patch "$first"
bash verify.sh seekable-zero "$out/review/workspace/model_patch_seekable-zero.diff"
```

**通过四项检查后，还能找出什么反例？** 首轮补丁通过空输入与正常迭代两项；复核后，连续查看和判断迭代器真值也通过了。把输入从三个字母换成 `[None, 1]`，可以检验缓存能否区分“尚无缓存”和“缓存的值就是 None”。在单独的新容器里应用复核补丁后，这段代码实际输出 `(None, 1, [1])`，预期为 `(None, None, [None, 1])`。

```python
from more_itertools import seekable

items = seekable([None, 1], maxlen=0)
print((items.peek(), items.peek(), list(items)))
```
