# 第一章　从一次模型回答，到一个智能体系统

对应哈佛 CS2680 第 1 讲「课程导论」，衔接实践项目一 Mads-Lens。本章用两段真实会话练习读运行记录。只看讲义就能完成观察；想复查每个字段，可以打开随书记录。阅读本章无需 GPU。

## 1.1 它怎么知道文件里的编号？

有人在练习目录里放了一份 README，里面有一个批次编号。他只给 Claude Code 文件名，要求读文件并报告编号。接着他在同一个会话里追问：“刚才的编号是什么？”两次回答都是 `ORCHID-47`。先看下图，找出两次回答之间最值得留意的差别。

![会话观察台显示首轮回答前有一次 Read，追问时直接出现回答。](../../coursework/assignments/01-mads-lens/results/session.png)

图 1　同一个会话的两轮交互。上半段是追问输入框，下半段按时间顺序显示两次请求。先沿着下半段从上往下读。

首轮有一项可展开的 `Read`，第二轮直接出现了回答。只看最后两句，很容易把这两次交互理解成两次相同的计算。工具记录让我们看见，第一次回答用到了环境中的文件，追问则沿用了同一会话里的信息。

**停下来想一想。** 如果只拿到这张截图，你能证明第一次打开的是哪条绝对路径吗？截图里折叠了工具参数。要回答这个问题，还得查实际读取请求。下一节我们换一段保留了参数的记录。

## 1.2 谁决定读文件，谁真正执行了读取？

这次把任务交给一个子智能体。练习文件也换成了 `sample.txt`。打开[首轮事件记录](../../coursework/assignments/01-mads-lens/results/nested-live-turn1.jsonl)，每一行都是一个事件。先遮住最后的回答，找出编号第一次进入会话的位置。

| 顺序 | 事件里能找到什么 | 由此能知道什么 |
| --- | --- | --- |
| 1 | 主会话发出 `Agent` 请求，ID 为 `call-reader` | 主智能体要求子智能体读取文件。委派指令里只有任务描述。 |
| 2 | 子智能体发出 `Read`，ID 为 `call-read`，文件路径以 `sample.txt` 结尾 | 模型已经选定工具与参数。这一行还没有文件内容。 |
| 3 | `tool_result` 指向 `call-read`，内容含 `JADE-2525F1` | 读工具已返回文件内容。编号在这里首次出现。 |
| 4 | 另一条 `tool_result` 指向 `call-reader`，随后主会话回答 | 子智能体的报告回到了发起委派的那次调用。 |

要把几行连起来，有两种关系可查。`tool_use_id` 把一次执行的结果配回请求；`parent_tool_use_id` 则说明这个事件属于哪次委派。表中第 3 步的工具结果同时携带这两种信息。只按事件相邻的顺序配对，遇到两个同时工作的子智能体就容易认错。

**画一张系统草图。** 浏览器显示过程；Claude Code 的运行框架维护会话，把工具请求交给工具执行，并把结果送回模型；本地模型服务在 RTX 3090 上完成推理；文件来自练习目录。把文件名换错，优先查看请求参数和工具返回；如果服务拒绝模型请求，先查服务连接和凭据。一个最终回答横跨了这些组件。

