# 作业 3：Mads-Opt：让每个词元都发挥价值

[学习目录](../../README.md)

对照[第十四章](../../../book/chapter-14/README.md)找出 Open Library 首次有效编辑的轮号，再用[第十五章](../../../book/chapter-15/README.md)核对评分和补丁指纹。这两张表可以直接用在优化前后对比中。

## 资料

- 作业说明：[中文版](../../../doc/zh-doc/assignments/assignment3.html) · [英文原版](https://cs2680.seas.harvard.edu/assignments/assignment3)
- [中文起始代码指南](../../../doc/zh-doc/assignments/assignment3-starter.html)
- [原版起始代码包](https://cs2680.seas.harvard.edu/assignments/assignment3.tar.gz)。首次实操时，在仓库根目录运行 `python3 coursework/fetch_starter.py 3` 准备此包。
- 作业讲解课件：[中文版](../../../doc/zh-doc/slides/8_assignment3.html) · [英文原版](https://cs2680.seas.harvard.edu/slides/8_assignment3.pdf)
- [第 14 讲：运行框架优化分享](../../lectures/14-harness-optimization-sharing/README.md)
- [第 15 讲：作业 3 反馈](../../lectures/15-assignment-3-feedback/README.md)

想从 TypeScript 前端入手，可以先做 [Element Web 设备与录音实验](element-lab/README.md)。从模型的 52/61 出发，逐项检查设备刷新、断线录音和分片编号，用独立编写的课堂补丁、以及人工定位后生成的模型补丁，分别在同一原版评分器上复验 61/61。

## 实验一 · 在 Open Library 的隔离环境里处理作者别名

书目记录里，同一位作者可能有多个别名和不同拼写。公开题要求结合别名、姓氏和生卒年判断作者匹配。练习的第一步是找到系统在哪一层匹配作者。智能体进程的当前目录只包含课程运行框架，源代码在另一个容器中。打开两个终端分别观察运行日志与模型请求，可以直接看出这种分工。

### 搭建一次单题实验

本目录内运行以下命令。准备工具会从仓库所附的原始压缩包创建新的实验目录、选取公开题 0 并放入实现。单题运行便于先验证工具和评分器的连接。容器构建、下载依赖和运行评分都在 Linux Docker 主机上进行。

```bash
python3 prepare_case.py 3 0 openlibrary-lab
cd openlibrary-lab
bash evaluation_scripts/prepare_images.sh
export CS2680_API_KEY=local-only
export CS2680_MODEL_STANDARD=course-local
export A3_API_UPSTREAM=http://172.17.0.1:18311
python3 evaluation_scripts/run_all.py --limit 1
```

示例中的 `172.17.0.1:18311` 是实验机 Docker 默认网桥上连接本地 llama.cpp 的入口。先用 `docker network inspect bridge` 查看本机网关，确认代理容器能从该入口访问 `/v1/models`。课程账号采用其指定的密钥及模型环境变量，地址可使用起始代码默认值。本地实验名为 Course Lab。[准备单题工作目录](prepare_case.py) · [课程调度接口的实现](agentic_loop.py)

如果要比较同一份本地 Qwen 权重开关思考模式的效果，请先用 `/v1/models` 确认服务公布的模型名，把它填入 `CS2680_MODEL_STANDARD`。在启动调度器前设置 `export CS2680_ENABLE_THINKING=0` 关闭思考，或设为 `1` 开启。每个设置从单独的新工作目录开始。原版调度器会把该变量传进智能体容器，智能体再通过 `chat_template_kwargs.enable_thinking` 请求服务端使用对应模板。省略变量时，别名 `course-local` 默认关闭思考，其他模型沿用服务端默认值。

### 沿一次工具调用读日志

模型调用 `search` 时，工具在沙盒内执行固定格式的 `git grep`，只返回有限长度的文本；调用 `read` 时返回带行号的源码。修改分为精确替换和创建新文件，随后可调用 `diff` 检查。每次输入和结果都有对应的日志事件。模型调用单独记录词元数。仓库较大时，前几轮查找会反复出现在后续提示中，实验实现对早期长结果做了截短。[仓库读写工具与模型循环](repository_solver.py)

调度器通过 `extract_patch` 从沙盒取出工作树变更。存在补丁才调用 `evaluate`。查阅 `run_all_results.md` 时，同时看提交的补丁大小、评分用例数以及停止原因。读者可将第一个成功修改之前的读取轮数作为优化指标，然后用同一基线再次运行，观察成本与得分是否同时改善。

### 复盘一次零字节补丁

第一次跑 Open Library，框架在 32 轮后停止。在日志中可见它读过 `load_book.py` 和 `mock_infobase.py`，还多次重读同样的行；工作区没有修改，评分显示 8/8 项失败。第二次加入要求下一次选择 `replace` 的参数。实际轨迹里仍只有 29 次文件读取、5 次搜索和 2 次列文件。这样即可定位故障：读取工具和模型接口都能工作，问题发生在积累证据后决定如何修改源码的环节。[两次运行记录](results/openlibrary-baselines.json)

第三版将编辑拆成单独的模型请求。普通轮次让模型决定查什么；累计若干次只读调用后，编辑请求以结构化 JSON 返回路径、原文和新文本。运行器在沙盒中核对原文唯一性，成功才写文件。失败时将具体原因作为后续输入。相同设计也可以在作业 4 的 Navidrome 案例上对照评分。

第三版在第一轮评分前产生 4,693 字节的补丁，8 项中有 4 项通过。智能体继续修改，第二份补丁增至 6,953 字节，结果反而变成 0/8。评分器采纳最后一次评分，修改次数和补丁长度都不能证明进步。新版运行器在继续之前先保存已经评过的补丁；如果新补丁为空或失败用例更多，便将原补丁交回评分器重新评定。[两次评分与本轮用量](results/openlibrary-retry.json)

第二次请求修改时，框架现在把第一份补丁的前 4,800 个字符和实际失败项数一起交给模型，超过长度时提醒它查看工作区的完整差异。观察数字时，把两轮评分并排写下：哪一轮解决了更多测试，最后交给调度器的是哪一份代码？在这个例子里，回退保护应保住第一份补丁已经通过的 4 项。我们把同两份历史补丁放进全新的原始调度器，实际核对了三轮评分和最后交付的文件，复现步骤见下文。

### 镜像构建成功后，检查离线依赖是否真的齐全

Flipt 的第一次准备过程打印了「all images present」，但更早的构建日志显示，548 个候选模块版本中有 536 个未能下载。我们只在镜像构建阶段换用可访问的 Go 模块代理并保留校验，重新构建后未下载数降到 124。在两份镜像各自启动的无网络容器里，检查同三个固定版本，结果分别为 1/3 和 3/3。两个容器内的源码树均干净。预热是否有效，可以这样用程序验证；其余 124 个版本的可用性仍取决于具体任务。[离线检查使用的模块与结果](results/flipt-module-cache.json)

[三分钟中文讲解](results/rollback-walkthrough.mp4) 用八个章节串起真实调用记录、生产代码、三次评分和最终补丁校验。附合成中文旁白和可切换字幕。

镜像准备完成后，我们也让智能体在这个 Flipt 起点上实际跑了两轮。50 次模型请求产生 1,741 字节的最终补丁，两轮均为 0/2。依赖预热让三个抽查模块都能离线找到；能否实现两个题目要求，仍由行为测试判定。[独立单题实跑](results/flipt-mirror-run.json)

### 把词元账和测试账对在一起

从任意已结束的 A3 实验目录找到 `madsOpt_logs/0/run.jsonl`，用 `python3 analyze_trace.py /path/to/run.jsonl` 计算下表。首个成功编辑取工具返回成功的轮次；累计输入包括此前每次请求重复携带的历史。墙钟时间用这一题的起止日志相减，包含等待、工具和评分的时间。三次实验共用一张卡，各自运行时的排队负载可能不同。

| 同一 Open Library 起点 | 模型请求 | 累计输入 / 输出词元 | 首次编辑成功 | 轨迹耗时 | 历次测试通过数 |
| --- | ---: | ---: | ---: | ---: | --- |
| 自由选工具 | 32 | 218,854 / 1,447 | 无 | 90 秒 | 0/8 |
| 提示下一轮选替换 | 32 | 213,709 / 1,526 | 无 | 132 秒 | 0/8 |
| 独立的结构化编辑请求 | 50 | 302,852 / 5,720 | 第 4 轮 | 771 秒 | 4/8 → 0/8 |

读表练习：第三种方法到第一次成功写入只花了 8,492 个输入词元。为什么整次运行仍花了 302,852 个，而且最后没有解出题？从每轮的 `api_request` 找到累计输入，从 `tool_result` 找到首次成功修改，再翻到 `run_logs/evaluations.tsv` 比较两份补丁。三次实验的整题通过数都是零，因此没有可计算的「每解出一题的成本」。[轨迹分析程序](analyze_trace.py) · [三个版本的原始计数汇总](results/openlibrary-trace-costs.json)

### 用原始评分器检验补丁回退

这个练习只需要你自己某次运行保存的两份候选补丁。二者必须基于同一任务的同一起始提交。先猜：如果第一次通过 4 项，第二次一项都没通过，课程最终记哪份？再在新目录执行以下命令。诊断入口按顺序重放候选，生产版的调度逻辑负责提取补丁、评分和回退。

**延伸阅读**　[Datawhale《Vibe Vibe》第 11.1 节〈查看历史〉](https://github.com/datawhalechina/vibe-vibe/blob/f2e121d9b6c689c0e682921df60d73e279c5e316/docs/Advanced/11-git-collaboration/01-why-git.md#查看历史ai-到底改了什么)介绍怎样逐次检查代码差异。重放两份候选前，先比对它们相对同一起始提交各自改了哪些行，再看哪份通过了测试。

```bash
python3 prepare_case.py 3 0 replay-lab
cp replay/repository_solver.py replay-lab/src/
cp /path/to/your/first-candidate.diff replay-lab/src/first.diff
cp /path/to/your/second-candidate.diff replay-lab/src/second.diff
cd replay-lab
# 沿用前面单题实验的环境变量及已准备的镜像。
python3 evaluation_scripts/run_all.py --limit 1
cat run_logs/evaluations.tsv
sha256sum src/first.diff model_patch_0.diff
```

在 3090 实验机的全新任务容器中，原始评分依次为 **4/8 → 0/8 → 4/8**（通过数）。三次评分各用 4 秒。最后 `model_patch_0.diff` 的 4,693 字节与第一次提交的 SHA-256 一致，原版调度器最终记录整题仍为 0/1。这验证了运行器实际能保住部分进展。回放使用同一模型此前生成的两个候选，本次没有新模型调用。继续挑战：找自己的一组「第二次变好」的候选，预期该组只应出现两条评分记录。[回放专用入口](replay/repository_solver.py) · [三次评分及最终补丁摘要](results/openlibrary-rollback-replay.json)

### 另一项实测 · 50 次模型请求留下了什么

同一台 3090 上的 Flipt 单题从打开到结束用了 2,815.625 秒。模型发出了 50 次请求，留下 1,741 字节补丁，两次独立评分都未通过该题的两项检查。只看生成文件会漏掉这个失败；只看最终的 0/1，又看不出中间有过第二次尝试。[逐次评分和最终补丁摘要](results/flipt-dispatcher.json)

在 3090 主机上，等课程运行器写出 `run_all_results.md` 后，用下面的命令复核自己的实验。它先核对课程生成的总分，再按题目实例对齐各次评分、打开及关闭时间和交卷时的补丁。遇到只打开未关闭的题，时长留空；“首次打开至末次关闭”只统计有完整起止记录的任务。

```bash
python3 summarize_run.py /path/to/completed/assignment3
```

### 五道公开题跑完以后，第二轮花在哪里

在同一批次，从打开第一题到关闭最后一题共 **1 小时 56 分 8 秒**。五题都产生了补丁，每题进行了 50 次模型调用、两次独立评分，整题通过 **0/5**。例如 Element Web 通过了 61 项中的 52 项，其余 9 项使整题仍判为失败。

| 公开题与仓库 | 首次成功编辑轮次 | 首轮通过项 | 次轮通过项 | 次轮输入词元 |
| --- | ---: | ---: | ---: | ---: |
| 0 · openlibrary | 4 | 4/8 | 4/8 | 122,233 |
| 1 · flipt | 4 | 0/2 | 0/2 | 118,187 |
| 2 · vuls | 10 | 0/11 | 0/11 | 152,455 |
| 3 · teleport | 5 | 0/5 | 0/5 | 130,445 |
| 4 · element-web | 3 | 52/61 | 52/61 | 110,991 |

在这次运行中，每题的调用轮次都是连续的 1–50。初次编辑最多 32 轮，接续最多 18 轮。因此第 33–50 轮共用了 **90 次请求、634,311 个输入词元、8,328 个输出词元**，占该批输入词元的 **36.4%**。五题两轮通过项数分别持平。成绩只给出数量，无法据此判定两轮通过的是完全相同的一组检查。[完整调度器记录](results/public-five-dispatcher.json) · [按题拆分的次轮用量](results/public-five-retry-tokens.json)

可以在自己的完整运行目录重算。先从评分记录定位首次交卷，再填入对应的轮数；如果首轮提前交卷，分界也要相应提前。

```bash
python3 summarize_run.py /path/to/assignment3 --traces /path/to/assignment3/madsOpt_logs
python3 analyze_trace.py /path/to/assignment3/madsOpt_logs/4/run.jsonl --after-turn 32
```

### 跟踪作者查询，完成一道原版评分题

五题批次中，OpenLibrary 两次都只过了 4/8。用两位虚构的同名作者复现后，可以看见同一个目录查询如何先找到错误候选，又错过以该名字为曾用名的作者。给模型实际调用路径后，单题升到 6/8。独立编写的课堂参考补丁在原版评分器通过 8/8，同时通过项目原有的 20 项测试和另外编写的 8 项课堂检查。跟着教程运行三个候选，就能比较测试结果与实际查询轨迹。[作者匹配实验与可运行补丁](author-lab/README.md)

### 从空白工作区测试调用路径提示

在两轮之间加一张静态调用图会怎样？下面的开关让第二轮读取变更处附近最多两层的 Python 调用关系。它只解析源码和 Git 差异，按函数或方法名寻找候选定义。遇到同名方法，仍要打开源码确认运行时究竟调用哪一个。

```bash
python3 prepare_case.py 3 0 author-call-path --review-call-paths
```

进入新目录，按本章前面的原版入口启动。模型从原始提交开始，不提供前一节的候选补丁或课堂提示。一次 3090 实测用了 9 分 33 秒、50 次模型请求，两轮评分均为 0/8。课程评分器的错误输出给出了具体原因：最终补丁在 `load_book.py` 第 280 行留下了一个意外缩进，Python 导入时就失败了。在你自己的运行目录打开 `pro_eval/0/run-script-stderr.txt`，先区分测试未能收集与断言失败，再决定要修哪里。该次运行连首次候选也与上面的 4/8 候选不同，所以不能把两次运行的差值归因于调用图。[独立单题运行记录](results/general-call-path.json)

要查出是哪次编辑引入这个错误，把 [audit_python_edits.py](audit_python_edits.py) 放在有 Python 3、Git 和该题原始源码的环境里运行。工具从指定提交读取源码，在内存中按顺序重放模型确实写成功的操作，不会修改工作树。这次共有 7 次成功的 Python 编辑；第 32 轮首次让文件无法解析，直到交卷都没有恢复。这个轮次恰好是首次交卷前最后一次请求。

```bash
python3 audit_python_edits.py /path/to/agent/run.jsonl --repo /path/to/openlibrary \
  --revision 0d13e6b4bf80bced6c0946b969b9a1b6963f6bce
```

另一个独立实验可用 `CS2680_CHECK_PYTHON_EDITS=1` 开启。它在模型写入新的 Python 文件或替换原本可解析的 Python 源码前，先用智能体环境的解释器解析候选文本。有语法错误时，工具返回出错行、列和原因，保留原文件。已有文件在这版解释器里本来就无法解析时允许继续编辑，方便处理老版本语法。运行下方命令时，沿用本章的模型代理和镜像配置。

```bash
python3 prepare_case.py 3 0 author-parse-check --review-call-paths
cd author-parse-check
CS2680_CHECK_PYTHON_EDITS=1 python3 evaluation_scripts/run_all.py --limit 1
```

这次开启写入前语法检查的实跑从空白工作区开始，耗时 579.165 秒。第 32 轮，工具确实拒绝了同一个第 280 行的意外缩进。重放其余 6 次成功写入，文件都能解析。原版评分从首轮 **0/8** 升至次轮 **4/8**，50 次模型请求后整题仍未通过。这个对照能确认一次具体的错误写入被拦下，也能确认该次运行的次轮多通过四项检查。要估计平均收益，仍需在更多任务和重复运行上比较。[本次逐轮评分与语法诊断](results/python-edit-check.json)

### 给模型一个运行自检的工具，它会用吗？

在准备目录时加入 `--run-python-checks`，两轮都能调用 `run_python`，初始任务也会提示先写一个能区分新旧行为的小检查。一次从空白工作区开始的作者匹配实验用了 50 次模型请求。工具记录里有 39 次读取、8 次替换、**0 次运行 Python**，两轮原版评分都为 0/8。这里能确认工具出现在模型接口里，也能从实际轨迹确认它一次都没有被调用。[运行与逐类调用计数](results/optional-behavior-check.json)

### 让运行器在第二轮前主动执行一次项目测试

上一组实验的模型做了 8 次替换、0 次 Python 自检。这个对照把检查安排在固定的位置：第一次课程评分后，运行器从 Git 原始提交里找与已改模块同名的测试模块，最多选两个，在当前候选工作树中运行 pytest，再把输出交给第二轮。测试代码在任务容器内受限执行，临时启动脚本会自动删除。如果候选也修改了测试文件，需要另查差异才能解释结果。

```bash
python3 prepare_case.py 3 0 native-retry --review-call-paths --review-native-tests
cd native-retry
CS2680_CHECK_PYTHON_EDITS=1 python3 evaluation_scripts/run_all.py --limit 1
```

在作者匹配题上，两次从空白工作区开始的实验，首轮都得到**逐字节相同的 5,766 字节补丁**。补丁只改了 `mock_infobase.py`。原版评分均为 0/8。有主动检查的这次，第 32 轮自动选中了未改动的 `test_mock_infobase.py`，其中 4 项有 2 项失败。具体失败的是普通目录查询和作品作者查询；这比只告诉第二轮“失败了八项”多出两个可在本地重现的入口。

| 第二轮得到的信息 | 首次课程评分 | 次轮课程评分 | 交卷后单独重跑项目的 4 项查询测试 |
| --- | ---: | ---: | ---: |
| 模型可以自己调用自检工具，实际调用 0 次 | 0/8 | 0/8 | 2/4 |
| 运行器主动执行项目测试，把失败输出交给模型 | 0/8 | 3/8 | 2/4 |

两次都是 50 次模型请求。主动检查这次用了 475.528 秒，最后仍有 5 项课程检查未通过。它改善了该次运行的课程得分，单独重跑同一份查询测试时通过数仍为 2。若只看总分，很容易误以为先前看到的两项查询失败也已经修好。[相同首次补丁的校验值、逐轮评分和独立复跑](results/native-test-retry.json)
