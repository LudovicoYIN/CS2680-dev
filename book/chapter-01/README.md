# 第一章　从一次模型回答，到一个智能体系统

原课 9 月 2 日 · [本讲课件与阅读](../../coursework/lectures/01-course-intro/README.md)

对应哈佛 CS2680 第 1 讲「课程导论」，衔接实践项目一 Mads-Lens。本章从两段读取文件的真实会话入手，最后换一段修复程序的记录，请你独立判断哪一步成功了。只看讲义就能完成观察；想复查每个字段，可以打开随书记录。阅读本章无需 GPU。

## 1.1 它怎么知道文件里的编号？

[原课导论 PDF 第 36–39 页](https://cs2680.seas.harvard.edu/slides/1_intro.pdf#page=36)。

翻到课件中定义 agent 的那一页，圈出它能从外部环境获取信息这一点。带着一个具体问题看下面的截图：哪条记录能证明模型看过这个文件？

有人在练习目录里放了一份 README，里面有一个批次编号。他只给 Claude Code 文件名，要求读文件并报告编号。接着他在同一个会话里追问：“刚才的编号是什么？”两次回答都是 `ORCHID-47`。先看下图，找出两次回答之间最值得留意的差别。

![会话观察台显示首轮回答前有一次 Read，追问时直接出现回答。](../../coursework/assignments/01-mads-lens/results/session.png)

图 1　同一个会话的两轮交互。上半段是追问输入框，下半段按时间顺序显示两次请求。先沿着下半段从上往下读。

首轮有一项可展开的 `Read`，第二轮直接出现了回答。只看最后两句，很容易把这两次交互理解成两次相同的计算。工具记录让我们看见，第一次回答用到了环境中的文件，追问则沿用了同一会话里的信息。

**把文件换掉，会怎样？** 设想第一次读取后，有人在磁盘上把编号改成了另一个值，然后继续问“刚才读到的编号是什么”。旧编号仍然是这个问题的正确回答。如果改问“文件里**现在**写着什么”，同一个旧答案就缺少依据。会话里保存的是上次观察，文件却可以独立变化。要验证后一种回答，观察台上应当能找到修改之后的读取及其结果。这个换文件的情境是供你推演的变式；截图记录的是前面的两次实际问答。

**停下来想一想。** 如果只拿到这张截图，你能证明第一次打开的是哪条绝对路径吗？截图里折叠了工具参数。要回答这个问题，还得查实际读取请求。下一节我们换一段保留了参数的记录。

## 1.2 谁决定读文件，谁真正执行了读取？

[原课导论 PDF 第 38–40 页](https://cs2680.seas.harvard.edu/slides/1_intro.pdf#page=38)。

在课件的系统分层图上找到运行框架和模型服务。先用手指从模型走到工具，再倒回来走一遍。哪一段传的是路径，哪一段传的是文件内容？

先跟一个参数走一圈。模型能生成“读取 `sample.txt`”这条请求，此时它只知道路径。Claude Code 接到请求，把参数交给文件工具。等工具返回内容，运行框架把这条结果加进下一次模型请求，模型才获得可用于回答的新信息。

![模型向运行框架请求读取，框架把路径交给文件工具，文件内容经框架进入模型的下一次推理。](assets/read-cycle.png)

图 2　沿 ① 至 ④ 读一圈。文件路径向右传，文件内容向左回。GPU 执行模型推理；操作系统的文件访问发生在工具所在的环境。

拿[实际运行记录](../../coursework/assignments/01-mads-lens/results/nested-live-turn1.jsonl)检验这张图。先看第 3 行，Read 的参数指出要读取 `/course/demo/sample.txt`；再看第 4 行，返回文本里第一次出现 `JADE-2525F1`。这两行为什么能配成一对？请求的 `id` 和返回的 `tool_use_id` 相同，都是 `call-read`。如果同一时间发出了三次读取，只看相邻两行就可能认错文件。第三章将用这段记录展开父子智能体的委派过程。

原课导论把智能体放进从运行框架到模型服务、再到硬件的系统层次里。想自己用 Python 实现“选择动作、取得观察、继续推理”的循环，可接着读 Datawhale 的 [Hello-Agents 第四章，ReAct 小节](https://github.com/datawhalechina/hello-agents/blob/main/docs/chapter4/第四章%20智能体经典范式构建.md)。

## 1.3 回答正确以后，还要衡量什么？

[原课导论 PDF 第 41–43 页](https://cs2680.seas.harvard.edu/slides/1_intro.pdf#page=41)。

课件先问系统要优化什么，随后把可观测性单列出来。给纸面留三栏：任务完成了没有、花了多少资源、出了问题能否定位。等会儿用同一段运行填这三栏。

回到图 1。两轮都答对，读者的等待却不同。第一次完成文件读取用了 5.1 秒，追问用了 2.7 秒。下面列出界面显示的指标。想核对原始数字，可打开[浏览器实测记录](../../coursework/assignments/01-mads-lens/results/browser.json)。

| 同一会话 | 答案 | 界面报告轮数 | 用时 |
| --- | --- | ---: | ---: |
| 指定 README 并要求读取 | ORCHID-47 | 2 | 5.1 秒 |
| 追问刚才的编号 | ORCHID-47 | 1 | 2.7 秒 |

能从中读出的结论是：这一次追问少了工具读取，端到端用时也更短。要估计读取本身用了多久，还得记录工具开始和返回的时间。直接把 5.1 减去 2.7，会把两次请求的提示长度、推理和调度差异一起算进去。CLI 显示的美元估算也不能用作这张卡的实际电费。

**再看一次失败。** 我们给本地模型服务传入了错误的练习凭据。[失败记录](../../coursework/assignments/01-mads-lens/results/cli-failure.jsonl)的最后几行同时出现了 `subtype: "success"`、`is_error: true` 和 HTTP 401。要是界面只读取第一个字段，就会把失败标成成功。检查错误标记和结果正文，才能看到这一轮在鉴权处就已经终止。

**你会在哪里加一只秒表？** 假如最想知道的是“读文件慢不慢”，就记下运行框架开始执行 Read 和收到对应结果的时刻，两者相减。想知道“用户等了多久”，则从提交到这一轮结束计时。只测 GPU 推理会漏掉工具和等待时间；只量整轮又很难找出最慢的一步。先给指标起一个不会误解的名字，再定起止点。

## 1.4 动手还原一次运行

[原课导论 PDF 第 43–44 页](https://cs2680.seas.harvard.edu/slides/1_intro.pdf#page=43)。

看课件里关于可观测性的提问。如果要把一次运行交给没在现场的人复查，你会保留最终回复，还是连同中间事件一起保留？先写下理由，再做下面的独立练习。

**给一次修复写验收意见。** 有人看完一条运行记录，汇报说：“智能体开始时读错了文件，后来修好了程序，并且自己跑过了测试。”这句话里有三个可以独立核实的判断。先打开[这次修复的匿名轨迹节选](../../coursework/assignments/01-mads-lens/results/latency-excerpt.jsonl)，遮住下方的核对段落。目标是为每个判断找到证据，或者写下还缺什么。

在仓库根目录用 Python 3 运行下面的代码，或用编辑器按 ID 查找。尝试先预测有几次工具失败，再与输出核对。

```python
import json
from pathlib import Path

folder = Path("coursework/assignments/01-mads-lens/results")
requests = {}
for line in (folder / "latency-excerpt.jsonl").read_text().splitlines():
    for block in json.loads(line)["message"]["content"]:
        if block["type"] == "tool_use":
            requests[block["id"]] = block["name"]
        elif block["type"] == "tool_result":
            key = block["tool_use_id"]
            status = "失败" if block.get("is_error") else "完成"
            print(key, requests[key], status)
```

1. 找出最早失败的 Read。比较那次请求和后来成功请求的文件路径。第一次失败能说明源码不存在吗？
2. 找到 Edit 和 Bash 的结果。只看这两条，你愿意在验收意见上写“文件已修改”还是“测试已通过”？写出两条结论各自需要的证据。
3. 最后打开[独立测试输出](../../coursework/assignments/01-mads-lens/results/latency-tests.json)。计算输入 `[2, 4, 16, 8]` 的中位数，再看是哪项测试从红变绿。现在用一句话修订开头的汇报，交代谁完成了验证。

**完成后核对。** 前两个 Read 收到权限错误，改到练习目录后读取成功。节选里先后发出了三次 Read，结果再陆续返回。按相邻两行配对就会认错文件。`call-6` 的 Edit 已执行；`call-7` 的 Bash 因需要批准而未完成。独立终端的测试显示原先偶数样本算成 8，修改后得到 6，四项测试全部通过。可以据此写下：“智能体修改了文件，独立终端验证了修复。”只拿到会话节选时，最后半句仍待核实。

**接入原作业。** 试着给 Mads-Lens 的调用树标记“读取失败”“修改完成”“执行待批准”。可对照[作业原题](https://cs2680.seas.harvard.edu/assignments/assignment1)和[实录的 0:25–0:59](../../coursework/assignments/01-mads-lens/results/lesson-full.mp4)。本章采用 3090 本地模型，原课使用校内 Claude Code 登录环境。

原课对照：[哈佛课程表](https://cs2680.seas.harvard.edu/#schedule) · [第一讲英文课件，第 38–44 张附近的系统分层与可观测性](https://cs2680.seas.harvard.edu/slides/1_intro.pdf) · [中文课件](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/doc/zh-doc/slides/1_intro.html)
