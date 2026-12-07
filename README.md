# CS2680 现代 AI 系统实践教程

智能体连续两次答对了文件里的编号。它读了两次文件，还是第二次沿用了上轮的回答？在第一章，你会打开一次真实会话，沿着工具请求找到文件回执，再用 Python 把两轮运行做成一页可以点开的观察台。

这是一套按哈佛 CS2680 课堂顺序编写的中文实践教程，共两篇 24 章、五份作业。前半程研究智能体怎样完成任务，后半程追到模型服务，测量一次回答的时间花在哪里。能读简单的 Python、会在终端运行命令，就可以用普通电脑跟练。第一章用随书记录回放，无需账号或 GPU。

**[从第一章开始](book/chapter-01/README.md)** · [浏览完整目录](book/README.md) · [进入五份实践作业](coursework/assignments/README.md)

## 先试一次文件读取

先在会话截图里找到第一次回答之前的 `Read`，再看追问与第二次回答之间出现了什么。只看最后答出的编号，你还能分辨这两轮是怎么完成的吗？

<details>
<summary>展开两轮真实会话截图</summary>

![同一会话两次回答文件编号，首轮展开了 Read 工具，追问轮直接给出答案。](coursework/assignments/01-mads-lens/results/session.png)

</details>

想动手时，下载或克隆仓库，在根目录运行：

```bash
python3 book/practice/run.py start 01
```

终端会列出样本输入和预期结果，并创建 `my-course/ch01.py` 和学习笔记。跟着[第一章](book/chapter-01/README.md)读懂事件，在练习文件里返回工具请求数和整轮状态。再运行 `python3 book/practice/run.py check 01`，看看换一份记录后是否仍然成立。

## 学习路线

| 路线 | 带着什么问题读 | 你会做出什么 |
| --- | --- | --- |
| 第一篇 · 智能体（第 1–11 章） | 谁决定调用工具？子任务怎样交接？一次修改怎样才算成功？ | 从[会话观察台](book/chapter-01/README.md)做到[父子调用树](book/chapter-03/README.md)，再为补丁写出[可检验的评分条件](book/chapter-08/README.md)。 |
| 第二篇 · 模型服务与系统（第 12–24 章） | 用户等的是首个词元，还是后续生成？多开一个槽位能快多少？ | 先画出[请求时间线](book/chapter-12/README.md)，再从[单卡实测](book/chapter-21/README.md)重算延迟与吞吐，最后做一场[可换输入的结业演示](book/chapter-24/README.md)。 |
| 五份实践作业 | 怎样把逐节练习用到完整任务上？ | 搭观察台、生成和评测补丁、优化智能体、测推理服务，最后把各环节接起来。每份作业都附[复现步骤、录像和实测结果](coursework/assignments/README.md)。 |

各节的「课程出处」链接到原课页码或指定阅读。「延伸阅读」标出 Datawhale 教材的相关小节。教程中的动手题使用本仓库的练习、日志和测量记录。

## 阅读和复现

- **离线读或导出 PDF**　下载仓库后，用浏览器打开 `book/index.html`。目录页可打印整本教材，章节页可单独打印。
- **跟原课看课件**　按日期找[逐讲课件与指定阅读](coursework/lectures/README.md)，或从[课程资料](doc/README.md)进入中文课表、汉化课件和哈佛英文原件。[哈佛 CS2680 官网](https://cs2680.seas.harvard.edu/)
- **自己跑模型**　准备复现 GPU 实验时，从[3090 单卡环境搭建](coursework/3090-lab.md)开始，先让服务返回第一条回答，再进入对应作业。

维护教材请读[构建与发版说明](book/BUILD.md)，接手课件翻译请读[汉化指南](doc/zh-doc/AGENTS.md)。
