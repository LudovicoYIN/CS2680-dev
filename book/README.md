# CS2680 现代 AI 系统实践教程

从一次文件读取开始，沿着同一个编码智能体向下学习：观察它、编写它的运行循环、改进它，再接手底层推理服务。读者需能阅读 Python 和终端命令。第一章可以离线阅读；要在自己的机器上重做模型实验，再看[单卡环境指南](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/3090-lab.md)。

**v0.1.0 学习目标**　用一段真实会话解释模型、工具、运行框架与 GPU 各承担什么工作，并用事件字段验证自己的判断。第一版交付第一章全文、两篇的课程路线及五个可运行的实践项目。后续主题目前链接到逐讲资料，方便对照原课继续学习。

## 第一篇　大语言模型与智能体

| 原课讲次 | 阅读顺序 | 可以接着做什么 |
| --- | --- | --- |
| 01 | [第一章　从一次模型回答，到一个智能体系统](chapter-01/README.md) | 找到编号首次出现的事件，验证同一会话的追问是否再次读取文件。 |
| 02–04 | [Claude Code 如何工作](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/02-how-claude-code-works/README.md) → [多智能体协作](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/03-multi-agent-use/README.md) → [上下文与工具设计](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/04-context-and-tool-design/README.md) | 把终端事件显示在观察台中，再把子智能体的读取挂到正确的父调用下。 |
| 05–08 | [作业 1 分享](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/05-assignment-1-student-sharing/README.md) → [多智能体架构](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/06-multi-agent-design/README.md) → [记忆与可靠性](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/07-agent-memory-and-reliability/README.md) → [评估](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/08-agent-evaluation/README.md) | 用独立测试核对智能体生成的补丁。 |
| 09–11 | [企业场景下的评估](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/09-enterprise-agents/README.md) → [成本与性能](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/10-agent-cost-and-performance/README.md) → [安全与运行框架](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/11-agent-safety-and-harnesses/README.md) | 比较不同尝试的用量和任务得分，保留得分更高的候选。 |

## 第二篇　大语言模型与智能体系统

| 原课讲次 | 阅读顺序 | 关注的问题 |
| --- | --- | --- |
| 12–13 | [推理服务基础](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/12-llm-serving-intro/README.md) → [GPU 基础](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/13-gpu-intro/README.md) | 一个模型请求经过哪些计算？哪些数据要留在显存中？ |
| 14–16 | [运行框架优化分享](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/14-harness-optimization-sharing/README.md) → [作业 3 反馈](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/15-assignment-3-feedback/README.md) → [作业反馈与 GPU 编程](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/16-assignment-feedback-and-gpu-programming/README.md) | 哪些失败发生在智能体里，哪些发生在模型服务里？ |
| 17–20 | [批处理、分页与并行](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/17-batching-paging-and-parallelism/README.md) → [AI 基础设施](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/18-ai-infrastructure/README.md) → [推测解码](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/19-speculative-decoding/README.md) → [KV 缓存与模型架构](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/20-kv-cache-and-model-architectures/README.md) | 并发提高时，为什么单个请求仍可能等得更久？ |
| 21–24 | [推理引擎分享](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/21-serving-engine-showcase/README.md) → [剪枝与量化](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/22-pruning-and-quantization/README.md) → [调度与前缀缓存](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/23-scheduling-and-prefix-caching/README.md) → [路由与负载均衡](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/lectures/24-routing-and-load-balancing/README.md) | 加快单次推理后，整项任务的用时、成本和成功率如何变化？ |

## 五个实践项目

| 项目 | 交付与验收 |
| --- | --- |
| [1 · Mads-Lens](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/assignments/01-mads-lens/README.md) | 搭建观察台，展示工具结果、真实父子调用与会话恢复。 |
| [2 · Mads-Loop](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/assignments/02-mads-loop/README.md) | 实现能修改仓库的循环，在干净的环境里检查补丁。 |
| [3 · Mads-Opt](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/assignments/03-mads-opt/README.md) | 根据工具记录改进运行框架，比较和回放各次候选。 |
| [4 · Mads-Serve](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/assignments/04-mads-serve/README.md) | 运行模型服务，用同一批任务同时衡量用时与通过数。 |
| [5 · Mads-Stack](https://github.com/LudovicoYIN/CS2680-dev/blob/1cb00795f1e8c5dd875548ae5606bbaa9be2c7bb/coursework/assignments/05-mads-stack/README.md) | 保持同一模型进程与代码，连续完成系统题、仓库修复两轮。 |

学习路线依据[哈佛 CS2680 原课表](https://cs2680.seas.harvard.edu/#schedule)。要补智能体循环，可读 Datawhale 的 [Hello-Agents 第四章](https://github.com/datawhalechina/hello-agents/tree/main/docs/chapter4)；要沿引擎实现进一步学习缓存与调度，可按 [Zero-to-SGLang 的中文目录](https://github.com/datawhalechina/zero-to-sglang/blob/main/README_zh.md)选读。本书的实验与观测记录来自本仓库的 3090 实跑。
