# 作业 5：Mads-Stack：优化完整技术栈

[学习目录](../../README.md)

先用[第十八章](../../../book/chapter-18/README.md)区分宿主通过数、有断言记录数和总题数，再按[第二十四章](../../../book/chapter-24/README.md)分别报告系统题与仓库题，保留每轮的分母与墙钟时间。

## 资料

- 作业说明：[中文版](../../../doc/zh-doc/assignments/assignment5.html) · [英文原版](https://cs2680.seas.harvard.edu/assignments/assignment5)
- [中文起始代码指南](../../../doc/zh-doc/assignments/assignment5-starter.html)
- [原版起始代码包](https://cs2680.seas.harvard.edu/assignments/assignment5.tar.gz)。首次实操时，在仓库根目录运行 `python3 coursework/fetch_starter.py 5` 准备此包。
- 作业讲解课件：[中文版](../../../doc/zh-doc/slides/assignment5.html) · [英文原版](https://cs2680.seas.harvard.edu/slides/assignment5.pdf)

[三分钟中文教学录像](results/stack-walkthrough.mp4)（8 个章节，合成旁白，附中文字幕）。看第 5 章时可以先暂停，写下调用者取消后两个任务各自会进入什么状态，再和第 6 章的评分结果对照。

## 选择一个入口

| 想动手验证的问题 | 从哪里开始 | 可以检查的产物 |
| --- | --- | --- |
| 调用者取消后，正在运行的任务能清理完吗？ | 从下面的异步实验开始，跟完一次编辑和两次评分 | `run.py` 与 6 项测试 |
| 同一个智能体能交付哪些类型的文件？ | [四道系统题](#用同一套通用智能体跑四项系统任务) | 日历、组批计划、合并表、排版正文 |
| 同一份智能体换到代码仓库，还能交出有效补丁吗？ | [仓库修复轮次](#用同一份作业-5-代码接收仓库修复题)和[双轮实测](#在同一个模型进程上连续跑两轮) | 去除历史的任务镜像、最终补丁、宿主测试结果 |
| 为什么找到了日期，评分仍然是零？ | [日志正则实验](regex-lab/README.md) | 两次捕获的返回类型、月份边界和原版评分 |
| 两个系有 6 人和 5 人，可以算出一个大系吗？ | [大学知识图谱实验](rdf-lab/README.md) | SPARQL 分组、日期边界和跨国任职 |
| 棋盘能否被抄成合法局面？ | [棋盘识别](chess-lab/README.md) | 两行走法与合法应对枚举 |
| 查询返回一样的 500 行，为什么还会得零分？ | [SQLite 执行计划](sql-lab/README.md) | 查询、结果指纹、性能对照 |
| 光谱峰的位置吻合，为什么宽度和背景还会错？ | [石墨烯峰形拟合](raman-lab/README.md) | 严格 JSON、拟合图与残差 |
| 只会在正态分布上采样，算实现了自适应拒绝采样吗？ | [R 采样实验](ars-lab/README.md) | 不同定义域上的采样、包络检查与九项原题测试 |
| 数学证明写完后，编译器接受了吗？ | [Coq 加法交换律](proof-lab/README.md) | 源证明、编译产物和原题检查 |

## 实验一 · 取消一批异步任务时，谁负责收尾

终端基准有一题要求提交 `/app/run.py`。函数收到一组尚未启动的异步任务和并发上限。调用者按下 Ctrl+C 时，已经启动的任务需要有机会执行自己的清理代码。这一题能区分三个事件：生成源文件、程序能够导入、取消语义符合要求。[固定版本的题目](https://github.com/laude-institute/terminal-bench-2/blob/69671fbaac6d67a7ef0dfec016cc38a64ef7a77c/cancel-async-tasks/instruction.md)

### 先观察一个错误

3090 本地模型通过课程的 dispatcher 取得任务，将代码写进官方容器。11 秒后，它调用了 `done`。保存这份候选代码，在同镜像的全新容器中，用系统 Python 3.13.7、pytest 8.4.1 和题目原有测试重放，6 项通过了 5 项。失败情形中，3 个任务共享 2 个并发名额；收到中断后，预期两条清理记录，实际是零条。可以先猜测最后一个任务处于什么状态，再阅读取消逻辑。[生成代码的智能体](async_lab.py) · [测试对照](results/cancel-async-tests.json)

### 用相同输入验证另一种实现

参考实现只启动 `max_concurrent` 个 worker，共用一个任务迭代器。每个 worker 调用下一份作业前都要等当前作业完成。迭代器的取值和函数调用之间没有 `await`，因此在同一事件循环上不会把同一个作业交给两个 worker。外层使用 `asyncio.TaskGroup`，退出时由任务组等待正在执行的 worker 完成清理。在同一镜像和同一组原始测试中，这份讲解用代码通过 6/6 项。[参考实现](run.py)

要自己重放，先取得固定版本的题目目录，在本作业目录运行下面的命令。第一次执行需要网络安装测试工具。`$TB_TASK` 应当指向 `cancel-async-tasks` 目录。分别挂载两份候选文件，可复用同一条验收命令。

```bash
docker run --rm \
  -v "$PWD/run.py:/app/run.py:ro" -v "$TB_TASK/tests:/tests:ro" \
  --entrypoint bash alexgshaw/cancel-async-tasks:20251031 -c \
  'pip install -q pytest==8.4.1 && cp /tests/test.py /app/test.py && pytest -p no:cacheprovider -q /tests/test_outputs.py'
```

**练习**　把并发上限改为 1，分别在第一项完成之前和之后取消。记录启动数、清理数、尚未开始的任务数。思考单纯检查程序退出码会漏掉哪些错误。

### 校验单题教学案例，再测试通用框架

同一个 3090 模型在单题示范中加入了异步清理检查。检查限制并发为 1，取消正在运行的任务，然后断言已经启动的工作完成了清理、队列中的下一项还没有开始。课程 dispatcher 对初版给出 0/1，对带单题指导的教学版本给出 1/1。[自检代码](check_cleanup.py) · [初版官方结果](results/async-initial-official.json) · [单题教学版官方结果](results/async-guided-official.json)

课程的跨题实验要求一个通用智能体。运行时将本目录的 `agentic_loop.py`、作业 3 的 `repository_solver.py` 复制到全新的 A5 起始代码 `src/`，由 dispatcher 提供题面、工作目录和截止时间。这个入口依靠现场的文件、指令和工具结果决定改动。上面针对异步取消的教学脚本单独保存在教程目录。[通用 A5 入口](agentic_loop.py) · [通用工作区工具](../03-mads-opt/repository_solver.py)

### 从干净目录启动跨题实验

在本作业目录运行以下命令。准备脚本从课程固定的 Terminal-Bench 提交中取题面和评分文件。模型运行目录中只有课程起始代码、通用工具与智能体；原始评分用例位于同级的宿主目录，直到评分时才由调度器挂载。

```bash
git clone --filter=blob:none --no-checkout https://github.com/laude-institute/terminal-bench-2.git terminal-bench-2
python3 prepare_terminal.py terminal-bench-2 tb-lab \
  cancel-async-tasks log-summary-date-ranges largest-eigenval distribution-search
cd tb-lab/starter_code
export TERMINAL_BENCH_DIR="$(cd ../tasks && pwd)"
bash evaluation_scripts/prepare_images.sh --tasks tb2
export A3_API_UPSTREAM=http://172.17.0.1:18311
export CS2680_MODEL_STANDARD=course-local
export CS2680_API_KEY=local-only
python3 evaluation_scripts/run_all.py --tasks tb2
```

网桥地址应与[作业 4 的本机设置](../04-mads-serve/README.md)一致。这组任务同时涉及并发取消、日志汇总和数值计算。通用智能体可以调用 `run_python` 在任务容器内运行刚生成的程序，用输出检查结果并重新编辑。工具只接收工作目录下的 Python 文件路径，运行时限制 CPU 时间，并在 Linux 进程中禁止新建网络套接字和启动外部可执行文件。[准备工具](prepare_terminal.py) · [执行器](check_program.py)

### 分析一次评分器自身的失败

在日志汇总题上，通用智能体检查了文件名和日志内容，在任务容器里生成分析程序，用 `run_python` 写出 `/app/summary.csv`，又读回了包含表头的 16 行。课程运行器给出零分。打开 `gradings/log-summary-date-ranges/verifier/test-stdout.txt` 后，可以看到安装 uv 时 HTTP/2 下载中断，接着出现 `uvx: command not found`。这一次评分没有执行题目的两个 pytest 用例。

为了查清 CSV 是否正确，从智能体自己的读取事件恢复这 16 行，在同一个官方镜像的新容器里挂入该文件，离线安装题目指定版本的 pytest，执行原始 `test_outputs.py`，两项都通过。保留两种结果，便于后来者区分下载依赖的问题和程序计算的问题。[官方结果、离线测试与文件校验值](results/log-summary-replay.json)

### 通用智能体再做并发取消题

给通用智能体接上容器内的 Python 执行工具后，用同一题面在新容器里重跑。轨迹中出现了 3 次运行 Python 的调用。模型在 310 秒后交卷，官方评分器实际执行了 6 项测试，全部通过，得分 1/1。上次通用版本仅通过 5 项，差在取消过程中的清理。这两次观测能说明新版独立完成过此题；要判断提升有多少来自执行工具，还需在固定条件下重复多次。[评分细目与调用统计](results/async-general-official.json)

四题连续运行还暴露了另一个问题。第二题生成的工具参数在一段长程序中间被截断。旧版把这段字符串原样发进下一次模型请求，服务端在解析历史消息时返回 HTTP 500，剩下两题当时都没有启动。修复后，日志保留原始参数，回传的历史改为合法 JSON，并请模型重发较短的调用。若模型接口重试后仍报错，当前题按已完成的状态交给评分器，然后继续领下一题。

另一种错误出现在图片题的一长串像素统计中。服务明确拒绝了超出上下文的请求，可以通过有界的历史恢复保住已经完成的操作。参见[上下文拒绝与真实服务复验](chess-lab/README.md#从-badrequest-找到具体原因)。

修复后从第二题重新开跑，三个独立沙箱在 47 分 43 秒内全部交给原始评分器。

| 任务 | 原始测试通过数 | 评分时的实际状态 |
| --- | ---: | --- |
| `distribution-search` | 0/4 | 模型调用报错，要求的 `/app/dist.npy` 缺失。 |
| `largest-eigenval` | 24/27 | 三项小矩阵速度测试失败。模型只创建了辅助脚本，评分用的 `eigen.py` 仍是起始实现。 |
| `log-summary-date-ranges` | 2/2 | 到时后，评分器读取模型已生成的结果，两项均通过。 |

本轮官方调度器记为 1/3。先前单独通过的异步取消题有独立记录。可以用最后一题练习区分两个事件：模型的最后一次调用超时，但沙箱里已写出的结果仍能通过评分。[逐题评分与结束原因](results/general-recovery.json)

从干净的分布题容器又做了一次通用智能体实验。压缩历史后，这次跑满了 32 轮，八次调用 Python，其中四次成功执行；模型把时间花在试探不同参数，仍未写出题目要求的数组文件，原始测试为 0/4。成功执行一个探索脚本和实际生成交付物，在日志里是两件能分别验证的事。[独立重跑](results/distribution-general-retry.json)

### 普通文件目录里怎样找输出

日志汇总题的原始镜像里只有 `/app/logs`，连 Git 命令都没有。依赖 `git grep` 的搜索工具在这种工作区无法查到文本。现在先判断是否在 Git 工作树中，普通目录用递归的字面量搜索；列文件时也能找到新生成、尚未加入版本管理的二进制结果。用 `file_info` 可以单独确认题目要求的路径、类型和字节数。在两个新建的无网络容器里，实际检查了深层目录、带空格的文件名、未跟踪文件、二进制大小及缺失文件提示。[两种工作区的检查结果](results/workspace-tools.json)

### 数值实验 · 两个方向的 KL 能同时等于 10 吗

先独立做一遍分布题，再看智能体为什么会在数值搜索上花掉几十轮。词表有 150,000 项，题目允许两个方向的 KL 与 10 相差最多 0.001。这里用自然对数。

从均匀分布出发，选一个单独的词，再选另外 $m$ 个词组成一组。把单个词的概率从 $1/V$ 改成 $m/V$，组内每个词的概率从 $1/V$ 改成 $1/(mV)$，其余词保持原值。两组交换了总概率，所有概率仍为正且总和为 1。计算正向 KL 时，两组分别贡献 $(m/V)\log m$ 和 $-(1/V)\log m$；反过来计算时，两项交换位置。两种结果都等于 $(m-1)\log(m)/V$。现在只需要为单调递增的一元函数找一个足够接近目标的整数。

在含有 NumPy 的环境中运行下面的代码。第一条命令用二分查找比较目标附近的两个整数；第二条从生成的数组独立计算两种 KL。

```bash
python3 numeric-lab/distribution.py dist.npy
python3 -c 'import numpy as np; p=np.load("dist.npy"); print(p.sum(), (p*np.log(len(p)*p)).sum(), -np.log(len(p)*p).mean())'
```

取 $m=127589$ 时，两个方向均约为 **9.999981211**。在官方任务镜像中新建容器，把数组写到题面指定的 `/app/dist.npy`，用离线安装的 pytest 8.4.1 执行原始测试，**4/4 通过**。这个手推解是教学参照，单独保存在 `numeric-lab/`，通用智能体的准备脚本只拷贝自己的工作区工具。[实现](numeric-lab/distribution.py) · [数组校验和、两项 KL 实测与测试结果](results/distribution-reference.json)

### 数值实验 · 10 阶以下的矩阵，时间花在哪里

课程的另一道题要求找出实方阵按模最大的特征值和对应右特征向量。矩阵不一定对称。例如，对于平面上的 90 度旋转，特征值为 $+i$ 和 $-i$，只保留实部就无法满足 $Av=\lambda v$。

教学实现沿用 NumPy 2.3.0 底层的 LAPACK 求解过程，直接取得复数特征值和向量，然后按模选取同一列。这样能量出高层接口的检查与类型转换对于小矩阵的开销。示例使用了 NumPy 的私有接口，附带普通 `numpy.linalg.eig` 回退路径。它在 3090 主机的 i5-13600KF **CPU** 上运行。

```bash
cd numeric-lab
python3 compare_eigen.py
```

每个阶数用同一批矩阵分别调用两个实现，交替执行顺序，并核对特征向量非零、特征方程残差和特征值的模。固定 CPU 4 后，2 阶矩阵的中位耗时从 9.37 降到 3.00 微秒，10 阶从 22.25 降到 15.71 微秒。首次不绑核运行原始题目测试为 25/27，两项速度测试未通过；把两个实现和测试一起固定在同一 CPU 核心后，连续三次均为 27/27。配对实验使用固定随机种子，这三次原始评分测试沿用题目自己的采样。这些是教学实现的本机测量。[实现](numeric-lab/eigen.py) · [配对计时代码](numeric-lab/compare_eigen.py) · [九个阶数和三次测量](results/eigen-reference.json)

### 把作业 4 的批处理概念用于调度题

两份请求各有 800 条，却最多只能共用八种张量形状。先从三条请求手算多余的解码步数，再用动态规划切分批次。第一份的填充率从 1.4363 降为 0.0503，第二份从 4.0430 降为 0.1369。两份计划满足公开模型的四项阈值，在官方镜像内通过原始测试 6/6。[完整推导与复现步骤](numeric-lab/batching.md)

**延伸阅读**　[Datawhale《Zero-to-SGLang》〈连续批处理与调度〉第 2.3 节](https://github.com/datawhalechina/zero-to-sglang/blob/deaa48bc6d8b3efe31e6038d1e313ee4b8f7ba45/course-material/ch/part2/第6章_ContinuousBatching与调度.md#23-不同长度的请求怎样一起计算)说明不同长度的请求怎样一起计算。给本题的三条请求画出填充位置，再检查换一种分组能省掉几步。

### 同一用户的三份资料该怎样合并

JSON、CSV、Parquet 各有 2 行。把字段和日期统一后，按来源优先级逐字段合并，得到 4 位用户和 3 项冲突。课堂参考程序在原版任务镜像内通过原始测试 3/3，三份输入的校验值均未改变。跟着虚构的「小林」记录手算一次，区分缺失、冲突和格式差异。[练习与原版镜像复现方法](data-merge/README.md)

### 选出三人都能参加的最早一小时

用半开区间处理会议边界，再逐分钟枚举。三份原始日历共有 20 个事件，五天合计只有两个合格的开始时刻，最早是星期三 11:00 UTC。参考程序生成的 ICS 通过原版测试 3/3。[排程推导、脚本与复现命令](calendar-lab/README.md)

### 让排版警告归零

原始 PDF 可以生成，却有七条文本超出版心的警告。保持页面设置和同义词表不动，让编译器逐次检验修改后的断行。课堂参考程序在 82 次编译后找到零警告正文，在原版任务镜像里通过原始测试 4/4。[中文实验与复现命令](typesetting-lab/README.md)

## 用同一套通用智能体跑四项系统任务

这组题分别交付批处理计划、日历、数据文件和排版正文。把它们放进同一批次，可以检查同一个工具接口能否处理不同的输出格式。下面四份课堂参考都用原始题目测试验证过，可在通用智能体交卷后对照，参考程序保存在教程目录。

| 题目 | 实际产物 | 课堂参考程序在原始任务镜像内的测试 |
| --- | --- | ---: |
| [推理批处理](numeric-lab/batching.md) | 两份逐请求 JSONL 计划 | 6/6 |
| [会议排程](calendar-lab/README.md) | 一份含三位参会者的 ICS | 3/3 |
| [多源合并](data-merge/README.md) | 一张 Parquet 表和一份 JSON 冲突报告 | 3/3 |
| [LaTeX 排版](typesetting-lab/README.md) | 只替换允许词语后的正文 | 4/4 |

按本章开头取回固定版本的题库。要复跑下文的四题成绩，使用 `--frozen-submission`，让准备脚本从当时的 [submission.zip](results/submission.zip) 安装 `src/` 和 `engine/`。四份题面和原版宿主评分文件分别放在 `tb-systems/tasks/` 的任务子目录中。智能体领题时只接收题面和该题自己的初始文件。

```bash
python3 prepare_terminal.py --frozen-submission terminal-bench-2 tb-systems \
  llm-inference-batching-scheduler constraints-scheduling multi-source-data-merger overfull-hbox
```

可以先在解压后的 `tb-systems/starter_code/src/agentic_loop.py` 找到 `solve_repository`，再看同目录的 `repository_solver.py`。历史版本允许查询 Git 差异和运行 Python。省略 `--frozen-submission` 会装入教程当前的实验代码，它在文件任务模式中移除了 `diff`，增加了文档编译等工具。比较两轮时要选定同一份代码。

在 `tb-systems/starter_code/` 内按本章的环境设置运行 `python3 evaluation_scripts/run_all.py --tasks tb2`。待宿主生成 `run_all_results.md` 后，保留模型服务，进入本章末尾准备的仓库题目录，再运行 `python3 evaluation_scripts/run_all.py --tasks a4`。两个目录各自保存评分结果。两次单独实跑的成绩可以对照，课程排行榜的双轮计时需要同一次服务启动下的连续运行。

想进一步检验这个工具接口，可在另一个新目录准备 12 题。这组题包括 Coq 证明、石墨烯拉曼光谱拟合、SQLite 查询优化、贝叶斯网络和票据整理。不同的题需要不同镜像，先按本章步骤核对镜像，再启动原版调度器。

```bash
python3 prepare_terminal.py terminal-bench-2 tb-math-data \
  prove-plus-comm regex-log chess-best-move raman-fitting query-optimize sparql-university \
  adaptive-rejection-sampler bn-fit-modify financial-document-processor reshard-c4-data \
  pytorch-model-cli rstan-to-pystan
```

### 十二道数学与数据题的实跑结果

同一套通用智能体在 RTX 3090 上跑了 47 分 47 秒。原版调度器收齐 12 条评分记录，整题通过 **0/12**。读这组结果时，先看检查有没有启动，再看产物通过了哪些检查。表里的分数是单题的 pytest 用例数。[完整评分、各题轮数与词元记录](results/math-data-agent-official.json)

| 题目 | 原始评分记录 |
| --- | --- |
| adaptive-rejection-sampler | 下载评分所需的 Python 3.13.9 时 TLS 连接中断，未运行 pytest。[R 采样实验](ars-lab/README.md)复现了环境差异，课堂实现经原版宿主评分通过 9/9 |
| bn-fit-modify、sparql-university | 两题的评分脚本均找不到 `uvx`，未运行 pytest。SPARQL 模型产物后来[断网复验通过 2/3](rdf-lab/README.md) |
| chess-best-move | 0/1，未交出着法文件；可对照[一步将死实验](chess-lab/README.md) |
| financial-document-processor、pytorch-model-cli、regex-log | 分别为 0/7、0/6、0/1。最后一题可对照[日志正则实验](regex-lab/README.md) |
| prove-plus-comm | 2/4；可用 [Coq 实验](proof-lab/README.md)定位证明与编译产物 |
| query-optimize | 5/6，性能检查失败；[SQL 实验](sql-lab/README.md)给出各版本的计时 |
| raman-fitting | 1/3；[拉曼光谱实验](raman-lab/README.md)对照模型输出、原始曲线和拟合参数 |
| reshard-c4-data | 评分报 1 个错误，数据集缓存中的配置与所请求的配置不符 |
| rstan-to-pystan | 1/6 |

有的任务镜像只安装领域工具。排版题中 `pdflatex` 可用，`PATH` 中却没有 `python3`。通用智能体的 `run_python` 优先选镜像自带的解释器，以便使用题目提供的依赖；找不到时再选调度器为当前 C 库挂载的可移植 CPython。同一段课堂程序在排版题通过 `/opt/agentpy/bin/python3` 算出 55，在合并题通过 `/usr/local/bin/python3` 算出 55，两次都经过同一个受限运行器。

跑完一批后，可用下面的命令从调度器原始输出生成摘要。它会对照整题判分、评分行和奖励文件，按任务记录 pytest 用例计数、CTRF 工具报告和有用量记录的模型回复数。以特征值题为例，pytest 的参数化用例为 24 过、3 败，而 CTRF 按三个函数汇总为 2 过、1 败。两者计数的单位不同，整题均判为失败。[三题实测摘要](results/general-recovery-metrics.json)

```bash
python3 summarize_terminal.py /path/to/completed/starter_code
```

### 四道系统题的通用智能体得分

四个干净环境使用同一份通用智能体，由原版调度器派题并回收结果。全批 647 秒，课程评分为 **1/4**。复核时先看评分日志末尾，确认 pytest 有没有启动，再判断能从这次结果中学到什么。[原版批次的奖励、工具调用和词元数](results/systems-agent-official.json)

| 题目 | 有用量记录的模型回复 | 原版评分器记录 |
| --- | ---: | --- |
| 会议排程 | 32 | 通过。结构、冲突和最早可行时间三项检查全部通过 |
| 推理请求组批 | 32 | 奖励 0。评分环境未能安装 uv，调用 uvx 失败 |
| 多源用户数据合并 | 17 | 奖励 0。评分环境未能安装 uv，调用 uvx 失败 |
| LaTeX 排版 | 32 | 奖励 0。评分环境未能安装 uv，调用 uvx 失败 |

读日志时可以搜索 `uvx: command not found` 和 pytest 的 `short test summary`。后三题都在测试启动前中断，这次批次无法据此判断模型产物能通过哪些用例。

**排程题在哪一轮已经答对？** 第 11 轮，模型读回了自己写出的完整日历文件：三位参会者，2024 年 1 月 17 日 11:00–12:00 UTC。第 18 和 30 轮读回的内容相同。把第 11 轮读回的文本恢复成标准 CRLF 换行，再交给全新容器中的原版评分器。第一次卡在下载评分依赖，第二次用相同文件通过 3/3。首次完整读回距开始约 130 秒，正式轨迹到 243 秒、32 次模型回复才结束。两者相差 113 秒；要衡量提前停止策略能实际节省多少，仍需在另一批任务上运行该策略。[逐轮读回的哈希与两次复评分](results/calendar-early-replay.json)

**合并题的零分能说明程序有错吗？** 取出模型第 6 轮创建的 `merge_users.py`，核对轨迹中随后没有修改它的操作。在全新同款容器里断网运行这份程序，它报告合并了 4 位用户，发现 3 处字段冲突。随后接通评分依赖所需的网络，原版评分器检查文件是否存在、合并值和冲突记录，三项全部通过。这次独立复验解释了为什么要保留模型产物，也方便与正式批次的奖励 0 并排阅读。[候选程序校验值、运行输出和独立评分](results/merger-agent-replay.json)

**另外两道题的模型改动通过了哪些检查？** 从各自第 4 轮取出模型对主要文件的唯一一次成功编辑，在各自的全新原版镜像中复现。组批题先执行修改过的 `baseline_packer.py` 生成计划，排版题使用改过的 `input.tex`。预先备好与课程相同的 Python 3.13.9、pytest 8.4.1 和 CTRF 插件 0.3.5，断网直接执行原题测试文件。[两题逐项结果和候选文件校验值](results/batching-tex-agent-replay.json)

- **组批通过 5/6。** 第一个请求桶的实际成本为 2,483,023,679,002，上限为 300,000,000,000。后面几轮模型搜索了多组参数，辅助程序只打印搜索结果，交给评分器的计划仍超标。跟做时把选中的参数写回计划文件，再从磁盘重读并重新计算成本。
- **排版通过 2/4。** 文档能编译，但日志里仍有第 5–6 行超宽 0.10312 pt 的警告。另一项检查发现模型使用了同义词表以外的替换。跟做时同时检查编译日志和改词范围，才能知道页面排版和文件约束是否都已满足。

### 分开复核参考程序和评分环境

单独执行 `pytest` 可以检查算法。要连课程宿主评分入口一起验证，可在已经备好四题的机器上运行下面的命令。需要宿主 Python 3.11 或更新版本、Docker、原始任务镜像；排版镜像还需通过 `--portable-python` 提供可在其 Linux 环境运行的 CPython。每道题进入一个全新容器，参考程序先生成输出，然后宿主执行原始 `grade_tb.sh`。原版 `test.sh` 会在容器中下载自己的评分依赖，网络与超时也会影响该次奖励。

```bash
python3 grade_reference.py constraints-scheduling /path/to/tb-systems calendar-grade
python3 grade_reference.py overfull-hbox /path/to/tb-systems tex-grade \
  --portable-python /path/to/portable_python
```

先查 `reference.log` 判断参考程序能否生成文件，再看 `grading/verifier/test-stdout.txt` 查找是否执行到了测试，最后用 `result.json` 核对宿主读到的奖励。每个输出目录都是一次运行，复跑请使用新目录。通用智能体的实验使用上面的原版调度器独立运行。

四份课堂参考也分别走过了这个宿主入口。首次运行只有会议排程取得奖励 1。另三题的评分容器下载 uv 0.9.5 失败，日志最后显示找不到 `uvx`，pytest 尚未启动。保持参考程序、原版评分脚本和镜像不变，分别在新容器中重试一次，三题都取得奖励 1。最终四份参考各自有一次完整通过；首次结果为 1/4，不能将重试合成一个通用智能体的 4/4 批次成绩。[原始评分器校验值、各次奖励和 pytest 计数](results/system-reference-host-verifier.json)

四道系统题和十二道扩展题的镜像已在 3090 主机上逐个用 `docker image inspect` 核对，全部是 `linux/amd64`。准备离线实验机时，可用清单中的镜像名和本地配置 ID 对照；Docker 显示的单镜像大小含共享层，不能简单相加当作新增磁盘用量。再让受限的 Python 执行器在每个镜像的默认工作目录计算 0 到 10 的和，16 次都得到 55。10 个镜像使用自带 Python，另 6 个使用调度器挂入的 Python。15 个镜像的工作目录是 `/app`，Coq 镜像使用 `/workspace`。[16 个镜像的版本、运行目录和实测解释器](results/system-math-image-inventory.json)

数学题的工作目录随镜像变化。Coq 题把证明放在 `/workspace`。打开原稿，观察 `Qed.` 拒绝未完成的证明，再逐步补上归纳和两个重写引理。课堂参考证明经原始宿主评分 4/4。让通用智能体从原稿开始，四种工具策略均只通过 2/4。跟着轨迹查看为什么模型找到了引理，依然没能生成编译产物。[自然数加法交换律实验](proof-lab/README.md)

国际象棋题只提供一张棋盘图。先试着找出白方的一步将死，再用逐格识别和合法着法枚举核对是否还有第二个答案。课堂参考获得原版宿主奖励 1，教程还保留了通用智能体未交出文件的过程，以及视觉模型两次都漏掉双方国王的原始回复。[从棋盘图找全白方的一步将死](chess-lab/README.md)

WordNet 题演示怎样读 SQL 性能评分。模型把同一查询从 112 秒缩短到约 0.33 秒，完整对照的 500 行和八个列名都吻合，仍只通过 5/6。再根据执行计划延后字符串联接并缩小窗口排名范围，课堂改写通过原版宿主的 6/6。[三个查询版本与逐步复验](sql-lab/README.md)

## 用同一份作业 5 代码接收仓库修复题

作业 5 的第二轮会交给智能体代码仓库。这里选 Navidrome 的换行符问题：Windows 日志应该使用 CRLF，还要正确处理回车和换行分别落在两次写入中的情况。同一问题在[作业 4 的单题实验](../04-mads-serve/README.md)中测过。在作业 5，智能体只看到一个移除了旧提交的工作树，调度器会在交卷时从容器取得最终改动。整个过程沿用作业 5 的入口和 `done()`。

从本作业目录运行以下命令，准备一份独立的宿主目录。只选公开题 24 可以缩短单卡复验时间。程序从源码包恢复的 `src/` 和 `engine/` 与系统题批次相同。

```bash
A5_LESSON="$PWD"
lab=$(mktemp -d)
tar -xzf "$A5_LESSON/../../../.course-cache/assignments/assignment5.tar.gz" -C "$lab"
cd "$lab/assignment5/starter_code"
unzip -oq "$A5_LESSON/results/submission.zip"
python3 - <<'PY'
import json
from pathlib import Path
p = Path("evaluation_scripts/agent_task_input.json")
tasks = json.loads(p.read_text())
keys = ["24"]
assert tasks["24"]["repo"] == "navidrome/navidrome"
p.write_text(json.dumps({key: tasks[key] for key in keys}, indent=2))
Path("dispatcher/student_name.json").write_text(json.dumps({"first_name": "Course", "last_name": "Lab"}))
PY
bash evaluation_scripts/prepare_images.sh --tasks a4
```

原版准备脚本会生成 `cs2680-a5-nohist:<instance_id>` 镜像，并将构建所用的基础镜像和去历史脚本校验值记入镜像标签。本机对该镜像执行 `git rev-list --count --all` 得到 1。配置本章使用的模型代理和密钥后，在刚准备的目录执行 `python3 evaluation_scripts/run_all.py --tasks a4 --limit 1`。读日志时分别确认领题镜像、最后一次源码差异和宿主评分；仅看到模型回答无法证明修复已经进入工作树。


### 一份已成功应用的补丁，为什么连换行测试都没有跑到？

在 3090 主机上用四个 CPU 线程运行 Qwen3.6-35B-A3B，本题取得了 26 次带用量的模型响应，累计 158,224 个输入词元和 2,313 个输出词元。最后一次请求超时，智能体退出后，框架仍通过 `done()` 交卷。课程计时 1,330 秒，宿主另用 3 秒评分，必过项为 **0/1**。[单题轨迹摘要与补丁校验值](results/navidrome-repository-round-35b.json)

可以从评分目录倒着查原因。在 `gradings/24/apply.log` 里，两个 Go 文件均成功应用补丁，补丁共 2,392 字节。再查 `gradings/24/run-script-stdout.txt` 和 `run-script-stderr.txt`：编译器发现 `log/formatters.go` 第 13 和 19 行重复声明了 `CRLFWriter`，调用处也无法将 `io.Writer` 转为该类型。因此 `output.json` 中的测试列表为空。比较这三处记录，可以分清模型请求超时、框架完成交卷和 Go 编译失败分别发生在哪一步。

复盘时先在工作树搜索 `CRLFWriter` 的全部声明和调用，画出写入器的构造与使用关系；让日志包编译通过后，再把一组输入拆成两次写入，检查前一段末尾的回车能否与后一段开头的换行配对。可用作业 4 的同题通过记录作对照。

### 换五个仓库复验同一套代码

要让同一份代码处理不同语言的仓库，在新的实验目录将 `keys` 设为 `["24", "7", "12", "14", "22"]`，准备镜像后运行 `python3 evaluation_scripts/run_all.py --tasks a4`。这五题分别检查 Windows 日志换行、终端表格列宽与脚注、Markdown 编辑保留目录元数据、浏览器版本更新提示，以及语音广播播放状态。收齐结果后，运行 `python3 "$A5_LESSON/summarize_terminal.py" "$PWD"`，逐题核对提交的补丁字节数、宿主必过项、模型用量和结束原因。[双轮通用的汇总工具](summarize_terminal.py)

这一批在 RTX 3090 上使用 Qwen3.8-27B，五道仓库题通过 **4/5**，从开跑到最后一题交卷用时 **11 分 44 秒**。逐文件核对两次实跑的工作目录，四道系统题与五道仓库题使用的 `src/`、`engine/` 共 10 个文件均与归档一致。五个仓库镜像的工作树干净，HEAD 均等于题目指定提交，每个镜像只有一个可达提交。[原版宿主判分、计时与补丁指纹](results/repository-five-3090.json) · [镜像、源码起点与提交包指纹](results/repository-five-inputs.json)

| 公开题号 | 行为 | 宿主必过项通过数 | 交卷前用时 |
| ---: | --- | ---: | ---: |
| 24 | Windows 日志换行 | 1/1 | 143 秒 |
| 7 | 终端表格列宽与脚注 | 3/3 | 151 秒 |
| 12 | Markdown 编辑保留目录元数据 | 13/13 | 140 秒 |
| 14 | 浏览器版本更新提示 | 0/32 | 101 秒 |
| 22 | 语音广播播放状态 | 156/156 | 149 秒 |

五题各有 32 次带用量的响应，均达到轮数上限。可以先遮住通过数，试着只用这个停止原因预测哪题失败。揭开结果后再看第 14 题的 `gradings/14/apply.log`：1,217 字节的补丁已应用到 `configfiles.py`。随后 pytest 在收集测试时尝试访问 `configfiles.VersionChange`，模块没有提供该名称，测试用例实际执行数为零。宿主记录 0/32 的原因在这里。第 22 题同样用满轮数，留下的补丁却通过了全部 156 项检查。

### 在同一个模型进程上连续跑两轮

这次在一张 RTX 3090 上保持 Qwen3.8-27B 运行，先跑四道系统题，再跑五道仓库修复题。开始前，把两个工作目录里的 `src/` 和 `engine/` 共十个文件逐一与同一份提交包比对。每轮前后都检查 Linux 启动标识、模型服务进程号和进程启动时刻。两个目录共同调用的进程在这期间持续运行。[两轮计时、宿主评分及进程指纹](results/paired-rounds-3090.json)

| 轮次 | 整题通过 | 从启动到该轮最后一次交卷 | 怎样核对 |
| --- | ---: | ---: | --- |
| 系统题 `tb2` | 1/4 | 10 分 38 秒 | 会议排程通过 3/3。另三题在准备评分依赖时未能启动 pytest，其中排版题评分在 361 秒后超时。 |
| 仓库题 `a4` | 4/5 | 11 分 33 秒 | 依题号 24、7、12、14、22，宿主必过项分别通过 1/1、3/3、13/13、0/32、156/156。 |

复现时，按本章前面的命令用 `--frozen-submission` 准备系统题目录，再从同一提交包准备仓库题目录。先运行 `--tasks tb2`，等调度器收齐评分后，保持模型服务运行，再切换目录运行 `--tasks a4`。表中计时分别止于各轮最后交卷，此后宿主仍需完成评分。

可以打开结果文件，逐题比较本次和先前单独运行的记录。系统题的 138 次工具调用在轮次、工具名、参数和错误标记上全部一致；仓库题的五份最终补丁也各自具有相同的 SHA-256。再查系统题每一项的 `pytest_counts`，可以辨认哪些产物实际经过了测试。独立重测得到的用例通过数保存在前面的系统题实验中。
