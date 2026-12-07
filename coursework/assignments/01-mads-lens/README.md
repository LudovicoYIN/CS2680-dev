# 作业 1：Mads-Lens：观察智能体运行

[学习目录](../../README.md)

先在[第一章](../../../book/chapter-01/README.md)做出观察台，用[第三章](../../../book/chapter-03/README.md)的两条调用边核对父子关系。录制作业时，按[第五章](../../../book/chapter-05/README.md)的暂停表指给观众看文件回执和委派回执。

## 资料

- 作业说明：[中文版](../../../doc/zh-doc/assignments/assignment1.html) · [英文原版](https://cs2680.seas.harvard.edu/assignments/assignment1)
- [第 05 讲：作业 1 经验分享](../../lectures/05-assignment-1-student-sharing/README.md)

## 动手实验 · 跟踪一次文件读取，再恢复同一会话

**学完后能做什么**　看到模型发出的工具请求，找到对应的执行结果，并解释为什么第二轮能回答第一轮读到的问题。

### 准备一条能核验的线索

在本作业目录打开终端，创建一个小项目。例子中把编号写进文件，第一次提问只给文件名。这样，回答与文件是否一致是可以检查的。

```bash
mkdir -p demo
printf '%s\n' 'Temperatures use celsius. Batch identifier is ORCHID-47.' > demo/README.md
python3 lens.py demo
```

服务使用 Python 3.9 及以上版本和路径中的 Claude Code CLI。打开浏览器访问 `http://127.0.0.1:8765`。在工作目录栏填 `.`。如果在另一台机器上启动服务，可以用 SSH 本地转发连接该机的回环端口。

### 读懂事件流

发送 `Read README.md with the Read tool and reply with the batch identifier.`。先看名为 Read 的折叠项，再看最终文本。Read 的输入给出文件路径，返回内容带有编号。界面用工具调用 ID 把两条事件配成一组。CLI 按行输出 JSON，浏览器按换行切分数据，因而一条事件即使被拆成两个网络包，也能完整显示。

**延伸阅读**　[Datawhale《Hello-Agents》第 4.2.2 节](https://github.com/datawhalechina/hello-agents/blob/c52b39dc875ca67b973dfbb3ffa8b9b675654e77/docs/chapter4/第四章%20智能体经典范式构建.md#422-工具的定义与实现)演示如何定义和执行工具。对照本次读取，在事件流里分别指给同伴看：哪个字段传入文件路径，哪条回执带回了文件内容？

再发送 `What was the batch identifier? Answer from the previous turn.`。本次 3090 实验首轮用了 5.1 秒、2 轮模型交互，续聊用了 2.7 秒、1 轮。两次都回答了 ORCHID-47。服务从首轮事件中取得 session ID，在第二次启动 CLI 时传给 `--resume`。界面显示的美元数来自 CLI 的估算，本机实验没有测量电费。[浏览器实测记录](results/browser.json) · [会话截图](results/session.png) · [浏览器实录，7 秒](results/walkthrough.webm)

把目录改成 `../` 再发送，浏览器会显示 400。后端解析目录的真实路径，并检查它是否落在启动时指定的练习目录内。这个目录检查只限制启动位置。做不熟悉的项目时，应在独立练习环境中运行 CLI。

### 用 3090 复现本次实验

先按[作业 4 的步骤](../04-mads-serve/README.md)启动本地模型。以下环境变量只作用于这次实验。课程账号模式可直接使用前面的启动命令。

```bash
export CLAUDE_BIN=/path/to/claude
export CLAUDE_CONFIG_DIR="$PWD/.claude-lab"
export ANTHROPIC_BASE_URL=http://127.0.0.1:18309
export ANTHROPIC_API_KEY=local-only
export CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
export LENS_MODEL=course-local
python3 lens.py demo
```

实测 CLI 版本为 2.1.336。第一次试用默认配置时，模型模板拒绝了系统消息的位置，CLI 反复重试。我们在这个本地模型配置中启用 `--bare` 并显式指定简短的系统指令，随后从事件流看到了真正的 Read 调用和返回值。排查时可先在终端使用相同参数，并加上 `--output-format stream-json --verbose` 观察最后一条事件。

**练习**　新建会话，在另一个文件中写入不同编号。尝试在提问中省略文件名，记录这次多了哪些工具调用，再解释耗时变化。[网页实现](lens.html) · [CLI 启动与流式转发](lens.py)

宽屏右侧的工具目录可以直接跳到某次调用，并展开上级节点。页面下方可以选择本地 JSONL 文件回放，文件内容由浏览器读取。演示视频中前两次提问来自实时 CLI，最后的嵌套 Agent → Read 使用合成事件检查展开、跳转和失败状态。

[带中文讲解字幕的浏览器演示，约 36 秒](results/lesson.mp4) 剪去了等待模型响应时的静止画面，保留了客户端显示的真实耗时。视频展示了同一目录内的两次真实提问、调用详情和会话 ID。页面自动折叠上一轮，可以点击目录回到其中的 Read。演示还将首轮事件保存为 JSONL，重新打开后核对了相同的文件内容。结尾用标明来源的合成事件演示两级树和工具错误。

## 实验二 · 让智能体修复一份真实测量报告

[练习目录](latency-exercise)带有从作业 4 提取的两组实测首字耗时。程序需要输出每组中位数。先从本作业目录复制练习，这样每位读者都有自己的初始版本。

```bash
mkdir -p demo
cp -R latency-exercise demo/latency-exercise
(cd demo/latency-exercise && python3 -m unittest -v)
python3 lens.py demo
```

页面里的工作目录填 `latency-exercise`，发送这条任务。

> 这个小程序汇总 3090 的首字耗时。请阅读 report.py 和 test_report.py，修复中位数计算，使奇数、偶数和空样本三种情况都符合测试要求。只修改 report.py，最后用中文说明原来的错误。

编辑前 4 项测试通过了 3 项。有意思的是，使用真实缓存数据的断言已经通过：中间两个观测值很接近，只保留三位小数会掩盖取错位置的错误。手算一组有意拉开间距的数据更容易看出问题。把 `[2, 4, 16, 8]` 排序后，正确的中位数是 6；程序此前返回 8。

实跑后从终端核对，只有 `report.py` 发生变化，同样的 4 项测试全部通过。`python3 report.py` 分别输出缓存开启 0.491 秒、关闭 2.037 秒。在会话观察台定位修改调用，把其中的新旧代码与本地差异对照，就能判断模型是否真的改了计算方法。[前后测试输出](results/latency-tests.json)

这次浏览器自动验收在等待最终回复时超过了 300 秒。Claude Code 的会话文件保留了成功的 Edit 调用，可以直接对照替换前后的公式。终端测试结果单独保存。[这次会话的编辑记录](results/latency-edit.json)

### 从工具记录走到测试结论

[完整中文演示，2 分 58 秒](results/lesson-full.mp4) 有 8 个章节、合成中文旁白和可切换字幕。前 25 秒展示文件读取与续聊。第 25 秒至第 59 秒展示主智能体委派读取、子智能体的工具结果和主会话续聊，随后进入中位数练习。最后 21 秒录下实际点击「发送」、CLI 返回 401，以及打开真实失败事件节选的过程。先暂停视频手算四个数，再跟着记录回答三个问题。

1. 第一次 Read 为什么失败？比较两次调用的绝对路径和错误消息，区分找错目录和源码缺失。
2. Edit 改了哪一行？从目录点开 Edit，把替换前后的公式分别应用到偶数、奇数样本。[编辑截图](results/latency-edit.png)
3. 谁验证了修复？模型尝试用 Bash 运行测试时需要授权。最后的 4/4 由终端独立复核得到，视频分别展示了这两份记录。

想自己操作，可以把[会话记录节选](results/latency-excerpt.jsonl)下载后拖到页面的文件选择框。节选保留了八组真实调用的参数、结果和错误标记，工作目录和事件 ID 已匿名化。由于只包含节选，页面会显示「事件流无结束记录」。工具结果按原文展示，助手回答支持 Markdown 标题、列表、加粗和代码块。页面随附 markdown-it，可离线回放。

另一次浏览器实测向 3090 发出读取请求并要求用粗体回答。页面中实际生成的 `strong` 元素内容为 `ORCHID-47`，工具目录里有一次 Read。[真实浏览器检查结果](results/markdown-live.json)

## 实验三 · 读懂一次鉴权失败

在 3090 上启动独立的本地模型服务，并让 Claude Code 使用与服务端不同的临时课堂密钥。点击「发送」后，页面记录了模型服务返回的 `401 Invalid API Key`。这次 CLI 的结束事件同时带有 `subtype: success` 和 `is_error: true`。判断这轮任务是否成功，应读取后者。随后到达的进程退出通知只说明 CLI 退出异常，页面需要保留已经收到的错误详情、耗时和轮数。[实跑截图](results/cli-failure.png) · [修复前后状态](results/cli-failure.json)

下载[真实事件节选](results/cli-failure.jsonl)，用「回放本地 JSONL 事件文件」打开。先看回复中的 401，再看结束状态的「失败」和「1 轮」，最后核对「发送」按钮可以再次使用。节选保留了助手回复、结构化结果和进程退出通知。

## 保存可以复核的 Claude Code 会话

课程按工作目录归档 Claude Code 会话。浏览器下载的事件流适合回放一次交互，CLI 项目目录还能保留同一练习的多次运行。下面的命令从实际运行 Claude Code 的练习目录执行，使用 Python 生成对应的目录名，将归档写入当前目录。若为课堂实验单独设置了 `CLAUDE_CONFIG_DIR`，命令会使用该配置。

```bash
slug=$(python3 -c 'import os, re; print(re.sub(r"[^A-Za-z0-9]", "-", os.getcwd()))')
projects="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/projects"
tar -czf assignment1-sessions.tar.gz -C "$projects" "./$slug"
tar -tzf assignment1-sessions.tar.gz
```

这次把实时读取、中位数编辑、本地鉴权失败和真实子智能体实验合在一份私有归档里。5 个项目目录共有 20 份 JSONL 会话文件，其中包括独立的子智能体会话。逐一读取归档中的常规文件并与来源的 SHA-256 比对，全部一致。公开教程保留计数和文件摘要，完整归档供本地复核。这里记录的是练习与演示会话。[归档校验记录](results/session-archive-check.json) · [课程原版归档说明](https://cs2680.seas.harvard.edu/computing/claude-code#export)

### 子任务结束时，主任务还在运行吗？

观察[课堂构造的七行事件](results/nested-classroom.jsonl)。第三行有一个 `parent_tool_use_id`，指向上一行的 Agent 调用。因此 Read 和子任务的文字应出现在 Agent 卡片内。第五行是带父调用标识的子任务结束通知。主任务的耗时和轮数到第七行才确定。将整份文件加载到页面，展开 Agent 和 Read，可以核对编号 `COURSE-18`、两层调用目录，以及最终显示的 1.2 秒和 2 轮。删除最后两行再回放，页面应该显示「事件流无结束记录」。

逐段发送这七条构造事件时，子任务结束后页面仍显示「运行中」，下一次提交使用主会话 ID 恢复。这项回归检查也适合在改动页面时重复做。

### 在本地模型上委派一次真实读取

在 [完整演示](results/lesson-full.mp4) 的第二章先看右侧工具目录。主智能体发出 `Agent(course-reader)`，子智能体才调用一次 `Read`。读取结果是 `JADE-2525F1`，与实验文件逐字符一致。随后在原窗口只问「刚才的编号是什么」，1.5 秒后得到同一编号，第二轮工具调用数为零。父、子会话记录里的模型名均为 `course-local`，推理运行在同一台 3090 上。第一轮实测 96.2 秒，包含本地接口重试的时间。视频剪去了等待。

要重做这个实验，先按上文设置 `CLAUDE_BIN`、独立的 `CLAUDE_CONFIG_DIR`、`LENS_MODEL` 和本地 API 密钥。在本作业目录执行下面的命令，新编号会写入文件。保留第一个终端，在第二个终端启动观察台。

```bash
# 终端一：本地模型监听 18309，临时适配器监听 18790
mkdir -p demo
python3 -c 'import secrets; print("Batch identifier: JADE-" + secrets.token_hex(3).upper())' > demo/sample.txt
python3 local_messages.py --model-port 18309 --port 18790
```

```bash
# 终端二：使用同一份本地模型，给子智能体开放 Read
export ANTHROPIC_BASE_URL=http://127.0.0.1:18790
export CLAUDE_CODE_SUBAGENT_MODEL="$LENS_MODEL"
python3 lens.py demo --reader-demo
```

输入「只委派一次，请让 course-reader 读取当前目录的 sample.txt 并返回批次编号。你自己不要读文件。」先展开 Agent，再展开里面的 Read，核对磁盘上的编号。续聊时只问「刚才的编号是什么」，观察工具目录是否多了条目。在这次实跑中，`Read` 的 `parent_tool_use_id` 指向主会话的 Agent 调用，工具结果的 `tool_use_id` 又指向这次 Read。两轮都可以单独在页面中回放。节选保留实际工具参数、结果及耗时，目录与调用标识做了替换。两份记录使用同一个主会话化名，可以对照最后一行的 `session_id`。[首轮父子调用](results/nested-live-turn1.jsonl) · [第二轮续聊](results/nested-live-turn2.jsonl)

如果没看到子调用，先看 CLI 初始化事件的 `tools`。本次使用 Claude Code 2.1.336，启用 `--bare` 时虽然列出了子智能体定义，主智能体实际只有 Read 工具。切到 `--reader-demo` 后才出现 Agent。另一个问题是本地 Qwen 模板要求系统消息排在最前：非精简模式会发送多段系统说明，直接连接时收到了 HTTP 500。随附的适配器把系统说明按原顺序合在请求开头，并流式转发本机模型响应。可从工具目录和实际文件内容验证整条路径。[适配器源码](local_messages.py)
