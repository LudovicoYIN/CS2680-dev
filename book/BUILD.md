# 维护教材与导出讲义

教材目录写在 `book/README.md`。每章的 `chapter-NN/README.md` 是正文，用一个一级标题命名章节，用二级标题分节。图片与事件记录可直接引用仓库已有文件。引用外部教材时链接到相应小节，并说明读者可以用它解决什么问题。

在仓库根目录执行 `node book/build.cjs`，会从 Markdown 重新生成目录页和每章的 `index.html`。渲染器复用仓库已有的 markdown-it，样式在 `book/reader.css`。一起提交修改后的 MD 和生成的 HTML。新增章节时，同时更新教材目录和对应的逐讲材料入口。

用浏览器打开 `book/index.html`，进入章节并选择「打印 / 存为 PDF」。选择 A4、100% 缩放，关闭浏览器附加的页眉页脚；页码来自教材的打印样式。发布前逐页看图、中文、表格与代码的分页，并从解压后的阅读包再运行一遍章末练习。

24 章离线阅读包从仓库根目录用 `python3 book/package.py /路径/CS2680-coursebook-offline.zip` 生成。先运行 HTML 构建。包内保留 Markdown、HTML、配图、正文引用的运行证据和中位数练习。读者解压后从 `book/index.html` 开始。原课 PDF、Datawhale 延伸阅读和完整作业工程使用线上链接。

v0.1.0 的离线包包含目录与第一章的 MD 和 HTML、正文引用的截图、实录和实验记录。解压后从 `book/index.html` 开始；引用的原课、延伸阅读和五份实践教程链接到线上。课程原件及代码也可以通过 GitHub Release 附带的仓库源码包取得。
