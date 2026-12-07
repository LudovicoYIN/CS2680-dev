# CS2680 中文实践教程维护指南

从仓库根目录运行下文的命令。先按改动对象找到源文件，再从读者实际使用的入口检查结果。

| 要改什么 | 从哪里开始 | 怎样核对 |
| --- | --- | --- |
| 教材章节 | `book/chapter-NN/README.md` | 运行 `node book/build.cjs`，从 `book/index.html` 进入该节，核对正文、课件页码和练习入口。将 Markdown 和生成的 HTML 一起提交。 |
| 随书练习 | `book/practice/` 和对应章节 | 在根目录运行 `python3 book/tests/test_practice.py`。改了题目输入或输出时，同步核对正文的预期结果。 |
| 作业与实验记录 | [五份作业索引](coursework/assignments/README.md) | 按对应作业的 README 复跑改动的步骤，注明环境、输入和实际结果。引用已有记录时链接到具体文件。 |
| 中文课表与课件 | [课件维护指南](doc/AGENTS.md) | 按目录内指南，从 `doc/index.html` 打开改动页；涉及课件版式时检查打印分页。 |

新增章节时，同步更新[教材目录](book/README.md)、[首页课程目录](README.md)和[逐讲材料入口](coursework/lectures/README.md)。教材引用原课和 Datawhale 的方式见[贡献指南](CONTRIBUTING.md)。

制作公开发行版时，按[教材构建与发版说明](book/BUILD.md)生成 `--release-source` 快照。英文 PDF 在仓库外本地保存，发行版通过哈佛官网链接定位原课页。
