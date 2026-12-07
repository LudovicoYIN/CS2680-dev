# CS2680 现代 AI 系统实践教程

从读懂一次工具调用出发，逐步搭建、评估和优化智能体，再追到模型服务、GPU、队列和缓存。章节按哈佛 CS2680 的课堂顺序编排。第一章从同一份工作文件开始，分四节做出离线会话观察台。第 12、17、23 章沿用这个程序分析同一组真实请求。可以直接从第一章的两次真实回答开始，跟着截图、运行记录和例题学习。有译本的小节优先链接到中文课件的对应页，旁边保留英文原件。其余小节附上原课页码或指定材料，方便回到英文原图或原题。各章最后留一道换输入的练习。网页版可以先自己作答，再点开参考解答。

[从第一章开始](chapter-01/README.md) · [3090 实验环境](../coursework/3090-lab.md) · [原课最终课表](https://cs2680.seas.harvard.edu/#schedule)

基础要求是能阅读简单的 Python 和终端命令。读课件、回放随书记录、手算以及运行读取 JSON 的 Python 练习都可以在普通电脑上完成。重新生成模型候选和运行引擎压测时，再进入五个实践项目。命令中的仓库根目录是包含 `book/` 和 `coursework/` 的那一级。

第一次跟练时，先解压阅读包，在解压目录打开终端。遇到 Python 代码块，可以在含有 `book/` 的那一级新建 `practice.py`，把整段代码复制进去并保存。macOS 或 Linux 运行 `python3 practice.py`，Windows 安装 Python 3 后运行 `py practice.py`。如果提示找不到 JSON 文件，先确认 `practice.py` 旁边能看到 `coursework/` 文件夹。先用书中的输入核对输出，再改一处输入，运行前写下自己的预测。

## 第一篇　大语言模型与智能体

| 章 | 本章各节 |
| --- | --- |
| [01 · 从一次模型回答，到一个智能体系统](chapter-01/README.md) | 它怎么知道文件里的编号？；谁决定读文件，谁真正执行了读取？；回答正确以后，还要衡量什么？；动手还原一次运行 |
| [02 · 从终端读懂 Claude Code 的工作循环](chapter-02/README.md) | 模型第一眼能看到什么？；把终端输出变成一轮可恢复的对话；什么值得在下一次启动时保留？；给观察台选择扩展点 |
| [03 · 多个智能体怎样分工](chapter-03/README.md) | 先问哪些工作可以独立完成；从一条委派追到文件内容；子任务还是团队讨论？ |
| [04 · 给编码智能体设计工具和上下文](chapter-04/README.md) | 从错误现象找到读文件的位置；编辑工具怎样知道改对了位置？；上下文装不下整份日志时留什么？ |
| [05 · 分享课实践：怎样演示一个可信的观察台](chapter-05/README.md) | 从观众的问题倒排演示；把失败也放进演示；用三句话完成自己的分享 |
| [06 · 为多个智能体设计协作结构](chapter-06/README.md) | 先画任务依赖，再选架构；交接消息里要有哪几个字段？；等待、重试与任务结束 |
| [07 · 哪些信息值得记住，过期后怎么办？](chapter-07/README.md) | 给一条记忆加上适用范围；从“记住了”测到“用对了”；故障最早出现在哪一层？ |
| [08 · 给智能体打分：先定义怎样才算修好](chapter-08/README.md) | 把题面写成可检验的行为；选基准前先看评分单位；给评测器做一次反向检查 |
| [09 · 客座课实践：把企业需求变成验收案例](chapter-09/README.md) | 用户说“更新资料”，交付物是什么？；用业务风险解释评分权重；怎样从试运行走到有人接手？ |
| [10 · 用任务账本定位成本和延迟](chapter-10/README.md) | 钱花在哪些重复输入上？；哪一步真的在关键路径上？；两个更快的方案该选哪个？ |
| [11 · 把安全与改进写进运行框架](chapter-11/README.md) | 先画出数据和权限的边界；一个工具失败，整项任务怎样结束？；框架怎样学习，又怎样撤销一次坏改动？ |

## 第二篇　大语言模型与智能体系统

| 章 | 本章各节 |
| --- | --- |
| [12 · 一句提示怎样变成第一个词元？](chapter-12/README.md) | 给请求画时间线；为什么推理要留一份 KV？；权重、临时计算和请求状态分别属于谁？ |
| [13 · 读懂 GPU 的算力、带宽和显存](chapter-13/README.md) | 为什么要同时处理许多线程？；用 roofline 算一个速度上界；一张 3090 实际还有多少空间？ |
| [14 · 分享课实践：智能体在哪里白白消耗了轮数？](chapter-14/README.md) | 把无效循环从日志里挑出来；干预以后先看最近的可观察变化；给同学一张能复验的结果卡 |
| [15 · 反馈课实践：失败的分数能告诉我们多少？](chapter-15/README.md) | 先辨认报告中的分母；加了提示以后，名字该怎么写？；决定下一轮继续、回退还是停下 |
| [16 · GPU 编程与课程反馈：计时点放对了吗？](chapter-16/README.md) | 给异步操作找完成信号；为什么只量 Python 调用会低估耗时？；是算力不够，还是来回搬运太多？ |
| [17 · 批处理、分页与并行：让许多请求共享设备](chapter-17/README.md) | 分母是一个请求，还是整个批次？；画一张连续批处理的排班表；为什么 KV 要分块分配？；多张卡怎样分同一份工作？ |
| [18 · 客座课实践：基础设施怎样改变实验速度？](chapter-18/README.md) | 把“没通过”拆成几个阶段；怎样在不改变题目的情况下加快复验？；两次实验怎样证明用的是同一个系统？ |
| [19 · 推测解码：猜对多少，才值得多跑一个模型？](chapter-19/README.md) | 跟一串候选走到第一次分歧；从“猜中”走到保持采样分布；速度收益的账怎么算？ |
| [20 · KV 缓存与模型架构：为每个位置算一笔账](chapter-20/README.md) | 一条长会话要留多少键和值？；为什么查询头多，缓存仍可能小？；省容量的三种办法，各丢了什么？ |
| [21 · 分享课实践：怎样展示一台推理引擎？](chapter-21/README.md) | 先证明请求走到了哪台服务；给观众一组可以重新计算的数；留下可以被推翻的性能结论 |
| [22 · 模型量化：什么东西真的变小了？](chapter-22/README.md) | 用四个整数近似一排权重；文件大小与运行时显存差多少？；误差小，任务就一定做对了吗？；选权重、激活还是 KV 做低精度？ |
| [23 · 为智能体提供服务：请求投到哪里，状态留在哪里？](chapter-23/README.md) | 哪些输入能共用一段计算？；读懂一次缓存开关实验；先处理谁：最短队列还是最多共享？；从短请求排队，到整项任务调度；工具等待时，谁保留工作目录？ |
| [24 · 结业项目：让别人现场复验你的结论](chapter-24/README.md) | 海报标题能回答哪个问题？；做一场可以临时换输入的演示；读懂一份双轮成绩，再写自己的局限 |

对照官网最终安排，11 月 23 日为期末项目工作日；11 月 30 日、12 月 2 日、12 月 7 日分别对应本书第 22–24 章。早期离线课表保存于 12 月 1 日。客座课和加密分享课的各节明确标明原课主题及本书补充实验。

## 五个实践项目

| 项目 | 交付与验收 |
| --- | --- |
| [1 · Mads-Lens](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/assignments/01-mads-lens/README.md) | 搭建观察台，展示工具结果、真实父子调用与会话恢复。 |
| [2 · Mads-Loop](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/assignments/02-mads-loop/README.md) | 实现能修改仓库的循环，在干净的环境里检查补丁。 |
| [3 · Mads-Opt](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/assignments/03-mads-opt/README.md) · [中文作业课件](../doc/zh-doc/slides/8_assignment3.html) | 根据工具记录改进运行框架，比较和回放各次候选。 |
| [4 · Mads-Serve](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/assignments/04-mads-serve/README.md) · [中文作业课件](../doc/zh-doc/slides/assignment4.html) | 运行模型服务，用同一批任务同时衡量用时与通过数。 |
| [5 · Mads-Stack](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/assignments/05-mads-stack/README.md) · [中文作业课件](../doc/zh-doc/slides/assignment5.html) | 保持同一模型进程与代码，连续完成系统题、仓库修复两轮。 |

学习路线依据[哈佛 CS2680 原课表](https://cs2680.seas.harvard.edu/#schedule)。要补智能体循环，可读 Datawhale 的 [Hello-Agents 第四章](https://github.com/datawhalechina/hello-agents/tree/main/docs/chapter4)；要沿引擎实现进一步学习缓存与调度，可按 [Zero-to-SGLang 的中文目录](https://github.com/datawhalechina/zero-to-sglang/blob/main/README_zh.md)选读。本书的实验与观测记录来自本仓库的 3090 实跑。
