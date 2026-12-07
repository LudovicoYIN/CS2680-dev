# 第 5 章　分享课实践：怎样演示一个可信的观察台

原课 9 月 21 日 · [本讲课件与阅读](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/05-assignment-1-student-sharing/README.md)

第 5 次课是学生分享。本仓库没有该场分享的逐页课件。下面用作业原题和自己的录像准备一次演示，并把可以复验的观察交给下一位读者。

录像只能暂停两次。你要为观众各选一帧，让他先亲眼看到文件原文，再看到子任务把报告交回主会话。

**动笔前**　在仓库根目录运行 `python3 book/practice/run.py start 05`，可以取到本章的第一份输入。

## 5.1 从观众的问题倒排演示

“界面会显示工具”无法让观众辨别真实执行和静态示意。准备一份只有你知道新编号的文件，请智能体读取。演示时先让观众看见工具处于等待状态，再打开返回值，最后比较回复与本地文件。旧录像可以演示操作顺序，重新抽取的编号可以检验一次新运行。

对照[原题](https://cs2680.seas.harvard.edu/assignments/assignment1)的七项页面能力，在自己画的观察台上标出请求输入、实时轨迹、工具结果、状态、续聊、运行统计和调用树分别在哪里。一个“已完成”标签无法同时表示每个工具和整轮会话，最好分别画出来。

手边没有模型账号也能先排好画面。打开随书[首轮事件记录](../../coursework/assignments/01-mads-lens/results/nested-live-turn1.jsonl)，先展示 Read 请求和匹配的工具结果，遮住最终回复。问旁边的人“现在能说文件已读到了吗？”让他指出依据，再揭开最终回复。如果他只能指向最后一句话，下一次演示应把工具结果展开得早一点。

**动手**　在完整录像开头先问观众“编号从哪里来”。从 1 开始编号，把事件里的 result_for 和这次读取的 ID 对照，只在首次匹配时记下行号。

**延伸阅读**　[Datawhale《Vibe Vibe》第 3.3 节〈页面原型与交互说明〉](https://github.com/datawhalechina/vibe-vibe/blob/f2e121d9b6c689c0e682921df60d73e279c5e316/docs/Advanced/03-prd-doc-driven/03-prd-template-guide.md#页面原型与交互说明)示范怎样描述用户操作和页面反馈。试给观察台画两个瞬间：读取请求刚发出时显示什么，工具回执到达后又改变什么？

> 课程出处　[第 5 讲资料](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/05-assignment-1-student-sharing/README.md) · 作业 1 原题与录像

## 5.2 把失败也放进演示

打开[失败记录](../../coursework/assignments/01-mads-lens/results/cli-failure.jsonl)。终端结果携带错误标志，正文里出现 401；一个仅用事件名称或子类型判成功的页面会误报。请先写下你预计观众看到的两个状态，再看[浏览器结果](../../coursework/assignments/01-mads-lens/results/cli-failure.json)。页面报告失败，用户还能开始下一次运行。

把条件改为“工作目录无效”。这种错误可能在模型请求发出前就被页面后端发现。比较两种失败，给观众指出应该检查目录还是服务凭据。修好后重跑时保留前一次记录，才能说明改动解决了哪个问题。

一个简短的演示脚本可以这样排。屏幕先停在输入框，请观众预测这次会失败在哪里；然后提交预备好的错误目录，观察模型调用是否出现；最后打开已保存的 401 轨迹，让观众找出错误由哪一层报告。将两行分别填为“目录检查 / 请求未进入智能体”和“模型服务鉴权 / 已收到错误事件”。如果两个画面都只显示同一句“出错了”，观察台还缺定位信息。

**把录像的两个暂停点排练一遍。** 用上一步的暂停表选行号，把第 3 章写的连边函数用于同一份首轮实录。从仓库根目录运行以下命令，每次只向观察台提供截至该行已经到达的事件。

```sh
python3 book/chapter-01/workshop/observe.py --reference --tree my-course/ch03.py --log coursework/assignments/01-mads-lens/results/nested-live-turn1.jsonl --through 4 --output my-course/line-4.html
python3 book/chapter-01/workshop/observe.py --reference --tree my-course/ch03.py --log coursework/assignments/01-mads-lens/results/nested-live-turn1.jsonl --through 6 --output my-course/line-6.html
```

把两个页面并排打开。左边的 Agent 还在等回执，展开里面的 Read，已经能找到文件里的编号。右边的 Agent 有了子任务报告；再看整轮状态，两个页面都还不能证明主会话已经结束。给第三次排练换个条件：在第一条命令里把 `--through 4` 改成 `--through 3`，输出名改成 `my-course/line-3.html`。打开前先预测此时能不能说“读到了编号”。还没做第 3 章时，可先按[调用树练习](../chapter-03/README.md)生成自己的连边函数。

**卡住时**　暂时删去录像末尾，只留下文件读取回执。演示词能讲到“读到编号”；若暂停表仍列出“报告已交回”，检查这行是否真有委派 ID 的回执。不要为缺失事件填一个估计行号。

> 课程出处　[第 5 讲资料](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/05-assignment-1-student-sharing/README.md) · 作业 1 实验复盘

## 5.3 用三句话完成自己的分享

从[实际录像](../../coursework/assignments/01-mads-lens/results/lesson-full.mp4)选一个具体时刻，按“我原来预期什么、观察到什么、下次会怎样改”组织说明。可选例子是模型修改源码后，自己的测试命令等待授权，最终由独立终端完成四项检查。分清谁写代码、谁验证，观众才能复做。

把“我演示成功了”换成一句能被观众复查的话。例如：“父任务请子任务读文件，子任务返回了编号；请看事件树中该次 Read 的返回值。”接着把录像暂停在工具刚发出的那一帧。此时这句话的后半还没有证据，往后播放直到返回出现，再说出口。

给自己一道变式：若只能给接手人一张截图和一个文件，你会交哪一个文件？要验证父子关系，选带调用 ID 的事件流；要验证修复是否过关，选独立测试记录。两种主张需要不同证据。下一章从一次父子调用继续走向多角色系统的总体设计。

**动手**　完整首轮的两个暂停点应落在第 4、6 行。用“我想验证什么、请看哪条记录、还缺什么证据”各说一句，并把解说词留给下一位演示者。在根目录运行 `python3 book/practice/run.py check 05` 核对本章样本。

> 课程出处　[第 5 讲资料](https://github.com/LudovicoYIN/cs2680-zh/blob/add2d81bb8289904b426c38f91bcae9706b10fd1/coursework/lectures/05-assignment-1-student-sharing/README.md) · 课堂练习与作业 1 报告要求

### 章末练习　选择录像的暂停点

你只能把演示暂停两次。要向同学证明“子任务确实读了文件，并把结果交回父任务”，选哪两个时刻？

**参考解答**　先停在子任务的 Read 收到文件内容时，再停在父任务收到子任务回执时。标出各自的调用标识。若只停在委派发出和父任务给出最终答案时，中间的读取仍无法确认。
