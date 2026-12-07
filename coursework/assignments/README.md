# 五份作业与单卡实操

先按[3090 环境说明](../3090-lab.md)完成一次模型请求，再选一行开始。录像展示操作过程，每份教程都附有可以自己运行的代码。

| 教程 | 动手做什么 | 本机实跑结果 | 演示 |
| --- | --- | --- | --- |
| [1 · Mads-Lens](01-mads-lens/README.md) | 在浏览器中追踪读取、续聊和一次工具失败，再让智能体修复中位数计算。 | [真实子智能体读取](01-mads-lens/results/nested-live-turn1.jsonl)后，主会话答对文件编号。中位数测试从 3/4 升至 4/4。 | [中文录像](01-mads-lens/results/lesson-full.mp4) |
| [2 · Mads-Loop](02-mads-loop/README.md) | 根据题面生成补丁，在干净容器里分别检查目标行为和已有行为。 | 指定 35B 模型在公开题通过 [1/10](02-mads-loop/results/required-model-ten.json)，四道自建题从首轮 1/4 升至[复核后 2/4](02-mads-loop/mytest/results/required-model-four.json)。 | [中文录像](02-mads-loop/results/loop-walkthrough.mp4) |
| [3 · Mads-Opt](03-mads-opt/README.md) | 找出工具轨迹中的反复读取和首次有效编辑，对照每次提交的得分。 | 自主批次整题 [0/5](03-mads-opt/results/public-five-dispatcher.json)。人工定位后，Element Web 的模型候选从 [52/61 升至 61/61](03-mads-opt/element-lab/README.md)。 | [中文录像](03-mads-opt/results/rollback-walkthrough.mp4) |
| [4 · Mads-Serve](04-mads-serve/README.md) | 比较两种推理配置下的同一批修复任务，记录速度和整题得分。 | 基线 [7/20，112 分 12 秒](04-mads-serve/results/public-20-dispatcher.json)。DFlash2 [5/20，77 分 31 秒](04-mads-serve/README.md#把草稿解码带回同一批公开题)。 | [中文录像](04-mads-serve/results/serve-walkthrough.mp4) |
| [5 · Mads-Stack](05-mads-stack/README.md) | 让智能体在隔离容器内交付文件，用原版宿主评分器检查产物。 | 通用智能体的[并发题通过 6 项检查](05-mads-stack/results/async-general-official.json)。[同进程双轮实测：系统题 1/4、仓库题 4/5](05-mads-stack/results/paired-rounds-3090.json)。另有[数学与数据题 0/12](05-mads-stack/results/math-data-agent-official.json)。 | [中文录像](05-mads-stack/results/stack-walkthrough.mp4) |

想追问某项成绩，可以直接打开对应的证据。

- **模型什么时候真正修好了问题？** 作业 2 的四道自建题中，两道在改进后通过，两道仍失败。对照前后日志，再看上游参考补丁能通过哪些用例。作业 3 的作者匹配题中，给出调用路径后模型补丁通过 6/8，课堂参考通过 8/8。[四道自建题](02-mads-loop/mytest/README.md) · [作者匹配](03-mads-opt/author-lab/README.md)
- **短请求更快，整题也更快吗？** 作业 4 双客户端的吞吐从单槽的 41.46 提升到双槽的 68.16 词元/秒。还可以分别检查 Navidrome 的 1/1、书目目录编辑的 13/13 和另一批清单题的 0/3。[推理压测](04-mads-serve/results/engine-profiles-3090.json) · [Navidrome](04-mads-serve/results/navidrome-dispatcher.json) · [书目目录](04-mads-serve/toc-lab/README.md) · [清单题批次](04-mads-serve/results/package-inventory-dispatcher.json)
- **零分发生在哪一层？** 作业 5 的数值与日志批次通过 1/3；四道系统题中三道的首次评分未能下载依赖，四份课堂参考各自在原版宿主取得过奖励 1。数学批次里的 SQL 模型候选通过 5/6；R 采样题的独立课堂实现通过 9/9。[数值与日志](05-mads-stack/results/general-recovery.json) · [系统题](05-mads-stack/README.md#用同一套通用智能体跑四项系统任务) · [SQL](05-mads-stack/sql-lab/README.md) · [自适应拒绝采样](05-mads-stack/ars-lab/README.md)

[作业 2–5 代码包、校验值与入口检查](../source-packages.md)

## 准备原课起始代码

作业 2–5 的起始包从哈佛官网按需下载。请在仓库根目录运行 `python3 coursework/fetch_starter.py 2 3 4 5`，也可以只传要做的作业编号。文件会保存在本机的 `.course-cache/assignments/`。

## 跟完五次作业后，怎样自己复验

| 作业 | 在自己的练习中做一次 | 用什么判断这一步完成了 |
| --- | --- | --- |
| 1 · 观察智能体 | 换一个新编号，只告诉主智能体文件名，让子智能体读取；接着追问编号。 | 首轮在树中找到 Agent 下的 Read 和文件内容，第二轮没有工具调用也能答对。保存两轮记录，同真实录像对照。[本地模型演示](01-mads-lens/README.md#在本地模型上委派一次真实读取) |
| 2 · 编写循环 | 对一个来自上游的真实缺陷，从相同起点分别运行初版与修改版，再用全新的容器验收。 | 对照两份模型补丁，分别写出目标检查和原有行为检查的通过数。有补丁却拿零分时，先找编译或测试收集错误。[自建题与宿主命令](02-mads-loop/mytest/README.md) |
| 3 · 优化运行框架 | 在同一道作者匹配题上恢复得分更高的候选，让调度器再评一次。 | 在三条评分记录中找到 4/8、0/8、4/8，再核对最后一次补丁的 SHA-256 是否回到首份候选。[原版调度器三次评分](03-mads-opt/results/openlibrary-rollback-replay.json) |
| 4 · 测量推理服务 | 选同一组输入与同一份权重，分别测单槽、双槽的首词元延迟和吞吐；然后在整题记录中找评分耗时。 | 能解释为什么双并发吞吐提高，单个请求仍可能等得更久。核对作业允许的引擎配置，再解读草稿模型扩展实验。[单卡对照](04-mads-serve/README.md#engine-comparison) |
| 5 · 跑完整技术栈 | 在同一模型服务上先交付一道文件任务，再交付一道仓库修复题。每轮用同一个归档包。 | 前一轮查看产物和 `reward.txt`，后一轮查看补丁及 `verdict.json`。用各轮的计时和通过数解释结果。[同进程双轮实测](05-mads-stack/README.md#在同一个模型进程上连续跑两轮) |

五份录像都有中文合成旁白和字幕。教程公开了本机测量、代码和复现步骤；课程账户的隐藏题排名另由教学平台给出。正式修课时，请保留你自己的开发会话；按相应作业要求自行撰写报告或博客、录制演示。作业 3、4 的演示要求本人出镜并用自己的声音讲解。[作业 1](../../doc/zh-doc/assignments/assignment1.html) · [作业 2](../../doc/zh-doc/assignments/assignment2.html) · [作业 3](../../doc/zh-doc/assignments/assignment3.html) · [作业 4](../../doc/zh-doc/assignments/assignment4.html) · [作业 5](../../doc/zh-doc/assignments/assignment5.html)
