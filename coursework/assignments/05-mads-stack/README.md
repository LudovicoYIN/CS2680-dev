# 作业 5：Mads-Stack：优化完整技术栈

[学习目录](../../README.md)

## 资料

- 作业说明：[中文版](../../../doc/zh-doc/assignments/assignment5.html) · [英文原版](../../../doc/origin-doc/assignments/assignment5.html)
- [中文起始代码指南](../../../doc/zh-doc/assignments/assignment5-starter.html)
- [原版起始代码包](../../../doc/origin-doc/assignments/assignment5.tar.gz)
- 作业讲解课件：[中文版](../../../doc/zh-doc/slides/assignment5.html) · [英文原版](../../../doc/origin-doc/slides/assignment5.pdf)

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
