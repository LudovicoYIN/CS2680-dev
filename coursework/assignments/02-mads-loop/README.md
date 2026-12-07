# 作业 2：Mads-Loop：构建智能体循环

[学习目录](../../README.md)

运行评分器前，先用[第八章](../../../book/chapter-08/README.md)的两组测试判断一次修复。提交重试时，用[第六章](../../../book/chapter-06/README.md)的回执簿区分原补丁重试与新候选。

## 资料

- 作业说明：[中文版](../../../doc/zh-doc/assignments/assignment2.html) · [英文原版](https://cs2680.seas.harvard.edu/assignments/assignment2)
- [中文起始代码指南](../../../doc/zh-doc/assignments/assignment2-starter.html)
- [原版起始代码包](https://cs2680.seas.harvard.edu/assignments/assignment2.tar.gz)。首次实操时，在仓库根目录运行 `python3 coursework/fetch_starter.py 2` 准备此包。

## 先核对课程指定的模型

原作业明确要求使用 `qwen3.6-35b-a3b`。本教程早期的十道首份候选补丁使用了 3090 主机已有的 Qwen3.8-27B，整题通过 2/10。指定模型的单卡实跑通过了 [1/10](results/required-model-ten.json)。要复跑这一批次，可以使用 ggml-org 发布的 Qwen3.6-35B-A3B Q4_K_M 权重。我们已在实验机上校验全部 20,542,732,576 字节。固定版本和完整 SHA-256 见[校验与真实工具调用记录](results/course-model-probe.json)。[课程模型要求](../../../doc/zh-doc/assignments/assignment2.html) · [固定版本权重](https://huggingface.co/ggml-org/Qwen3.6-35B-A3B-GGUF/blob/52f9f9b8052fb9c8b69bba4a95eda0f319ac3d2a/Qwen3.6-35B-A3B-Q4_K_M.gguf)

先用一个无需修改源码的小请求检查工具协议。启动服务时令 `--alias qwen3.6-35b-a3b`，请求体用相同的 `model`。在 `tools` 中声明接收字符串 `query` 的 `files` 函数，让模型调用它查找 `report.py`。这次在实验机上用四个 CPU 线程并关闭思考，得到如下结果。它验证模型生成了可解析的工具调用；仓库修复成绩需要随后在原题容器中运行智能体并评测补丁。

```text
finish_reason  tool_calls
function       files
arguments      {"query":"report.py"}
usage          286 个输入词元，26 个输出词元
```

同一份权重随后在 RTX 3090 上以 `-ngl 99 -c 16384 -np 1` 启动，使用同一请求再次返回 `files({"query":"report.py"})`。两次都是 286 个输入词元和 26 个输出词元。请求用时分别为 CPU 6.943 秒、GPU 0.469 秒；这是单次协议检查的墙钟时间。运行下面的启动命令时，在 GPU 上可用上述三个参数替换 CPU 设备与线程参数。[CPU 和 GPU 实际响应](results/course-model-probe.json)

安装本课程使用的 llama.cpp 后，准备权重文件。在 Linux 终端中运行下面的校验和单槽服务。这里用 CPU 复现刚才的工具协议实验，可以与单卡作业分开进行。

```bash
weights=Qwen3.6-35B-A3B-Q4_K_M.gguf
revision=52f9f9b8052fb9c8b69bba4a95eda0f319ac3d2a
curl -fL -C - -o "$weights" "https://huggingface.co/ggml-org/Qwen3.6-35B-A3B-GGUF/resolve/$revision/$weights"
printf '%s  %s\n' f4ffe03c9139e6a905a5d346f77d9fabdd179367c3280dfd005d1e75ca5ed8c8 "$weights" | sha256sum -c -
llama-server -m "$weights" --alias qwen3.6-35b-a3b --jinja \
  --device none -ngl 0 -c 4096 -np 1 -t 4 -tb 4 --host 127.0.0.1 --port 18435
```

另开终端，先用 `curl -fsS http://127.0.0.1:18435/health` 检查服务就绪，再发送以下请求。在响应中展开 `choices[0].message.tool_calls[0].function`，将函数名、参数和上面的实测值逐项对照。

```bash
curl -fsS http://127.0.0.1:18435/v1/chat/completions \
  -H 'Content-Type: application/json' --data-binary @- <<'JSON' | python3 -m json.tool
{
  "model": "qwen3.6-35b-a3b",
  "messages": [{"role":"user","content":"Call the files tool with query report.py to locate that file in the repository."}],
  "tools": [{"type":"function","function":{"name":"files","description":"List project paths containing the supplied text.","parameters":{"type":"object","properties":{"query":{"type":"string"}},"required":["query"]}}}],
  "tool_choice": "required",
  "temperature": 0,
  "max_tokens": 128,
  "chat_template_kwargs": {"enable_thinking": false}
}
JSON
```

在下文的 `prepare_local_batch.py` 命令中，`--model` 应传入实际服务的名字。若部署的是这一节的指定模型，就填 `qwen3.6-35b-a3b`。主机与任务容器对同一服务使用的地址可能不同。

## 实验一 · 让智能体修复 Ansible 的集合名称校验

Ansible 用「命名空间.集合名」定位集合。这个版本误收了 `def.collection` 等带 Python 保留字的名称。我们的目标是让智能体读发行版本的源码、定位校验逻辑、生成一个补丁，再在独立环境中验收。一次运行结束后，先保存补丁，再打开测试清单。

### 从指定版本开始

准备 Python 3.10+、Git 和已经启动的[本地推理服务](../04-mads-serve/README.md)。在本作业目录运行下面的命令。实验会下载题目指定的 Ansible 版本和模型对话所需的任务说明。每次选择一个新的实验目录。

```bash
tar -xzf ../../../.course-cache/assignments/assignment2.tar.gz
export COURSE_BASE_URL=http://127.0.0.1:18309/v1
export COURSE_MODEL=course-local
python3 run_ansible_case.py assignment2/evaluation_scripts/agent_task_input.json trial-01
git -C trial-01/checkout diff --stat
```

打开 `trial-01/madsLoop_logs/` 下的 JSONL，每条 `api_request` 记录该轮用量，随后是模型发出的 `tool_call` 和程序执行后的 `tool_result`。试着找到第一次成功修改文件的事件，然后回看上一次读取的代码。工具 `replace` 要求旧文本在目标文件中只出现一次，失败时模型会收到原因，可以缩小替换范围再试。[运行入口](run_ansible_case.py) · [智能体循环](madsLoop.py)

### 三次试错留下了什么

首次运行在第 19 轮超过模型的 16,384 词元上下文。第二版限制搜索范围并压缩早期工具结果，走完 24 轮仍然没有改动。另一次开启模型思考，单轮用尽 2,400 个输出词元却没有调用工具。采用范围搜索、精确替换、要求模型调用工具，并在循环中提醒它把已经定位的逻辑改掉后，智能体产生了两份源码文件的变更。它仍然跑到了 32 轮上限，总计消耗 196,352 个输入与输出词元，其中包含每轮重复传入的历史。这个数字能帮助估计处理一题的总开销。

### 分清测试通过和需求覆盖

在官方题目镜像的两个全新容器中，先运行原版代码，再应用同一个智能体补丁。两组都恢复课程指定的测试文件，使用 SWE-bench Pro 的该题测试脚本及解析器。

**延伸阅读**　[Datawhale《Vibe Vibe》第 9.1 节〈测试金字塔〉](https://github.com/datawhalechina/vibe-vibe/blob/f2e121d9b6c689c0e682921df60d73e279c5e316/docs/Advanced/09-testing-automation/01-testing-strategy.md#测试金字塔不是所有测试都一样)比较不同层次的测试。对照 Ansible 的补丁，指出哪项检查只验证函数，哪项能覆盖用户实际触发的行为。

| 条件 | 本题原先失败的用例 | 原先通过的回归用例 |
| --- | ---: | ---: |
| 指定提交原版 | 0 / 4 | 171 / 171 |
| 应用智能体补丁 | 4 / 4 | 171 / 171 |

补丁在集合名称的两个片段上检查 Python 保留字。人工复核发现，题目还要求提供名为 `is_python_identifier` 的辅助函数，这次生成的补丁没有实现这个命名要求。复盘时可以再选有代表性的 Unicode 标识符，记录实际行为，并逐项对照接口要求。这组实验覆盖了公开题库中的第一题。[容器测试结果](results/ansible-tests.json)

### 再换四道它没有见过的题

一个补丁通过 Ansible 用例后，还可以改变代码库，再测一次定位和修复能力。我们从 more-itertools 独立构造了四道题，冻结每题修复前的版本，并将上游修复作为校验题目本身的对照。这四个真实修复合计使 6 项原先失败的行为检查转绿，另外 7 项在修复前后都通过。[自建题实验](mytest/README.md)

若已经克隆 `scaleapi/SWE-bench_Pro-os`、拉取题目元数据指定的 Docker 镜像，下面的命令可对自己的补丁做相同的前后评分。评分器在新的输出目录写入两次运行的 stdout、stderr、每个测试的状态和 `summary.json`。本次复现实验使用 SWE-bench Pro 提交 `66f92766bba642462d4bbe5479e83f91f9211862`。[评分工具](grade_case.py)

```bash
python3 grade_case.py assignment2/evaluation_scripts /path/to/SWE-bench_Pro-os \
  0 trial-01/agent.patch trial-01-official
```

### Go 题中同样的零分，原因可能不同

Flipt 的题目要求更新遥测数据。原版能编译，三项 `TestPing` 系列断言全部失败。模型改了文件后再次运行，成绩仍是 0/3，但 `stderr.log` 里出现了名字冲突：新声明的 `analytics` 和已有的同名导入相撞，测试程序编译失败。定位这类错误要同时看编译器输出和断言结果。这三项没有配套的保留测试。[原版与第一份补丁的评分记录](results/flipt-initial.json)

在安装了 Go 和项目依赖的课程镜像中，智能体现在能用 `go_check` 检查选定包。它运行 `go test -mod=readonly -run '^$' ./相对目录`，关闭模块下载。这个检查能发现命名和类型错误；是否满足题面仍由原始测试决定。

Flipt 的一次重试使用装有 Go 编译器的任务镜像。模型多次读取源文件，最后交出了空补丁。要观察真正的编译反馈，可以在全新的题目容器中先应用此前的候选补丁，再运行 `python3 repair_go_patch.py /app /inputs/task.txt /out/trial`。脚本从改动的 Go 文件定位包，把实际编译诊断和原题一起交给模型，并保存轨迹和最终差异。[带编译反馈的修复入口](repair_go_patch.py)

在 Flipt 的真实二阶段实验中，第 17 轮模型实际调用编译工具，遥测包编译通过。32 轮后从全新容器再次独立评分，6,577 字节的修复候选让三项目标测试从第一次候选的 **0/3 变为 3/3**。课程为这道题配置的保留测试数为零。编译通过只回答「代码能不能构建」，三项行为测试才回答「遥测输出符合题意吗」。十道公开题汇总保留首次尝试，两阶段成绩在此单列。[修复前后的补丁摘要和评分](results/flipt-compiler-repair.json)


公开题中另一个可复现的通过样例来自 Open Library。原版的目标测试为 0/1，已有测试为 8/8。应用模型生成的补丁后，目标测试变为 1/1，已有测试仍为 8/8。用记录中的实例 ID 定位作业 2 的输入；作业 3 也有 Open Library，两份作业使用了不同实例。[课程测试前后对照](results/openlibrary-public.json)

还可以跳过模型生成，只检验同一补丁在课程宿主入口的判分。把候选放到实验目录，并命名为 `model_patch_<instance_id>.diff`，然后运行原版 `python3 evaluation_scripts/make_patches.py` 和 `bash evaluation_scripts/evaluate.sh`。在只选这道题的独立目录里，原来的 1,574 字节补丁得到了 1/1；SWE-bench Pro 解析器记录了 9 项通过，正好对应上面的 1 项目标测试与 8 项保留测试。[宿主判分与补丁校验值](results/openlibrary-host-replay.json)

qutebrowser 第 4 号公开实例还有一个容易误判的结果。模型补丁让目标测试从 0/66 升至 66/66，同时让已有测试从 48/48 掉到 3/48。原来的配置初始化测试出现了实际的 `FAILED`，因此该题整体仍未通过。第 1 号实例的已有测试保持在 191/191，但目标测试仍是 0/11。这两种失败需要采取不同的下一步：前者定位行为回归，后者先找出尚未实现的行为。[十道公开题前后计数](results/public-batch-progress.json)

### 看一次完整的补丁验收

[三分钟中文讲解](results/loop-walkthrough.mp4) 按源码入口、工具调用、回归检查和独立评分分成十一章，附合成旁白和可切换的中文字幕。看到零容量回看例子时可以先暂停，预测第二次 `peek()` 和随后迭代的结果，再用录像里的轨迹核对。第九章用整数与浮点数讲解第二道修复成功的自建题，第十章对照两道失败题的模型与上游补丁。最后一章并排展示两组成绩，解释为什么 66 项新测试全过的补丁仍然不能交付。

### 十道公开题的首次成绩

原版在每道题的目标检查上通过数均为零，配置的保留检查全部通过。下表列出首次模型候选的独立评分。目标与保留两组都满足要求才算整题通过，结果为 **2/10**。

| 编号 | 仓库 | 目标检查通过数 | 保留检查通过数 |
| ---: | --- | ---: | ---: |
| 0 | Ansible | 4/4 | 171/171 |
| 1 | qutebrowser | 0/11 | 191/191 |
| 2 | Ansible | 0/4 | 38/38 |
| 3 | Flipt | 0/3 | 未配置 |
| 4 | qutebrowser | 66/66 | 3/48 |
| 5 | Open Library | 1/1 | 8/8 |
| 6 | Teleport | 0/1 | 未配置 |
| 7 | qutebrowser | 2/3 | 25/25 |
| 8 | Ansible | 0/1 | 149/149 |
| 9 | Proton Mail | 0/9 | 未配置 |

第 6 题的 Go 候选存在语法错误，第 9 题的 TypeScript 导出与调用方不匹配，两者都未执行到目标断言。第 7 题的三项目标中已有两项通过，还保住了全部 25 项已有测试。把这些情况分开看，才能决定下一步是查编译器、补需求还是修回归。[十道题的原版与候选逐项计数](results/public-batch-progress.json)

### 亲手复现第 4 题的启动回归

配置模块重构后，新增接口检查全部通过，老用户启动浏览器却会读到一个当前版本没有的配置项。先把旧版本仓库里已有的启动测试当作最小复现。下面两条命令在 3090 主机上运行，使用课程提供的 qutebrowser 镜像和独立的虚拟显示。运行容器的网络已关闭。

```bash
# 在本作业目录运行。两次分别启动全新的容器。
archive=../../../.course-cache/assignments/assignment2.tar.gz
python3 qt-startup-lab/check_startup.py "$archive"
python3 qt-startup-lab/check_startup.py "$archive" qt-startup-lab/first-candidate.diff
```

原版的 `TestEarlyInit.test_config_py_path` 通过，进程以 0 退出。应用首份模型补丁后，同一测试以 1 退出，回溯落在新模块的 `init_envvars()`。它读取 `config.val.qt.platform_theme` 时抛出 `NoOptionError`。这条用例来自固定版本的源码，修复时可以直接把这条诊断交给模型。修复后还需分别重跑 66 项目标检查和 48 项保留检查。[复现脚本](qt-startup-lab/check_startup.py) · [首份模型补丁](qt-startup-lab/first-candidate.diff) · [源码许可](qt-startup-lab/COPYING)

把这条报错和原题交给同一模型再做一轮，课程目标检查仍为 66/66，保留检查仍为 3/48。同一条启动测试仍报告找不到配置项。两份补丁文件的 SHA-256 不同，但 `git patch-id --stable` 一致；它们修改的代码没有实质变化。复核这种情况时，先比较补丁内容，再考虑是否值得重新运行整批评测。[两份补丁的标识与重测结果](results/qt-native-review.json)

### 一个原有测试转绿，课程评分会跟着升吗？

公开题第 7 题把按网站保存的配置从列表换成有序映射。模型再改一行，恢复了项目原有的调试输出测试；课程目标检查仍为 2/3，保留行为检查仍为 25/25。三次运行同一条测试，再用课程评分复核，就能看见这两个结果为什么要分别记录。[有序配置与调试表示实验](scoped-values-lab/README.md)

### 用课程宿主入口复核全部十份首次候选

把十份首次候选按实例编号重新打包，三个原本为空的补丁也保留为空。课程原版 `make_patches.py` 生成 `patches.json`，原版 `evaluate.sh` 在单个宿主评分进程中调用固定版本的 SWE-bench Pro。两条评分路径对十个实例逐一给出了相同的整题判定：Ansible 集合名校验和 Open Library 两题通过，其余八题未通过。此处重跑评分，没有让模型重新生成答案。[候选校验值、解析器输出计数与最终判分](results/public-ten-host-replay.json)

有两个实例虽然被判为未通过，解析器却没有返回任何测试项。Flipt 的日志停在 Go 构建失败，Proton Mail 的日志记录了 ChromeHeadless 启动错误。排查这类结果时，先看评分目录中的 `madsLoop_stderr.log` 和 `madsLoop_stdout.log`，确认测试有没有启动，再解释目标行为。作业后续的 Flipt 3/3 属于另一份修复候选。

### 指定模型在 3090 上跑完十题，哪些补丁真正通过？

Qwen3.6-35B-A3B Q4_K_M 在单张 RTX 3090 上逐题作答，十题都产生了非空补丁，十份日志均通过课程字段检查。使用完整宿主评分器后，通过 **1/10**，通过的是第 0 题 Ansible 集合名称校验。230 次带用量的模型响应累计报告 1,325,086 个输入词元和 34,391 个输出词元。输入计数包含每轮重复发送的上下文。[逐题评分、补丁指纹和真实模型调用](results/required-model-ten.json)

| 题号 | 仓库 | 目标通过 | 保留通过 | 停止原因 |
| ---: | --- | ---: | ---: | --- |
| 0 | ansible | 4/4 | 171/171 | 达到轮数上限 |
| 1 | qutebrowser | 1/11 | 191/191 | 主动结束 |
| 2 | ansible | 0/4 | 38/38 | 达到轮数上限 |
| 3 | flipt | 0/3 | 未配置 | 达到轮数上限 |
| 4 | qutebrowser | 0/66 | 0/48 | 达到轮数上限 |
| 5 | openlibrary | 0/1 | 8/8 | 达到轮数上限 |
| 6 | teleport | 0/1 | 未配置 | 达到轮数上限 |
| 7 | qutebrowser | 1/3 | 14/25 | 达到轮数上限 |
| 8 | ansible | 0/1 | 149/149 | 主动结束 |
| 9 | webclients | 0/9 | 未配置 | 主动结束 |

先比较第 0 和第 1 题。第 0 题达到轮数上限，但已经写出了通过全部 175 项检查的补丁。第 1 题主动结束，191 项原有行为全部保住，11 项新增行为只通过 1 项。再看第 5 题：宿主运行了九项测试，八项通过，唯一的目标测试在调用 `WikidataEntity.get_statement_values` 时找不到该方法。此时沿调用方核对接口，比只看补丁长度更能解释得分。

第 3、4、9 题的解析器均未返回测试项。第 3 题的 Go 遥测包构建失败，第 4 题在导入时找不到 `qutebrowser.common`，第 9 题的前端测试日志出现资源编译错误。表中这些题的零分表示宿主没有记录到相应的通过项。早期 27B 批次为 2/10，两次实跑使用的智能体代码也有变化，无法由这两次成绩单独估计换模型的效果。

### 从课程的十题入口连接自己的模型

课程的 `run_all.sh` 会为每道题启动独立容器，收集补丁并调用宿主评分器。`run_task.sh` 只把 `CS2680_API_KEY` 传入容器。在宿主终端设置的 `COURSE_BASE_URL` 无法随它进入容器。下面的准备脚本把容器能访问的模型地址和模型名写进这一次实验的入口，复制六份原版评测文件，并调用本教程的同一份 `madsLoop.py`。[本地批次准备脚本](prepare_local_batch.py)

```bash
python3 prepare_local_batch.py a2-ten-local \
  --base-url http://172.17.0.1:18311/v1 --model course-local
cd a2-ten-local
```

示例地址是 3090 主机上的 Docker 网桥转发端口。复跑时换成从自己的任务容器能打开的地址，并确认 `/v1/models` 返回你填入的模型名。`local-course` 是课堂本地端点使用的占位字符串。若已有固定版本的 SWE-bench Pro 宿主评分器，可用 `SWEBENCH_PRO_OS` 指向其目录。运行期间读 `run_logs/task_<编号>.log`，结束后对照 `run_all_results.md` 和 `pro_eval/eval_results.json`。

若复用旧的宿主评分器，在启动模型批次前，从实验目录运行下面的检查。指定模型的首次十题实跑中，宿主汇总为 0/10。日志显示，本地评分器只缓存了 Open Library 的脚本，其余九题都在启动测试前报了 `Script not found`。保留第一次的输出，换到包含全部十组脚本的同版本评分器后，用原先的 `patches.json` 就可以重新评分。

```bash
python3 - <<'PYTHON'
import json, os
from pathlib import Path

root = Path(os.environ.get("SWEBENCH_PRO_OS", "SWE-bench_Pro-os"))
tasks = json.loads(Path("evaluation_scripts/agent_task_input.json").read_text())
missing = [root / "run_scripts" / task / name for task in tasks
           for name in ("run_script.sh", "parser.py")
           if not (root / "run_scripts" / task / name).is_file()]
if missing:
    raise SystemExit("缺少评分文件：" + "\n".join(map(str, missing)))
print(f"{len(tasks)} 题的运行脚本和解析器均已找到")
PYTHON
```

准备好容器镜像和模型后，在实验目录启动整批任务。

```bash
CS2680_API_KEY=local-course bash evaluation_scripts/run_all.sh --workers 1
```

如果只需复评已生成的补丁，先让 `SWEBENCH_PRO_OS` 指向包含十组脚本的完整评分器，再运行下面三条命令。它们将新的评分保存在一个单独的目录，原始判分和首次候选均可继续对照。

```bash
replay=$(mktemp -d)
cp patches.json "$replay/"
MADSLOOP_REPO="$replay" NUM_WORKERS=1 bash evaluation_scripts/evaluate.sh
```

十个实测任务镜像中，七个已有 Python 3.10 以上的解释器，直接查询就能找到 `course-local`。另外三个镜像分别是两道 Ansible 和一道 Teleport；用原版 `run_task.sh` 跑环境探针，三次都成功引导出 Python 3.12.16，导入 OpenAI SDK 并从容器内查到模型。探针只检查运行环境，十个首份候选的宿主复评分另见前文。[十个镜像、三次引导和原脚本校验值](results/local-runner-preflight.json)

## 日志能交给评分器吗？

`--log` 的输出有六类事件：`run_start`、`api_request`、`api_retry`、`tool_call`、`tool_result`、`run_end`。每一类都有固定字段。运行框架缩小工具范围、回归检查通过等开发诊断可以打印到标准错误。在工具结果事件中保存的文本要与当次追加到消息历史中的文本一致。[原版日志规范](https://cs2680.seas.harvard.edu/assignments/assignment2#0-3-agent-logs-madsloop-logs)

```bash
python3 audit_log.py /path/to/madsLoop_logs
python3 -m unittest -v test_log_contract.py
```

第一条命令读取自己的会话文件，检查事件字段、轮次以及每次工具调用是否有对应结果。第二条使用预设模型回复触发一次 HTTP 503 重试、连续六次读取、注册回归检查、修改和结束；文件读取、编辑和 Python 测试都实际运行。它还逐字核对了一条 4,800 字符的工具结果与随后发送的消息。[检查器](audit_log.py) · [可复现的协议测试](test_log_contract.py)

### 用同一个模型跑一次可核对的修改

把[作业 1 的中位数练习](../01-mads-lens/latency-exercise)复制到一个新目录，初始化 Git 并跟踪其中三个文件。在隔离的练习容器中运行下面的命令。容器需要能访问本章的模型服务，初始 `report.py` 必须对运行智能体的用户可写。代码块中的两个路径请换成实际位置。

```bash
export COURSE_MODEL=qwen3.6-35b-a3b
python3 /path/to/madsLoop.py --log --regression-first --max-iterations 14 \
  -p 'Fix median_seconds in report.py. Average the two middle values for even input. Keep odd and empty behaviors. Run the existing tests and leave them unchanged.' \
  /path/to/exercise
python3 /path/to/audit_log.py ./madsLoop_logs
(cd /path/to/exercise && python3 -m unittest -v)
```

在 3090 主机上用三个 CPU 线程运行指定模型，最初 4 项测试通过 3 项。模型先读源码和测试，随后自己写了一个能复现错误的检查。正式修复只改动 `report.py`。总计 6 次模型请求、7 对工具调用和结果，最后以 `done` 结束。重新运行原有测试得到 **4/4**。最后的“回归检查通过”出现在标准错误中，JSONL 通过字段检查。[模型补丁](results/log-median-agent.diff) · [两次实跑的用量、结束原因和日志校验值](results/log-schema-3090.json)

第一次搭实验时，复制进去的源码不可写。模型成功复现了问题，替换工具却反复收到权限错误。14 次模型请求后工作区零改动，测试仍为 3/4。改用容器用户在练习目录内复制初始文件后才得到上面的 4/4。这个对照说明为什么需要同时读工具结果、最终补丁和独立测试。

旧版在 7 份自建题入口日志中的 5 份写入过 `focus_tools` 或 `probe_passed`，另外抽查的 10 份公开题日志都符合字段规范。可从结果文件查到各组原始计数。新版本把这两条诊断送往标准错误。

十题全部结束后，可以在本教程目录运行 `python3 summarize_batch.py /path/to/a2-ten-local`。程序把原版 Markdown 中的总分与逐题 JSON 对照，分别统计目标测试和已有行为测试，从每题的真实 JSONL 提取终止原因、轮数和模型用量。若某题未产生补丁或评测明细，对应字段保留为空；零字节补丁会单独记为 0 字节。复跑请使用新目录，以免把两次运行的日志归到同一份补丁上。[汇总程序](summarize_batch.py)

## 从空目录检查可交付的代码

[作业 2 代码包](results/assignment2-code.zip)解压后得到 `assignment2/`。根目录是智能体本身、容器环境脚本和课程原版六份评测文件。`mytest/` 只收录课程要求的四道自建题，包括每题的 Dockerfile、上游参考补丁以及前后两份评分日志。这个包使用课程指定的模型名和服务地址。个人报告、开发会话及视频需由提交者另行准备。

要从当前教程源码生成相同布局，在本目录执行：

```bash
python3 prepare_local_batch.py assignment2 --course-defaults
cd assignment2
python3 madsLoop.py --help
# 使用课程账号，且已在当前终端配置 CS2680_API_KEY 时运行
bash evaluation_scripts/run_all.sh
```

在自己的 3090 上复跑十题，请使用前文的 `--base-url` 与 `--model` 模式。解压版在 3090 主机的全新目录中验证过：四道自建题在无补丁的固定版本分别通过 2/4、2/4、2/5、3/5，应用各自上游参考补丁后分别通过 4/4、4/4、5/5、5/5。这里检查的是打包后的评分器和题目；模型候选的成绩见每题实验。[包校验值和八次评分记录](results/assignment2-code-checks.json)

使用同一份智能体和课程指定 35B 模型，四道自建题各完成一次独立生成和一次新会话复核。首轮整题通过 1/4，复核后通过 2/4。可以下载八份候选，在没有 GPU 的机器上分别重做评分。[逐题对照与复现命令](mytest/README.md#用作业指定的-35b-模型复核自己的补丁)
