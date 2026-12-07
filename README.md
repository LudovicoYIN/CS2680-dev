![CS2680 现代 AI 系统中文实践教程封面，工具调用树与 GPU 示意图](book/assets/cover.webp)

# CS2680 现代 AI 系统中文实践教程

跟着哈佛 CS2680，从一次文件读取追到一次模型推理。前半程自己搭智能体观察台，看模型怎样调用工具、怎样和子智能体协作；后半程用单卡运行记录算延迟、吞吐和显存，解释同一个系统为什么有时快、有时慢。

**[开始读第一章](book/chapter-01/README.md)** · [两篇 24 章的分节目录](book/README.md) · [五份实践作业与录像](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/README.md)

**v0.1.0 下载**　[整本中文 PDF](https://github.com/LudovicoYIN/cs2680-zh/releases/download/v0.1.0/CS2680-coursebook-zh.pdf) · [离线阅读与练习包](https://github.com/LudovicoYIN/cs2680-zh/releases/download/v0.1.0/CS2680-coursebook-offline.zip) · [本版说明](https://github.com/LudovicoYIN/cs2680-zh/releases/tag/v0.1.0)

## 这门课怎么学

每节从原课的一个问题出发。「课程出处」能带你回到课件对应页或指定阅读。想把概念弄明白，就打开随书日志、测试结果或计时记录，换个输入验证自己的判断；想继续读原理，可以跟着「延伸阅读」找到 Datawhale 教材的具体小节。

会读简单的 Python、能在终端运行命令，就可以开始。普通电脑可以完成会话回放和逐章练习；想重新运行模型或测量自己的 GPU 时，再看[3090 单卡环境搭建](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/3090-lab.md)。

## 课程目录

### 第一篇　大语言模型与智能体

| 章节 | 这一章动手做什么 | 相关实践 |
| --- | --- | --- |
| [01 · 从一次模型回答，到一个智能体系统](book/chapter-01/README.md) | 从工具回执看出哪一轮真正读了文件 | [作业 1 · 观察台](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/01-mads-lens/README.md) |
| [02 · 从终端读懂 Claude Code 的工作循环](book/chapter-02/README.md) | 把同一会话的两次请求连起来 | [作业 1 · 观察台](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/01-mads-lens/README.md) |
| [03 · 多个智能体怎样分工](book/chapter-03/README.md) | 沿父子调用树追到一次真实读取 | [作业 1 · 观察台](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/01-mads-lens/README.md) |
| [04 · 给编码智能体设计工具和上下文](book/chapter-04/README.md) | 给长日志做摘要，保留定位错误所需的输入 | [作业 1 · 观察台](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/01-mads-lens/README.md) |
| [05 · 分享课实践：怎样演示一个可信的观察台](book/chapter-05/README.md) | 在演示中同时展示成功、失败和仍在运行的任务 | [作业 1 · 观察台](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/01-mads-lens/README.md) |
| [06 · 为多个智能体设计协作结构](book/chapter-06/README.md) | 为补丁和评分回执设计可重试的交接 | [作业 3 · 框架优化](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/03-mads-opt/README.md) |
| [07 · 哪些信息值得记住，过期后怎么办？](book/chapter-07/README.md) | 用两个项目检查一条记忆是否串用 | [作业 1 · 观察台](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/01-mads-lens/README.md) |
| [08 · 给智能体打分：先定义怎样才算修好](book/chapter-08/README.md) | 区分测试通过、题目要求和最终得分 | [作业 2 · 仓库修复](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/02-mads-loop/README.md) |
| [09 · 客座课实践：把企业需求变成验收案例](book/chapter-09/README.md) | 把一句“更新资料”写成可核对的变更预览 | 章内练习 |
| [10 · 用任务账本定位成本和延迟](book/chapter-10/README.md) | 算出每个请求的平均输入量和每道成功题的用时 | [作业 4 · 推理服务](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/04-mads-serve/README.md) |
| [11 · 把安全与改进写进运行框架](book/chapter-11/README.md) | 区分工具的权限、执行回执与整轮状态 | 章内练习 |

### 第二篇　大语言模型与智能体系统

| 章节 | 这一章动手做什么 | 相关实践 |
| --- | --- | --- |
| [12 · 一句提示怎样变成第一个词元？](book/chapter-12/README.md) | 在请求时间线上区分首词元等待和后续生成 | [作业 4 · 推理服务](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/04-mads-serve/README.md) |
| [13 · 读懂 GPU 的算力、带宽和显存](book/chapter-13/README.md) | 用带宽和算力算出性能上界 | [作业 4 · 推理服务](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/04-mads-serve/README.md) |
| [14 · 分享课实践：智能体在哪里白白消耗了轮数？](book/chapter-14/README.md) | 从几十轮读取里找出第一次成功编辑 | [作业 3 · 框架优化](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/03-mads-opt/README.md) |
| [15 · 反馈课实践：失败的分数能告诉我们多少？](book/chapter-15/README.md) | 用补丁指纹和分数一起验证回退 | [作业 3 · 框架优化](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/03-mads-opt/README.md) |
| [16 · GPU 编程与课程反馈：计时点放对了吗？](book/chapter-16/README.md) | 找准异步计算的结束时刻再停止计时 | 章内练习 |
| [17 · 批处理、分页与并行：让许多请求共享设备](book/chapter-17/README.md) | 手排一张批处理表，判断新请求何时能补位 | [作业 4 · 推理服务](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/04-mads-serve/README.md) |
| [18 · 客座课实践：基础设施怎样改变实验速度？](book/chapter-18/README.md) | 用同一份候选区分环境故障和断言失败 | [作业 5 · 系统集成](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/05-mads-stack/README.md) |
| [19 · 推测解码：猜对多少，才值得多跑一个模型？](book/chapter-19/README.md) | 把草稿验证的开销摊到每个有效输出词元 | [作业 4 · 推理服务](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/04-mads-serve/README.md) |
| [20 · KV 缓存与模型架构：为每个位置算一笔账](book/chapter-20/README.md) | 估算一条长会话的 KV 缓存要占多少显存 | [作业 4 · 推理服务](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/04-mads-serve/README.md) |
| [21 · 分享课实践：怎样展示一台推理引擎？](book/chapter-21/README.md) | 用同批四个请求重算单槽、双槽的吞吐 | [作业 4 · 推理服务](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/04-mads-serve/README.md) |
| [22 · 模型量化：什么东西真的变小了？](book/chapter-22/README.md) | 比较量化误差、权重文件大小和运行显存 | 章内练习 |
| [23 · 为智能体提供服务：请求投到哪里，状态留在哪里？](book/chapter-23/README.md) | 看前缀缓存和工具等待怎样改变任务调度 | [作业 4 · 推理服务](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/04-mads-serve/README.md) |
| [24 · 结业项目：让别人现场复验你的结论](book/chapter-24/README.md) | 让同伴换一组输入，现场复验海报上的结论 | [作业 5 · 系统集成](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/05-mads-stack/README.md) |

## 试读第一节：它读了几次文件？

智能体连续两次答对了文件里的编号。打开下图，找到第一次回答之前的 `Read`，再看追问与第二次回答之间发生了什么。如果文件已经改了，两次回答需要什么证据？

<details>
<summary>展开两轮真实会话截图</summary>

![首轮读取文件并回答编号，追问轮直接给出答案。](coursework/assignments/01-mads-lens/results/session.png)

</details>

下载或克隆仓库，在根目录运行：

```bash
python3 book/practice/run.py start 01
```

终端会给出样本和预期结果。跟着[第一章](book/chapter-01/README.md)在 `my-course/ch01.py` 里统计工具请求、判断整轮状态，再运行 `python3 book/practice/run.py check 01`，看看你的判断能否处理截断的日志。

## 阅读与维护

- 按讲次查[课件与指定阅读](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/README.md)，或浏览[中文课表、汉化课件与英文原件](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/doc/README.md)。
- 离线阅读时，用浏览器打开仓库里的 `book/index.html`。目录页可以打印整本教材，各章也可以单独导出 PDF。
- 参与维护请读[教材构建与发版说明](book/BUILD.md)或[课件汉化指南](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/doc/zh-doc/AGENTS.md)。

## 致谢与引用

感谢哈佛 CS2680 课程团队公开课表、讲义、阅读清单与作业。本教程依照原课顺序编排，中文讲解、随书练习和单卡复现实验由本项目整理。查阅题目要求、原始图表或指定论文，请从各节的「课程出处」回到原文。[哈佛 CS2680 原课](https://cs2680.seas.harvard.edu/)

感谢 Datawhale 各教材的作者与贡献者。下列教材在正文或作业中按小节引用，链接保留在相应案例旁，方便对照阅读。

| 教材 | 在本教程中用来补充什么 |
| --- | --- |
| [Hello-Agents](https://github.com/datawhalechina/hello-agents) | ReAct、工具调用、记忆、上下文与智能体评估 |
| [Vibe Vibe](https://github.com/datawhalechina/vibe-vibe) | 交互需求、测试层次与版本回退 |
| [DIY-LLM](https://github.com/datawhalechina/diy-llm) | 提示词压缩、GPU 基准测试与同步计时 |
| [Zero-to-SGLang](https://github.com/datawhalechina/zero-to-sglang) | 推理阶段、调度、缓存、推测解码与量化 |

首页的课程导览参考了 Datawhale 的 [Happy-LLM](https://github.com/datawhalechina/happy-llm) 和 [DIY-LLM](https://github.com/datawhalechina/diy-llm)。感谢 [SWE-bench Pro](https://github.com/scaleapi/SWE-bench_Pro-os) 和 [Terminal-Bench 2](https://github.com/harbor-framework/terminal-bench-2) 的维护者提供公开评测资源。具体题目、评分环境和本机结果见[实践作业](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/assignments/README.md)。
