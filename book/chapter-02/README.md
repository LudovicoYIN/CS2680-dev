# 第 2 章　从终端读懂 Claude Code 的工作循环

原课 9 月 9 日 · [本讲课件与阅读](../../coursework/lectures/02-how-claude-code-works/README.md)

第一章里，网页已经替你画好了调用树。这次从终端开始，把一次对话拆成事件，看看怎样把同样的过程交给程序观察。用随书记录可以完成本章；想接入模型时再打开[实验环境说明](../../coursework/assignments/01-mads-lens/README.md)。

## 2.1 模型第一眼能看到什么？

打开一个有百个文件的目录，问“项目里如何计算中位数”。模型收到任务说明、已有上下文和工具定义；文件内容要经过读取才能进入这次推理。先把你期望看到的第一条动作写下来。知道文件名时可直接读取；只知道函数名时，搜索能先把候选路径缩小。

看[真实修复记录](../../coursework/assignments/01-mads-lens/results/latency-excerpt.jsonl)的开头。前两次读取用了错误目录，工具返回权限错误。后来对练习目录下源码和测试的读取成功了。试着只保留模型发出的请求：你知道它打算读什么，却失去了判断“它实际上读到了什么”的依据。画观察台时，一条请求要预留一格给稍后返回的结果。

可以用一句话复核自己的解释：“函数在磁盘上”描述环境，“工具已把函数正文返回给模型”描述本轮输入。中间如果只有一次搜索命中，模型此时可能只看过匹配行；要解释整个函数的行为，还得看完整定义。

> 课程出处　[中文课件 · 第 6 页](../../doc/zh-doc/slides/2_agent_use_1.html#page=6) · [原课 PDF 第 6–10 页](https://cs2680.seas.harvard.edu/slides/2_agent_use_1.pdf#page=6)

## 2.2 把终端输出变成一轮可恢复的对话

JSONL 是一种逐行保存事件的文本格式，一行就是一个完整的 JSON 对象。先分清三类事件：模型请求工具、工具返回结果、整轮结束。若手边只有阅读包，可以直接从本节的两份 JSONL 开始。想亲自录一轮，在练习目录新建 README.md，写入任意新编号。有课程登录环境时运行下面的命令，将输出写入文件。无账号时用[首轮](../../coursework/assignments/01-mads-lens/results/nested-live-turn1.jsonl)与[追问记录](../../coursework/assignments/01-mads-lens/results/nested-live-turn2.jsonl)代替现场生成，先看最后一行。

```bash
claude -p '读取 README.md，只回答其中的编号。' --output-format stream-json --verbose > first.jsonl
```

逐行观察：工具请求到达时界面进入“执行中”；匹配的结果到达时更新该工具；最终 result 到达时结束整轮。保留 result 中的 session_id，在同一练习目录用 `claude -p --resume 会话ID '刚才的编号是什么？'` 追问。首轮如果失败，先检查错误字段再继续。验收方法是把两次回答与文件对照，再检查第二轮是否重新读取。第二轮要记录工具事件时，同样加上前述输出参数。

**没有模型服务时，也能先写一个事件消费者。** 打开两份本地记录，先观察它们各有几个 result，再看工具请求数。以下 Python 片段从仓库根目录执行。

```python
import json
from pathlib import Path

folder = Path("coursework/assignments/01-mads-lens/results")
for file in sorted(folder.glob("nested-live-turn*.jsonl")):
    events = [json.loads(line) for line in file.read_text().splitlines()]
    calls = [block["name"] for e in events
             for block in e.get("message", {}).get("content", [])
             if block["type"] == "tool_use"]
    print(file.name, calls, events[-1]["session_id"])
```

第一轮的工具列表应为 Agent、Read，第二轮为空，两行的会话标识相同。试删掉对工具类型的判断：文本块没有 name 字段，读取时会报错。这个小故障解释了为什么网页需要按事件类型渲染。

继续使用第一章的观察台时，把新录制的首轮、追问各存为一个 JSONL，然后在 workshop 目录运行 `python3 observe.py --log "首轮文件的路径" "追问文件的路径"`。页面应按传入顺序展示两轮。若只有普通文本回复，请核对 CLI 输出格式是否保留了事件。

> 课程出处　[中文课件 · 第 9 页](../../doc/zh-doc/slides/2_agent_use_1.html#page=9) · [原课 PDF 第 9–13 页](https://cs2680.seas.harvard.edu/slides/2_agent_use_1.pdf#page=9)

## 2.3 什么值得在下一次启动时保留？

想象你明天又要回到仓库。“项目测试命令是 python3 -m unittest”可能值得写进项目说明；“第 3 次尝试失败在第 17 行”最好与那份候选版本一起保存。前者随项目生效，后者离开相应提交很快会误导读者。恢复同一会话和向新会话注入项目规则，是两条不同的信息路径。

动手把三条信息分类：团队约定、上次 Read 的整段输出、这个任务尚未验证的猜想。给每条写下保存位置与何时清理。可行答案是项目规则、会话记录、任务笔记；最后一条要标记为猜想。随后读课件的压缩示意，指出哪项证据需要保留原文，哪项可以摘要。

试着把“编号是 A”写进项目说明，然后设想第二天磁盘上已换成 B。下次会话一开始就读到 A，错误比丢掉这条记忆更难察觉。项目说明更适合留“编号从哪份文件读取”，让值随任务重新取得。

> 课程出处　[中文课件 · 第 15 页](../../doc/zh-doc/slides/2_agent_use_1.html#page=15) · [原课 PDF 第 15–26 页](https://cs2680.seas.harvard.edu/slides/2_agent_use_1.pdf#page=15)

## 2.4 给观察台选择扩展点

读一次文件已有内置工具可用。若要让每次执行后的耗时都落入日志，应该由框架在相应生命周期事件上记录；若要让模型按一套固定方法写验收报告，可以把步骤整理成可复用技能；若数据在另一个服务里，需要一层能查询它的工具接口。课件用 hooks、skills 和 MCP 展示了这几种位置。

在纸上为“新会话里回放上一轮记录”设计数据流。最小方案是先存事件流，再让浏览器逐行读取；无需为了展示旧数据重新请求模型。最后用作业 1 的同一份记录刷新页面两次，两次都应能把同一个工具结果挂回同一次请求。

给三个需求选入口：读当前文件要有能访问文件的工具；每次调用结束都计时要注册运行框架的事件回调，也叫 hook；按照团队约定写复盘可把步骤整理成可调用的技能。若把计时只写进提示，模型忘了照办就会漏一笔，这正是回调值得单独实现的理由。

> 课程出处　[中文课件 · 第 28 页](../../doc/zh-doc/slides/2_agent_use_1.html#page=28) · [原课 PDF 第 28–40 页](https://cs2680.seas.harvard.edu/slides/2_agent_use_1.pdf#page=28)

### 章末练习　断线后还缺哪条消息？

一份日志只保留了工具请求和最后的模型回复，中间断线了。写下观察台现在可以恢复的两种信息，以及要补取的那种信息。

**参考解答**　可以恢复“模型打算调用什么”和“最终回复说了什么”。要证明工具执行成功，还需要同一次调用的结果事件及状态。仅靠重新打开旧会话无法推断中间发生了什么。
