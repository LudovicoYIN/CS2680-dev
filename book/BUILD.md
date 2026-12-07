# 维护教材与导出讲义

教材目录写在 `book/README.md`。每章的 `chapter-NN/README.md` 是正文，用一个一级标题命名章节，用二级标题分节。用一个读者能观察的问题引入概念，选一份随书记录、一段能运行的代码或一个可以手算的输入，把推理过程和预期结果写进正文。读者关掉课件后也应能完成练习。原课出处放在小节末尾，页码用 PDF 阅读器页序；幻灯片上印的页码有偏移时注明。教材自绘图或假设数据写清来源，真实结果链接到对应的本地记录。每章最后用三级标题「章末练习」安排一道换条件的题，下一段用粗体「参考解答」后接全角空格写核对思路。网页版将它渲染为可展开的答案，打印时显示全文。遇到 Datawhale 教材已讲过的概念，在相关小节用「延伸阅读」注明教材名、具体节号或小标题，直接链接原站对应的标题锚点，再用一句话把读者带回本节要解释的现象。外部原文、图和示例代码留在原站，本书用自己的案例讲解。

在仓库根目录执行 `node book/build.cjs`，会从 Markdown 重新生成目录页和每章的 `index.html`。渲染器复用仓库已有的 markdown-it，样式在 `book/reader/reader.css`。一起提交修改后的 MD 和生成的 HTML。新增章节时，同时更新教材目录和对应的逐讲材料入口。

用浏览器打开 `book/index.html`，选「整本打印 / 存为 PDF」即可打开 `book/print.html`。这份合订本由同一条构建命令生成，包含目录、24 章和独立试读单。打开后选择「整本打印 / 存为 PDF」即可导出。只需一章时进入章节，再选「本页打印 / 存为 PDF」。选择 A4、100% 缩放，关闭浏览器附加的页眉页脚；页码来自教材的打印样式。发布前逐页看图、中文、表格与代码的分页，并从解压后的阅读包再运行一遍章末练习。

第一章观察台的 `work.py` 是读者起点，`reference.py` 保存按正文完成后的函数。在仓库根目录运行 `python3 book/chapter-01/workshop/observe.py --reference --output book/chapter-01/workshop/preview.html` 可更新成品预览。改动教材代码后，用新解压的包依次完成 1.1–1.4，再用第 12、17、23 章的代码扩展同一份 work.py。

24 章离线阅读包从仓库根目录用 `python3 book/package.py /路径/CS2680-coursebook-offline.zip` 生成。先运行 HTML 构建。包内保留 Markdown、HTML、配图、正文引用的运行证据和中位数练习。读者解压后从 `book/index.html` 开始。包内随附已汉化的幻灯片和显示这些课件所需的资源。英文 PDF 通过哈佛官网链接查阅。中文 HTML 的 #page=N 按 PDF 物理页序定位。新增原课 PDF、Datawhale 延伸阅读和完整作业工程也可通过正文的线上链接查看。

逐章练习在 `book/practice/`。修改某章时，同步核对 `chapters.py` 的输入输出说明、`cases.py` 的记录来源和变式、`examples.py` 的参考解法，以及正文各小节的动手步骤。真实样本应读取包内原始记录。发布前用空目录解压阅读包，运行各章 start、check，再运行 report，核对变式和作品集；读者的解法、笔记与回执都保存在个人目录 `my-course/`。

运行 `python3 book/tests/test_practice.py` 可从临时离线包检查 24 章的参考解法、重复开始、过期结果和作品集。

每章的「卡住时」保留在最贴近问题的小节，给出一个能区分两种解释的具体动作。`hint NN` 和函数结果不符时的提示从这段 Markdown 读取。第 1、12、21 章的 `<!-- reading-experiment -->` 在 HTML 构建时嵌入归档实测数据，浏览器可直接打开。修改互动题时同步核对旁边的纸笔题，并在全新解压包检查正确、错误、换条件和打印四种情形。

已有 Playwright 和 Chromium 的维护环境可运行 `node book/tests/test_reading.cjs 解压目录` 断网走完三处互动练习及独立试读单；系统 Chrome 可用 `CHROME_BIN` 指定。学习者只需要浏览器。

第 3 章的函数会通过 `--tree` 接入观察台；第 5 章从同一份实录用 `--through` 定格证据。更新调用树预览时，将 `python3 book/practice/run.py example 03` 的输出保存到临时 Python 文件，再运行 `observe.py --reference --tree 临时文件.py --output book/chapter-01/workshop/tree.html`（从仓库根目录使用观察台脚本的完整路径）。

## 发布教程

在 GitHub 发布包含教材工作流的 Release 后，Actions 会从该版本的提交重建 HTML、运行离线练习测试，并把整本中文 PDF 和离线阅读 ZIP 上传到该 Release。ZIP 内的入口是 `book/index.html`，公开发行版的课件入口指向哈佛官网对应页。构建或上传失败时，在 Actions 中查看本次「生成中文教材」运行并重试。

制作公开版标签时，从已提交的主线运行 `COURSEBOOK_REVISION=$(git rev-parse HEAD) python3 book/package.py --release-source /临时目录/source.zip`。将归档解压到空目录，在其中运行 `node book/build.cjs`，把生成的源码树作为版本标签的快照。该快照包含教材、练习、运行样本和构建文件。五份作业工程指向固定的主线提交，哈佛课件链接指向原站。发布工作流只接受不含原站镜像和课件译件的版本快照。
