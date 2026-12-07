# CS2680 中文资料维护

本指南适用于 `doc/zh-doc/`。原件和中文版是 `doc/` 下的两个并列目录。

- [`doc/origin-doc/`](../origin-doc/README.md) 存放英文网页、原始图片和作业压缩包。英文课件 PDF 从哈佛官网下载到本地备查，Git 忽略 `doc/origin-doc/slides/*.pdf`。增加或更新原件时注明采集来源。
- [`doc/zh-doc/`](index.html) 存放对应的简体中文 HTML。课程首页是 `doc/zh-doc/index.html`，[模板和示例](_template/README.md) 在同一目录下。

## 待汉化课件

最终课表还公开了两份待汉化的课件：[11 月 30 日模型量化](https://cs2680.seas.harvard.edu/slides/13_llm_serving_quantization.pdf) 和 [12 月 2 日智能体服务](https://cs2680.seas.harvard.edu/slides/14_agent_serving.pdf)。两讲的中文教材已编入第 22、23 章，逐页课件译文仍待制作。

课表中另有三份加密 PDF。取得可读原件后，按下方步骤生成对应的中文课件，更新首页课表链接，再从本表移除该条。

| 课件 | 英文原件 |
| --- | --- |
| 学生分享 II · 运行框架优化 | [assignment3_sharing_protected.pdf](https://cs2680.seas.harvard.edu/slides/assignment3_sharing_protected.pdf) |
| 作业 3 反馈 | [assignment3_feedback_protected.pdf](https://cs2680.seas.harvard.edu/slides/assignment3_feedback_protected.pdf) |
| 学生分享 III · 展示你的推理引擎 | [assignment4_sharing_protected.pdf](https://cs2680.seas.harvard.edu/slides/assignment4_sharing_protected.pdf) |

中文阅读索引保留外链论文和视频的原站地址。作业压缩包保留课程发布的起始代码，对应的中文使用说明放在 `assignments/`。

## 新增或更新译文

1. 先在原件目录定位对应资料。英文 HTML 沿用同一相对路径和文件名。PDF 课件放到 `slides/`，保留原文件名并使用 `.html` 后缀。作业压缩包里的文档沿用 `assignments/assignmentN-starter.html`，从对应的作业页链接。
2. 按原版逐页或逐节翻译。保留标题层级、章节顺序、锚点、表格、图表和原版配色。课件使用 16:9 模板，原版每页对应一个中文页面。沿用原图，能编辑的图中文字补上中文。术语可参考现有页面，例如「智能体」「词元」「推理服务」和「KV 缓存」。
3. 对照原文核对数字、单位、公式、截止时间和评分要求。保留命令、代码、参数、文件名和公式符号。使用相对链接串起中文页面。英文网页链接到同级原件目录，英文 PDF 链接到哈佛官网对应课件，可用 `#page=N` 定位原页。加密 PDF 在获得可读原件前以「加密课件」链接到原件。
4. 更新对应入口。课件链接放在首页课表，分日阅读放到 `readings/index.html`，起始代码指南放到相应作业页。新增图片优先复用原件资源，译文专用的课件图片按现有方式放到 `slides/assets/<课件名>/`。

## 交付检查

- 在浏览器打开 `doc/zh-doc/index.html`，从首页进入本次改动页面。检查原文、站内锚点、图片、课件和下载链接。课件中的同一条引用应有完整的点击区域，按 Tab 键时只停一次。
- 按译文的实际宽度排版。标题和短标签能在容器内排下一行时用单行。需要换行时按完整词组断开，检查续行和正文的对齐、颜色与字重。同一组卡片共用对齐线和内边距，文字与图表、边框之间留出空隙。居中的图内标签以色块边界为准。居中布局的标题、分隔线与主图共用页面中轴。浅底彩字、色块里的白字和图上的浅灰标注需要在桌面版与打印版核对可读性。
- 在宽屏（例如 1440 CSS px）逐页查看表格、图中文字、换行和溢出。长代码可在代码块内滚动，页面本身不应横向滚动。课件按宽屏和打印版验收，并检查键盘翻页、打印分页，以及原版与中文的页数。打印作业时检查长命令能否印完整，阅读材料的标题和首条阅读应尽量留在同一页。
- 在 PR 中列出对应原件、中文路径和已验证的项目。涉及课件图表或明显的排版改动时附上对照截图。
