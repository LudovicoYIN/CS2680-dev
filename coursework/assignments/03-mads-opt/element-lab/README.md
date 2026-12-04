# 一段录音还没发出，为什么界面说已经发了第一段？

这道 Element Web 题有三条相互独立的用户路径。设备列表刷新后要清理过时的客户端信息，断线时要阻止两种录音入口，暂停或停止录音时还得报告最后一个已发分片的编号。五题批次里，智能体在这道题提交了两个文件的修改，原版评分通过 **52/61** 项。要决定下一步该改哪里，先分别走一遍这三条路径。[固定的上游源码](https://github.com/element-hq/element-web/tree/f97cef80aed8ee6011543f08bee8b1745a33a7db) · [模型原补丁](agent.diff) · [上游许可证](UPSTREAM-LICENSE)

## 先预测这三个结果

| 场景 | 应当看到什么 |
| --- | --- |
| 设备列表还没加载。随后刷新得到一个名为 `device` 的设备。 | 空列表时保留全部记录。刷新后只删除固定前缀下属于 `old.device` 的记录，保留 `device` 和名称相似的普通偏好项。 |
| 客户端断线，用户点击「开始录音」或「准备录音」。 | 两个入口均返回空结果，弹出带关闭按钮的 `Connection error` 对话框。正文是一个段落元素，播放和预录制状态都不应改变。 |
| 录音开始时先暂停又恢复，发送第一段后再暂停又恢复，发送第二段后停止。 | 两段音频的编号是 `1, 2`，五条状态事件中的末段编号依次是 `0, 0, 1, 1, 2`。 |

## 在真实项目中运行课堂检查

准备 Docker 和作业 3 的题目镜像，在本目录运行下面的命令。每次会启动一个新的断网容器，核对 Git 提交，再应用指定补丁。第一条命令预期会返回非零状态。第二条会将三个课堂改动合并导出到新文件。

```bash
python3 run_checks.py agent.diff
python3 run_checks.py devices.diff offline-dialog.diff chunk-counter.diff --export reference.diff
```

模型原补丁在 5 个课堂用例中通过 1 个，课堂完整版本通过 5 个。Jest 还会显示跳过了 32 个用例。运行器复制项目已有的录音测试夹具，插入一个新的录音过程，再只选择以 `classroom:` 开头的测试。这样能调用真正的录音类，同时继续使用项目本身的模拟录音器和客户端。读者的原始工作树不会被这些测试修改。[运行器](run_checks.py) · [设备和对话框用例](classroom-session-test.tsx) · [录音事件用例](recording-case.ts)

## 沿调用路径做三个小修改

1. **从设备刷新追到存储。** 模型原补丁声明了清理函数，却没有接到刷新流程上。原版 SDK 的账户数据索引是 `matrixClient.store.accountData`。从类型名中切掉一次固定前缀，就能保留整个设备 ID，包括中间的点。读取新的设备字典后再触发清理，空字典直接返回。[设备清理改动](devices.diff)
2. **找到两个入口共有的检查。** 顺着开始录音和准备录音的函数，都能走到 `checkVoiceBroadcastPreConditions`。在这里检查 SDK 的同步状态，再决定是否可以触碰录音和播放状态。对话框的消息同时放进英文语言文件。[断线提示改动](offline-dialog.diff)
3. **给计数器一个明确含义。** 原程序让计数器代表「下一段要使用的编号」，却直接把它填进了「上一段已发送的编号」。课堂实现令它初始为 0，发出音频消息时先加一，状态事件只读当前值。用纸笔先写出上表的五个数，再和真实 Jest 断言对照。[分片计数改动](chunk-counter.diff)

| 累计应用的课堂改动 | 原版评分器要求的 61 项 | 该次运行解析出的全部项目测试 |
| --- | ---: | ---: |
| 设备清理 | 53/61 | 144/153 |
| 设备清理、断线提示 | 55/61 | 146/153 |
| 再加分片计数修复 | **61/61** | **153/153** |

第一行从原始提交开始。模型原补丁是另一份候选。两组的改动起点相同，不能把每阶段增加的检查数当成某个文件的固定分值。

## 交给原版评分器

按[作业 3 的环境准备](../README.md)设置 `SWEBENCH_PRO_OS` 并准备相同镜像。在作业 3 教程目录执行以下命令。`PATCH` 使用前面导出的完整生产补丁，评分目录使用新的路径。

```bash
python3 prepare_case.py 3 4 element-course-run
PATCH="$(cd element-lab && pwd)/reference.diff"
cd element-course-run
bash evaluation_scripts/evaluate_one.sh 4 "$PATCH" "$PWD/pro_eval/classroom"
cat pro_eval/classroom/reward.txt
```

完整课堂补丁的原版奖励为 1。这是题号 4 的独立复验，五题自主批次的原始整题成绩仍为 0/5。

## 把计数器单独交回模型

在模型原先的 52/61 候选上，只给 Qwen3.6-35B-A3B 看原题的分片要求和当前的 `VoiceBroadcastRecording.ts`。它一次生成了两个精确替换：将初始值 1 改为 0，将递增移到读取编号之前。将这两处修改叠加到原候选，在全新容器中评分，原版检查由 **52/61 升到 58/61**。课堂的五项检查由 1 项升到 2 项，通过的新用例正是两段录音的状态序列。设备与断线入口的错误仍能独立复现。[模型本次的增量补丁](model-counter.diff) · [各候选校验值、判分和实测推理用量](results.json)

```bash
python3 run_checks.py agent.diff model-counter.diff --export model-guided.diff
```

## 只剩一项失败时，让模型改哪里？

从上面 58/61 的模型候选继续，每次只给同一份 Qwen3.6-35B-A3B 看一个生产文件、公开题面和在本地 SDK 查到的方法签名。三次请求分别修改设备数据、刷新入口和录音前置检查。新候选通过原版 60/61，课堂通过 4/5。两个录音入口已经能在断线时中止，剩下的原版失败发生在退出一个设备后清理账户数据。[三文件模型候选](model-integrated.diff)

打开课堂失败输出，读到 `TypeError: accountData is not iterable`。此时先回答两个问题：当前变量是从哪里取得的？循环希望从中取出的是键、值，还是键值对？安装版本的 SDK 把 `store.accountData` 声明为 `Record<string, MatrixEvent>`。对 JavaScript 普通对象直接写 `for ... of` 会抛出这里的异常。

| 交给模型的上下文 | 模型实际改了什么 | 原版必过项 | 课堂用例 |
| --- | --- | ---: | ---: |
| 三个生产文件分别给出 SDK 导航提示 | 接好刷新与录音入口，直接遍历普通对象 | 60/61 | 4/5 |
| 给出上面的异常，允许改这个文件 | 改用 `Object.keys`，同时把数据来源换成无参数的 `getAccountData()` | 60/61 | 4/5 |
| 再提供 SDK 两个成员的准确类型 | 给枚举对象加空值回退，仍调用了错误的 getter | 60/61 | 4/5 |
| 回到第一行候选，保留已核对的数据来源，只允许替换抛错的循环头 | 保留 `matrixClient.store.accountData`，用 `Object.keys(accountData)` 枚举 | **61/61** | **5/5** |

最后一轮将修改范围限定为一行，模型生成了具体替换，共输出 59 个词元。原版评分器在新容器中给出奖励 1，解析到的全部 153 个测试也都通过。这里包含人工定位和限定修改范围，五道公开题批次的原始成绩仍为 0/5。重复实验时，可以先盖住最后两行表格，分别预测「给出更多类型信息」和「缩小允许编辑的范围」会产生什么结果，再对照实际补丁。[逐次判分、提示校验值和推理用量](model-comparison.json) · [最后的一行修改](model-device-keys.diff)

在本目录运行。第一条命令会显示上述课堂异常。第二条在全新容器中按顺序应用两个补丁，运行五项课堂检查并导出可交原版评分器的完整差异。

```bash
python3 run_checks.py model-integrated.diff
python3 run_checks.py model-integrated.diff model-device-keys.diff --export element-model-final.diff
```