原课导论把智能体放进从运行框架到模型服务、再到硬件的系统层次里。想自己用 Python 实现“选择动作、取得观察、继续推理”的循环，可接着读 Datawhale 的 [Hello-Agents 第四章，ReAct 小节](https://github.com/datawhalechina/hello-agents/blob/main/docs/chapter4/第四章%20智能体经典范式构建.md)。

## 1.3 回答正确以后，还要衡量什么？

回到图 1。两轮都答对，读者的等待却不同。第一次完成文件读取用了 5.1 秒，追问用了 2.7 秒。下面列出界面显示的指标。想核对原始数字，可打开[浏览器实测记录](../../coursework/assignments/01-mads-lens/results/browser.json)。

| 同一会话 | 答案 | 界面报告轮数 | 用时 |
| --- | --- | ---: | ---: |
| 指定 README 并要求读取 | ORCHID-47 | 2 | 5.1 秒 |
| 追问刚才的编号 | ORCHID-47 | 1 | 2.7 秒 |

能从中读出的结论是：这一次追问少了工具读取，端到端用时也更短。要估计读取本身用了多久，还得记录工具开始和返回的时间。直接把 5.1 减去 2.7，会把两次请求的提示长度、推理和调度差异一起算进去。CLI 显示的美元估算也不能用作这张卡的实际电费。

**再看一次失败。** 我们给本地模型服务传入了错误的练习凭据。[失败记录](../../coursework/assignments/01-mads-lens/results/cli-failure.jsonl)的最后几行同时出现了 `subtype: "success"`、`is_error: true` 和 HTTP 401。要是界面只读取第一个字段，就会把失败标成成功。检查错误标记和结果正文，才能看到这一轮在鉴权处就已经终止。

**自己判一次。** 假设一个版本更快返回 401，另一个版本慢两秒却答对编号。你会选哪一个？先定义任务成功的条件，再比较成功任务的等待时间。原课后半段还会测吞吐和缓存。到了那时，仍要把引擎指标和用户交给智能体的整项任务联系起来。

把同一个问题放大到二十项仓库修复任务。我们的单卡基线用 112 分 12 秒解出 7 题，另一种解码配置用 77 分 31 秒解出 5 题。如果你要在 90 分钟内返回整批结果，后者能赶上；如果你有两小时而希望多修好几个仓库，这次实跑会支持前者。这里既要记录交卷时间，也要保留宿主的逐题判分。到第四个实践项目，你会亲自比较这两个指标。[同批二十题的配置和评分](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/assignments/04-mads-serve/README.md)

## 1.4 动手还原一次运行

准备[首轮记录](../../coursework/assignments/01-mads-lens/results/nested-live-turn1.jsonl)和[追问记录](../../coursework/assignments/01-mads-lens/results/nested-live-turn2.jsonl)。用文本编辑器就能检查。下面的命令可从仓库或离线包的根目录运行。

```bash
cd coursework/assignments/01-mads-lens/results
grep -n 'JADE-2525F1' nested-live-turn1.jsonl | cut -d: -f1
grep -c '"type": "tool_use"' nested-live-turn2.jsonl
```

1. 写下第一条命令返回的**最小行号**。回到那行，记录工具结果对应的请求 ID，再到上一行找出文件路径和父调用 ID。
2. 在两份记录中各找一个 `session_id`，核对它们是否相同。第二条命令统计追问记录中含工具请求的行数。计数为零时，grep 正常打印 0，并以状态码 1 退出。
3. 假设你在设计观察台。给一次尚未返回的 Read 和一次已经返回 401 的运行分别写一个状态标签，并指出什么事件会让标签改变。

**完成后核对。** 首次出现编号的是第 4 行；读取请求是 `call-read`，文件是 `/course/demo/sample.txt`，父调用是 `call-reader`。两轮的会话标识相同，第二轮工具请求行数为 0。工具请求发出后可显示“读取中”，等匹配的结果到达再更新；运行结束时若结果带错误标记，应显示失败及原因。这两类状态发生在不同层次。

**接入原作业。** Mads-Lens 要求你做出一个能驱动 Claude Code 的网页。下一讲学习在终端取得实时事件流，再逐步把这些事件呈现在网页上。可以先对照[原题要求](https://cs2680.seas.harvard.edu/assignments/assignment1)，或打开[实战教程](https://github.com/LudovicoYIN/CS2680-dev/tree/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/assignments/01-mads-lens)，在[实录](../../coursework/assignments/01-mads-lens/results/lesson-full.mp4)的 0:25–0:59 观察真实委派。本章的 3090 运行采用本地模型；校内原题使用学校提供的 Claude Code 登录环境。

原课对照：[哈佛课程表](https://cs2680.seas.harvard.edu/#schedule) · [第一讲英文课件，第 38–44 张附近的系统分层与可观测性](https://cs2680.seas.harvard.edu/slides/1_intro.pdf) · [中文课件](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/doc/zh-doc/slides/1_intro.html)
