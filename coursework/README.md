# CS2680 学习目录

24 次课按课表顺序编号，5 份作业按原编号排列。
每个目录的 README 汇集对应的课件、阅读材料或作业说明。作业目录内的 3090 实验从一个可观察的问题出发，给出复现步骤、测试结果和延伸练习。教学组织参考了 Datawhale 的开放课程。[Hello-Agents](https://github.com/datawhalechina/hello-agents)

- [3090 实验环境：从模型启动到容器内发出第一条请求](3090-lab.md)
- [中文课表](../doc/zh-doc/index.html#schedule) · [英文课表](../doc/origin-doc/index.html#schedule)
- [中文阅读材料总览](../doc/zh-doc/readings/index.html) · [英文阅读材料总览](../doc/origin-doc/readings/index.html)

## 第一部分：大语言模型与智能体

| 讲次 | 日期 | 主题 |
| --- | --- | --- |
| 01 | 09-02 | [课程概述与安排](lectures/01-course-intro/README.md) |
| 02 | 09-09 | [智能体使用 I：Claude Code 的工作原理](lectures/02-how-claude-code-works/README.md) |
| 03 | 09-14 | [智能体使用 II：多智能体协作](lectures/03-multi-agent-use/README.md) |
| 04 | 09-16 | [智能体设计 I：上下文管理与工具设计](lectures/04-context-and-tool-design/README.md) |
| 05 | 09-21 | [学生分享 I：作业 1 经验](lectures/05-assignment-1-student-sharing/README.md) |
| 06 | 09-23 | [智能体设计 II：多智能体架构、协作与通信](lectures/06-multi-agent-design/README.md) |
| 07 | 09-28 | [智能体设计 III：记忆与可靠性](lectures/07-agent-memory-and-reliability/README.md) |
| 08 | 09-30 | [智能体设计 IV：智能体评估](lectures/08-agent-evaluation/README.md) |
| 09 | 10-05 | [客座讲座：企业场景下的智能体开发与评估](lectures/09-enterprise-agents/README.md) |
| 10 | 10-07 | [高级智能体设计 I：成本与性能](lectures/10-agent-cost-and-performance/README.md) |
| 11 | 10-14 | [高级智能体设计 II：智能体安全与自进化运行框架](lectures/11-agent-safety-and-harnesses/README.md) |

## 第二部分：大语言模型与智能体系统

| 讲次 | 日期 | 主题 |
| --- | --- | --- |
| 12 | 10-19 | [高效推理服务基础 I：大语言模型简介](lectures/12-llm-serving-intro/README.md) |
| 13 | 10-21 | [高效推理服务基础 II：GPU 简介](lectures/13-gpu-intro/README.md) |
| 14 | 10-26 | [学生分享 II：运行框架优化](lectures/14-harness-optimization-sharing/README.md) |
| 15 | 10-28 | [作业 3 反馈](lectures/15-assignment-3-feedback/README.md) |
| 16 | 11-02 | [作业反馈、智能体常见问题与 GPU 编程](lectures/16-assignment-feedback-and-gpu-programming/README.md) |
| 17 | 11-04 | [高效推理服务基础 III：批处理、分页与并行](lectures/17-batching-paging-and-parallelism/README.md) |
| 18 | 11-09 | [客座讲座：基础设施如何影响 AI 的发展速度](lectures/18-ai-infrastructure/README.md) |
| 19 | 11-11 | [高效推理服务：推测解码](lectures/19-speculative-decoding/README.md) |
| 20 | 11-16 | [高效推理服务：KV 缓存优化与模型架构](lectures/20-kv-cache-and-model-architectures/README.md) |
| 21 | 11-18 | [学生分享 III：展示推理引擎](lectures/21-serving-engine-showcase/README.md) |
| 22 | 11-23 | [高效推理服务：剪枝与量化](lectures/22-pruning-and-quantization/README.md) |
| 23 | 11-30 | [高效智能体系统：调度与前缀缓存](lectures/23-scheduling-and-prefix-caching/README.md) |
| 24 | 12-02 | [高效智能体系统：路由与负载均衡](lectures/24-routing-and-load-balancing/README.md) |

## 作业

| 教程 | 在 3090 上跟做什么 | 可以核对的结果 |
| --- | --- | --- |
| [1 · Mads-Lens](assignments/01-mads-lens/README.md) | 追踪文件读取、权限错误和一次中位数修复，展开每次调用的输入和输出。 | 同一份测试由 3/4 变为 4/4。[中文录像](assignments/01-mads-lens/results/lesson-full.mp4) |
| [2 · Mads-Loop](assignments/02-mads-loop/README.md) | 从题面生成补丁，在干净容器里分别检查目标行为和已有行为。 | 十道公开题的首份候选通过 [2/10](assignments/02-mads-loop/results/public-batch-progress.json)。另有[四道自建题的前后评分](assignments/02-mads-loop/mytest/README.md)，包含两道改进后通过和两道失败案例。 · [中文录像](assignments/02-mads-loop/results/loop-walkthrough.mp4) |
| [3 · Mads-Opt](assignments/03-mads-opt/README.md) | 用调用轨迹定位反复读取的问题，对比同一任务两次编辑后的评分。 | [五道公开题整题通过 0/5](assignments/03-mads-opt/results/public-five-dispatcher.json)。[作者匹配实验](assignments/03-mads-opt/author-lab/README.md)中，提供调用路径的模型补丁通过 6/8，独立编写的参考补丁通过 8/8。[Element Web 实验](assignments/03-mads-opt/element-lab/README.md)从自主模型的 52/61 出发，人工定位后由模型逐步改到 61/61。[中文录像](assignments/03-mads-opt/results/rollback-walkthrough.mp4) |
| [4 · Mads-Serve](assignments/04-mads-serve/README.md) | 部署单卡推理服务，测首字等待，再把智能体接到课程评分器。 | 原版调度器在 1 小时 52 分内跑完[20 道公开题，整题通过 7/20](assignments/04-mads-serve/results/public-20-dispatcher.json)。[相同 20 题启用 DFlash2](assignments/04-mads-serve/README.md#把草稿解码带回同一批公开题)后用时 1 小时 17 分 31 秒，通过 5/20。[双客户端吞吐由单槽的 41.46 增到双槽的 68.16 词元/秒](assignments/04-mads-serve/results/engine-profiles-3090.json)，[Navidrome 通过 1/1](assignments/04-mads-serve/results/navidrome-dispatcher.json)，[书目目录编辑通过 13/13 项检查](assignments/04-mads-serve/toc-lab/README.md)，另一次[三道清单题通过 0/3](assignments/04-mads-serve/results/package-inventory-dispatcher.json)。 · [中文录像](assignments/04-mads-serve/results/serve-walkthrough.mp4) |
| [5 · Mads-Stack](assignments/05-mads-stack/README.md) | 让通用智能体在容器内编写和运行程序，检查异步取消时的清理过程。 | 通用智能体的[并发题 6 项全过](assignments/05-mads-stack/results/async-general-official.json)，[数值与日志批次通过 1/3](assignments/05-mads-stack/results/general-recovery.json)。[四道系统题的通用智能体通过 1/4](assignments/05-mads-stack/results/systems-agent-official.json)，另三题的评分依赖未能下载。[数学与数据批次 0/12](assignments/05-mads-stack/results/math-data-agent-official.json)，其中 SQL 通过 5/6 项检查。[四道系统题的课堂参考](assignments/05-mads-stack/README.md#用同一套通用智能体跑四项系统任务)均取得过原版宿主奖励 1。 · [中文录像](assignments/05-mads-stack/results/stack-walkthrough.mp4) |

[作业 3–5 实跑源码包、校验值和离线入口检查](source-packages.md)

这些记录对应表中写明的实验和题目。课程整套公开题的分数、隐藏题成绩和排行榜名次分别需要对应的完整评测。

## 按课程要求准备自己的提交

五份教程里的录像配有中文合成旁白，展示的是对应实验。正式交作业时，请按各题说明整理自己的开发会话、写作和演示。作业 1 的演示要求包含一次失败和一次真实子智能体运行。作业 2 可在新目录用课程的 `run_all.sh` 检验入口。作业 3–5 的本机记录可用于解释设计取舍，课程排名由教学平台判定。作业 5 的公开复盘要求本人撰写；可以打开本教程中的逐题轨迹，对照自己的实验，挑一项与预期不同的结果重新验证。[作业 1 要求](../doc/zh-doc/assignments/assignment1.html) · [作业 2 要求](../doc/zh-doc/assignments/assignment2.html) · [作业 5 要求](../doc/zh-doc/assignments/assignment5.html)
