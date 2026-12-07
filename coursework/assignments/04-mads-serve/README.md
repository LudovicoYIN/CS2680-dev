# 作业 4：Mads-Serve：掌握推理引擎

[学习目录](../../README.md)

先用[第十二章](../../../book/chapter-12/README.md)区分首字与全程，再按[第二十一章](../../../book/chapter-21/README.md)分别计算单、双客户端吞吐量。最后用[第十章](../../../book/chapter-10/README.md)的任务账本检查速度变化能否转化为更多成功题。

## 资料

- 作业说明：[中文版](../../../doc/zh-doc/assignments/assignment4.html) · [英文原版](https://cs2680.seas.harvard.edu/assignments/assignment4)
- [中文起始代码指南](../../../doc/zh-doc/assignments/assignment4-starter.html)
- [原版起始代码包](https://cs2680.seas.harvard.edu/assignments/assignment4.tar.gz)。首次实操时，在仓库根目录运行 `python3 coursework/fetch_starter.py 4` 准备此包。
- 作业讲解课件：[中文版](../../../doc/zh-doc/slides/assignment4.html) · [英文原版](https://cs2680.seas.harvard.edu/slides/assignment4.pdf)
- [第 21 讲：推理引擎展示](../../lectures/21-serving-engine-showcase/README.md)

[三分钟中文教学录像](results/serve-walkthrough.mp4)（8 个章节，合成旁白，附中文字幕）。第 2 章对照前缀缓存，第 4、5 章用实测比较解码槽与草稿模型，第 7、8 章查看二十道公开题的原始评分和一次真实回退。

## 单卡实验 · 第一个词为什么会等这么久

模型开始回答前要先处理输入。对于反复携带相同前缀的请求，可以用这段输入的 KV 缓存减少重复计算。这个实验固定模型、提示词、硬件和采样配置，只改变是否允许复用前缀。

### 启动可测量的服务

首次复现可先按[单卡环境指南](../../3090-lab.md)取回实跑所用的固定版本 GGUF，并用 SHA-256 校验整份文件。

实测环境为 RTX 3090 24 GiB，驱动 595.99.02，llama.cpp 提交 `d230ddd76`。使用已有的 Qwen3.8-27B UD-Q4_K_M GGUF 权重，文件大小为 16,464,440,224 字节。课程指定的 SGLang、Qwen3.6-35B-A3B NVFP4 和 RTX PRO 4500 构成另一套配置，性能数据分别记录。

```bash
export MODEL=/path/to/Qwen3.8-27B-UD-Q4_K_M.gguf
llama-server -m "$MODEL" -ngl 99 -c 16384 -np 1 --jinja \
  --host 127.0.0.1 --port 18309 --alias course-local
```

另开终端，在本作业目录执行以下命令。先看到健康状态，再开始测量。

```bash
curl -fsS http://127.0.0.1:18309/health
python3 probe.py > baseline.json
python3 prefix_experiment.py > prefix.json
```

基础探针使用三道有唯一答案的小题，分别考计算、字符串反转和严格 JSON 格式。各运行三次。实测 9/9 正确，单请求总耗时中位数 0.328 秒。[探针源码](probe.py) · [逐次输出与词元用量](results/baseline.json)

### 做一次只改变一个变量的对照

脚本构造 220 行相同的档案前缀，再追加三道不同的问题。并发槽固定为 1，使请求可命中同一槽位。按关闭、开启、开启、关闭的顺序运行四组，每组先预热一次，再计入三次请求。关闭思考输出并固定采样参数。时钟从发起请求开始，到客户端收到第一段可见文本为止。

| 允许复用前缀 | 正确数 | 首段可见文本等待时间中位数 |
| --- | ---: | ---: |
| 关闭 | 6/6 | 2.037 秒 |
| 开启 | 6/6 | 0.491 秒 |

这组固定负载节省约 1.55 秒。它测量的是单卡、单槽、重复长前缀的等待时间。要判断同样的设置能否加速智能体，还需测量完整任务中的模型调用、工具执行和重试。[对照实验源码](prefix_experiment.py) · [逐次原始数据](results/prefix.json)

**动手验证**　将前缀行数从 220 改为 20，先预测两组等待时间的差值，再重跑实验。如果开启缓存后仍要长时间等待，先检查提示词的开头是否真的逐字相同，以及并发配置是否让请求进入同一槽位。

### 把单条请求换成真正的修复任务

模型服务保持运行时，在另一终端运行下面的网桥转发。参数使用 Docker 默认网桥的实际网关 IP，模型端口沿用本节的 18309，代理容器连接网桥的 18311。需要终止转发时在该终端按 Ctrl+C。[本地转发脚本](model_bridge.py)

```bash
gateway=$(docker network inspect bridge --format '{{(index .IPAM.Config 0).Gateway}}')
python3 model_bridge.py "$gateway"
```

从本目录执行 `python3 ../03-mads-opt/prepare_case.py 4 24 navidrome-lab`，会生成包含一项公开任务的 A4 运行目录。这一题修复 Windows 日志换行，便于把注意力放在模型服务与评分器的配合上。进入该目录，运行 `bash evaluation_scripts/prepare_images.sh`。设置 `A3_API_UPSTREAM=http://<网桥地址>:18311`、`CS2680_MODEL_STANDARD=course-local`、`CS2680_API_KEY=local-only` 后执行 `python3 evaluation_scripts/run_all.py --limit 1`。保留 `run_all_results.md` 和模型侧计时，两者分别回答「补丁通过了吗」和「服务在什么地方节省了时间」。

在 3090 上对这道题做了两次独立运行。模型、引擎配置、起始提交和评分器相同，变化项是智能体何时从读文件转到写补丁。输入词元为每次 API 调用报告的累计值，包含每轮历史。

| 智能体 | 模型请求 | 累计输入词元 | 累计输出词元 | 提交补丁 | 本题官方评分 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 由模型自由选择工具 | 32 | 213,771 | 1,530 | 0 字节 | 0/1 |
| 为编辑单设结构化请求 | 19 | 111,425 | 1,324 | 1,681 字节 | 1/1 |

这个对照改动了智能体。前面前缀复用实验改动的是服务端缓存策略。将两个实验的测量对象分别记在笔记里，就能解释为什么单题通过率、模型请求数和首字等待时间要分别测量。[课程评分与模型用量](results/navidrome.json)

### 测试较长输出的解码吞吐

只有几枚词元的正确答案适合做连通性检查。要比较解码速度，可以改用固定结构的较长输出：每次提供 16 个连续整数，要求模型逐一返回整数及其后继，最后将 JSON 解析出来验证每一项。基准预热 1 次，随后计时 4 次。它报告首段可见文本延迟，以及“完成词元总数 / 整批墙钟时间”的吞吐。请求并发为 2 时，两条请求的耗时可能重叠。

```bash
MODEL=/path/to/target.gguf bash serve_3090.sh baseline
# 在另一个终端运行
python3 decode_benchmark.py --workers 1 --out baseline-single.json
python3 decode_benchmark.py --workers 2 --out baseline-pair.json
```

放在同一 GPU 上分别启动 `baseline`、`parallel2` 和 `draft` 可以比较不同启动参数。双槽配置使用 32,768 的总上下文；推测解码配置还需设置兼容的 `DRAFT_MODEL`。比较时使用相同题组，核对通过数，并把同期是否有其他客户端请求写进记录。[3090 启动配置](serve_3090.sh) · [长输出基准](decode_benchmark.py)

此次在同一台 3090 上与其他作业共享推理服务。单客户端顺序发送的 4 个请求全部答对，共输出 1,047 个词元，整批用时 60.86 秒，折合 17.20 词元/秒，首段可见文本的中位等待时间为 9.12 秒。排队时间计入这组数据，要测双槽或推测解码带来的差异，还需在独占服务上重复基线。[逐请求输出和服务端计时](results/decode-shared-baseline.json)

课程提交要求保留原模型和权重，允许使用同一模型自带的多词元预测头。这里的独立 DFlash 草稿权重是 3090 拓展实验，课程排行榜规则排除了这种配置。

### 把真实作业转换成 SGLang 压测

Navidrome 实跑的 19 次模型请求里，输入长度中位数为 5,968 个词元，输出中位数为 39 个。用这两个数字设定压测，可以模拟「读一段较长的仓库上下文、生成一个较短的工具调用」的负载。下面的命令生成合成的维护记录，固定随机种子和输入输出长度。它会发出 1 个预热请求和 10 个计时请求。最大客户端并发设为 2，当前服务有 1 个解码槽。

```bash
python3 -m venv .bench-env
source .bench-env/bin/activate
python -m pip install --no-deps sglang==0.5.6.post2
python -m pip install aiohttp numpy pybase64 requests datasets pillow tqdm transformers==4.57.6
python make_bench_data.py maintenance.json
# 使用对应 GGUF 原模型的 tokenizer.json、tokenizer_config.json 和 config.json 所在目录
export TOKENIZER_DIR=/path/to/qwen-tokenizer
BENCH=$(python -c 'from importlib.metadata import distribution; print(distribution("sglang").locate_file("sglang/bench_serving.py"))')
HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false python "$BENCH" \
  --backend sglang-oai --base-url http://127.0.0.1:18309 --model course-local \
  --tokenizer "$TOKENIZER_DIR" --dataset-name random --dataset-path maintenance.json \
  --random-input-len 5968 --random-output-len 39 --random-range-ratio 1 \
  --num-prompts 10 --max-concurrency 2 --seed 2680 --warmup-requests 1 \
  --output-file measured.jsonl
```

本次客户端通过 SSH 转发访问同一个 llama.cpp 服务。先用中文、Python 代码和带数字的混合文本核对服务端与客户端的分词 ID，三组一致。压测期间，课程智能体也在使用该服务。10 个请求全部完成，整批用时 **548.09 秒**；工具报告 59,680 个输入词元、390 个输出词元。首个词元的中位等待为 **89.39 秒**，首词元之后的每词元中位耗时为 **24.36 毫秒**。整批输出吞吐仅 **0.71 词元/秒**：按整批时间计算的吞吐把排队、长输入处理和解码都算进去了。这个客户端记录无法把等待精确分摊给前两个环节。[测量记录与分词器版本](results/sglang-shared.json) · [SGLang 官方压测说明](https://docs.sglang.io/docs/developer_guide/benchmark_and_profiling)

要做配置之间的独占对照，先为实验留出这张 GPU，再运行以下命令。脚本依次为每种配置启动独立进程，测试单请求与双请求并发，记录启动耗时、显存和逐请求结果，最后重复一次基线。可以从每个子目录的 `server.log` 核对实际启动参数与失败原因。[实验运行器](compare_profiles.py)

```bash
export LLAMA_SERVER=/path/to/llama-server MODEL=/path/to/target.gguf
export DRAFT_MODEL=/path/to/compatible-draft.gguf
python3 compare_profiles.py engine-study
```


Navidrome 这一次从原始调度器打开任务到关闭任务用了 **231.035 秒**，交卷补丁为 1,681 字节，最终评分 1/1。它包含模型、工具和评分各阶段的时间。要复算自己的完整任务耗时，可在作业 3 目录对作业 4 的运行目录执行 `python3 summarize_run.py /path/to/completed/assignment4`。[调度器时间与最终评分](results/navidrome-dispatcher.json)

### 三道系统清单题 · 相同的请求数，完成时间相差多少

三道公开题都使用同一台 3090 上的模型，由课程调度器各评分两次。计时从第一道题打开到最后一道题关闭，共 **65 分 5 秒**，整题通过 **0/3**。表中编号沿用公开题库，评分是每道题最后一次的逐项检查。

| 公开题 | 模型请求 | 单题用时 | 最终补丁 | 通过的检查 |
| --- | ---: | ---: | ---: | ---: |
| 8 | 50 | 14 分 54 秒 | 7,585 字节 | 0/7 |
| 10 | 50 | 26 分 44 秒 | 1,361 字节 | 3/7 |
| 11 | 50 | 23 分 20 秒 | 13,033 字节 | 0/7 |

三题都在迭代上限结束。第 11 题留下的补丁最大，却没有通过任何一项检查；第 10 题的补丁最小，通过了三项。复盘时可先在 JSON 中比较每题的输入与输出词元总数，然后查看它何时首次修改源文件。共享服务也承担了其他课程请求，因此单题时间包含排队、工具执行和评分。[计时、模型用量和两轮原始评分](results/package-inventory-dispatcher.json)

### SGLang 服务端 · 准备 3090 的原生运行环境

在 3090 主机新建 Python 3.11 环境，通过 PyPI 安装了课程指定的 SGLang 0.5.20 和 PyTorch 2.13.0+cu130。导入两个库后，PyTorch 读出 CUDA 13.0、Ampere 计算能力 `(8, 6)`。下面的命令可复查安装和 GPU 识别。

```bash
uv venv sglang-env --python 3.11
uv pip install --python sglang-env/bin/python --index-url https://pypi.org/simple sglang==0.5.20
sglang-env/bin/python -c 'from importlib.metadata import version; import torch; print(version("sglang"), torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_capability())'
```

原生服务实验选用本机已有的 Qwen3.5-4B BF16 权重。两个 safetensors 分片逐字节计算的 SHA-256 都与上游固定版本 `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a` 相符。用 `AutoConfig.from_pretrained(..., local_files_only=True)` 读出了 32 层、隐藏维度 2,560；SGLang 参数解析器接受了纯文本模式、4,096 上下文、Triton 注意力和 PyTorch 采样。下方的[原生 SGLang 实测](#native-sglang-check)记录了启动后的整卡显存与服务吞吐。前面表中的首次延迟和吞吐来自 llama.cpp 服务。[固定权重版本](https://huggingface.co/Qwen/Qwen3.5-4B/tree/851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a) · [SGLang 0.5.20](https://pypi.org/project/sglang/0.5.20/)

### 从模型服务到一次真实的目录编辑

在 20 道公开题批次中，OpenLibrary 第 12 题已经单独完成。模型用了 32 次请求修复书目目录的 Markdown 编辑，第一次提交通过原版评分器的 13/13 项检查。跟着实验把「闽南」改成「闽南访谈」，检查作者、页码和含竖线的附注是否还在。只应用生产代码改动，三项自建课堂检查从 0/3 升到 3/3。[可运行的目录编辑实验](toc-lab/README.md)

### 231 秒去了哪里

用课程自己的代理日志可以区分「任务开着」和「HTTP 请求还没返回」。`run_logs/task_times.tsv` 记录宿主打开和关闭任务的时刻；`run_logs/proxy.log` 为每个完成的模型请求记录状态码及耗时，精度为 0.1 秒。下载本仓库后，在本作业目录对一次已结束的运行执行以下命令。

```bash
python3 proxy_timing.py /path/to/completed/assignment4
```

| 本机真实批次 | 完成的模型请求 | 完整任务窗口 | 模型 HTTP 耗时之和 | 单次中位数 | 单次 P95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Navidrome | 19 | 231.035 秒 | 224.6 秒 | 6.6 秒 | 60.1 秒 |
| 三道软件清单题 | 150 | 3,905.350 秒 | 3,707.6 秒 | 21.0 秒 | 64.0 秒 |

这两次智能体按顺序请求模型，任务时间段也没有重叠。模型请求累计占任务墙钟时间约 **97.2%** 和 **94.9%**。P95 按升序取第 ⌈0.95 × 请求数⌉ 项，19 次请求的 P95 恰好就是最慢的一次。Navidrome 只花约 6.4 秒在这些 HTTP 请求以外，评分器单独报告用时 3 秒。面对这组数据，优化几毫秒的文件操作很难解释整题速度上的明显变化。代理计时包含排队、处理提示词、生成和传输；要进一步拆分它们，需要服务端指标。[逐批测量](results/proxy-timing.json) · [计算程序](proxy_timing.py)

动手复盘时，从 `proxy.log` 找出 Navidrome 最慢的请求，再用时刻对应 `madsServe_logs/0/run.jsonl` 的 `api_request`。本次是第 16 次调用，耗时 60.1 秒，输入 8,501 个词元、输出 146 个。第 11 次生成了更多内容（335 个词元），却只用了 19.2 秒。两条记录就足以检验「耗时最长的一次一定输出最多」这个猜想。对并发客户端，请求可能重叠，直接相加会重复计算同一段墙钟时间。

## 在同一张 3090 上跑完 20 道公开题

同一个智能体按顺序领取 20 道公开题，从第一题打开到最后一题关闭用了 **1 小时 52 分 12 秒**。首次提交有 6 题通过全部检查，允许修改并重新评分后，最终 **7/20**。这一批来自公开起始题；课程排行榜另有 26 题和独立的计时规则。[20 道题的原版判分和用量](results/public-20-dispatcher.json)

![每行一道公开题，空心点为首轮通过率，绿点为最终通过率。第 2 题从 0/7 升到 7/7，第 19 题从 0/7 升到 2/7。](results/public-20-grading.png)

看图时先找公开题号 **2** 和 **23**。Flipt 第 2 题从 0/7 变成 7/7，整题增加一分。Element Web 第 23 题两次都是 107/108，仍得零分。再看 **20**：图上初次和最终两个点重合，中间其实经历了 **15/18 → 0/18 → 15/18**。第三次提交恢复了第一份 2,026 字节的补丁，两份的 SHA-256 完全相同。回退保住了已通过的 15 项，该题仍有 3 项需要修复。[回退的三份补丁校验值](results/public-20-timing.json)

模型共收到 865 次带用量的回复，累计输入 5,607,086 个词元、输出 85,415 个。代理独立记下 865 次 HTTP 200，总耗时 5,399.2 秒，约占 6,731.678 秒任务窗口的 80.2%。原版评分器执行 37 次评分，记录用时合计 1,094 秒。与上面单道 Navidrome 的 97.2% 相比，多题运行中评分本身也占了明显时间。这份记录可以用来估算本机该批工作负载的开销。

从本作业目录执行下列命令可准备同一批题。再按前文设置本地模型、网桥和任务镜像，从新目录运行原版 `python3 evaluation_scripts/run_all.py`。所选公开题号和当前运行器的代码版本都会影响成绩。要复用本次智能体的确切版本，可从[实跑源码包](../../source-packages.md)解压 `src/`。

```bash
python3 ../03-mads-opt/prepare_case.py 4 \
  24,3,7,14,12,22,23,15,16,13,18,17,19,21,1,4,2,0,5,20 a4-twenty
# 原版调度器结束后，在本作业目录复算
python3 ../03-mads-opt/summarize_run.py a4-twenty --traces a4-twenty/madsServe_logs > measured.json
python3 proxy_timing.py a4-twenty
# 画图需要 Matplotlib 和可显示中文的字体
python3 plot_grading.py measured.json measured.png --font /path/to/chinese-font.ttf
```

<a id="engine-comparison"></a>

## 两个客户端为什么能更快，也可能等得更久

先预测：模型只有一个解码槽时，把客户端并发数从 1 改到 2，第二个请求多久能看见第一个字？关闭其他课程推理请求，依次启动单槽、双槽、带草稿模型的单槽，再重启单槽基线。每组先预热，再对四组整数生成并逐项校验 JSON。四种配置各测两个客户端并发数，**32 个计时请求全部正确**；每批四个请求都输出 1,047 个词元。[原始回答、分词计数与服务端计时](results/engine-profiles-3090.json)

**延伸阅读**　[Datawhale《Zero-to-SGLang》〈Benchmark 入门〉第 3.2 节](https://github.com/datawhalechina/zero-to-sglang/blob/deaa48bc6d8b3efe31e6038d1e313ee4b8f7ba45/course-material/ch/part1/第5章_Benchmark入门.md#32-吞吐类指标)区分按请求数和按词元数统计的吞吐。从原始记录取出一批请求的墙钟时间，用 1,047 个输出词元算出吞吐，再从下表读出同组请求的首段等待中位数。

| 服务配置 | 就绪时整卡显存 | 1 客户端吞吐（词元/秒） | 1 客户端首段等待中位数 | 2 客户端吞吐（词元/秒） | 2 客户端首段等待中位数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 单槽，16,384 上下文 | 16,817 MiB | 41.80 | 0.276 秒 | 41.46 | 6.581 秒 |
| 双槽，总上下文 32,768 | 17,991 MiB | 41.62 | 0.278 秒 | 68.16 | 0.522 秒 |
| 单槽，DFlash2 草稿 | 18,949 MiB | 87.06 | 0.331 秒 | 87.32 | 3.292 秒 |
| 重复单槽基线 | 16,817 MiB | 41.55 | 0.278 秒 | 41.40 | 6.588 秒 |

只有一个槽时，加一个客户端几乎没有改变整批吞吐，排在后面的请求却要等前一个请求释放槽位。双槽下，两个客户端的吞吐比首次单槽基线高约 **64%**，首段等待由 6.581 秒降到 0.522 秒。读表时可以用「总上下文 / 槽数」算出这两种配置给每个槽分配的上下文，均为 16,384。实验机保留了原有桌面进程，每轮加载模型前整卡已使用 517 MiB。

推测解码这一组适合回答另一个问题：输出很规律时，目标模型愿意接受多少草稿词元？在单客户端的四个计时请求里，服务端合计报告 **786 个草稿词元、接受 785 个**。相同结构的输出让这批任务达到 87.06 词元/秒，比首次单槽基线快约 2.08 倍。它仍然只有一个槽，因此双客户端的排队延迟高于双槽。下文用相同的二十道仓库修复题测量真实代码编辑中的接受率。

### 取得本次实测的草稿权重

实验机对整份 1,143,006,816 字节的 GGUF 重新计算 SHA-256，与 Z Lab 固定版本的 LFS 对象一致。可先完成[目标模型的获取与校验](../../3090-lab.md)，再从本作业目录运行以下命令。[草稿文件固定版本](https://huggingface.co/z-lab/Qwen3.8-27B-DFlash2-GGUF/blob/2d9571f8ce46e151f61c6499c99dee6079e1d610/Qwen3.8-27B-DFlash2-Q4_K_M.gguf)

```bash
export DRAFT_MODEL="$PWD/Qwen3.8-27B-DFlash2-Q4_K_M.gguf"
curl -fL --retry 3 -o "$DRAFT_MODEL" \
  https://huggingface.co/z-lab/Qwen3.8-27B-DFlash2-GGUF/resolve/2d9571f8ce46e151f61c6499c99dee6079e1d610/Qwen3.8-27B-DFlash2-Q4_K_M.gguf
printf '%s  %s\n' 1a25c56858e1ebe93f2718ac1d49d1151f9323325c1bbfd6209370f4db131ebd "$DRAFT_MODEL" | sha256sum --check
python3 compare_profiles.py engine-study
```

### 把草稿解码带回同一批公开题

要比较整份作业的时间，请创建两个新的二十题目录，两次都按上文相同顺序选题，并从同一份 `results/submission.zip` 恢复 `src/`。先用 `bash serve_3090.sh baseline` 启动目标模型，在另一终端运行第一份原版调度器。等第一批结束，停止自己启动的服务，设置已校验的 `DRAFT_MODEL`，改用 `bash serve_3090.sh draft > draft-server.log 2>&1`。等待服务就绪后再运行第二批。两次都保持 16,384 词元上下文、单槽、模型别名和智能体代码一致。

两份调度器完成后，从本作业目录生成对照。每个 `run_all_results.md` 都应已写出。比较程序核对逐题实例顺序，同时给出整题得分、总时间、逐题时间差和草稿接受率。接受率按每个服务请求实际接受与实际生成的草稿词元数加总。为使记录对应这批作业，草稿服务和日志应由本批任务独占。[对照程序](compare_course_runs.py)

```bash
python3 ../03-mads-opt/summarize_run.py a4-twenty --traces a4-twenty/madsServe_logs > baseline.json
python3 ../03-mads-opt/summarize_run.py a4-twenty-draft --traces a4-twenty-draft/madsServe_logs > draft.json
python3 compare_course_runs.py baseline.json draft.json --draft-log draft-server.log
```

两批按相同顺序跑完二十题，目标模型、上下文、单槽设置和温度 0 相同。运行前核对了 28 个文件，包含任务配置、智能体和评分脚本。两批评分器累计用时分别为 1,094 秒和 1,093 秒。[运行输入清单](results/public-20-draft-inputs.json) · [草稿配置逐题判分](results/public-20-draft-dispatcher.json)

| 实测项目 | 单槽基线 | 单槽加 DFlash2 |
| --- | ---: | ---: |
| 首次提交整题通过 | 6/20 | 5/20 |
| 最终整题通过 | **7/20** | **5/20** |
| 第一题打开至最后一题关闭 | 1 小时 52 分 12 秒 | **1 小时 17 分 31 秒** |
| 完成的模型请求 | 865 | 879 |
| 模型代理响应时间中位数 / P95 | 3.9 / 18.7 秒 | 2.0 / 10.6 秒 |
| 模型代理累计响应时间 | 5,399.2 秒 | 3,326.6 秒 |

草稿服务的 879 条逐请求报告合计生成 69,933 个草稿词元，目标模型接受 62,604 个，接受率 **89.52%**。真实修复的接受率低于前面规律 JSON 输出的 785/786。整批节省 **34 分 41 秒（30.9%）**；按单题配对，有 16 题更快，4 题更慢。图中向右表示节省时间，向左表示该题变慢。[完整配对记录](results/public-20-draft-comparison.json) · [草稿配置代理计时](results/public-20-draft-proxy.json)

![二十道公开题启用 DFlash2 前后的分钟差，16 题节省时间，4 题变慢](results/public-20-draft-times.png)

得分差集中在两道题。Element Web 第 22 题在基线通过 156/156，草稿批次两次均为 155/156；只差一项便丢掉整题。Flipt 第 2 题在基线重试时从 0/7 升到 7/7，草稿批次重试后仍是 0/7。其余 18 题的最终通过状态相同。两批产生的补丁和请求数有差异，共享主机上也有其他 CPU 实验。这一次可以确认耗时与成绩的实际变化；要估计更换解码方式后的平均成绩，还需重复整批实验。

<a id="native-sglang-check"></a>

### 原生 SGLang 排障 · 权重加载完，接口为什么仍返回 500

SGLang 0.5.20 在这张 3090 上完成了 Qwen3.5-4B 的权重加载，加载阶段耗时 3.55 秒，日志报告该阶段显存用量为 8.62 GB。接着 `/model_info` 和 `/v1/models` 连续返回 HTTP 500。调用栈停在 FastAPI 遥测中间件的 `get_logger`：FastAPI 传了位置参数，当前安装的 OpenTelemetry API 要求这些参数使用关键字。

把问题缩成一个只返回 `{"answer":"ok"}` 的本地 FastAPI 路由，同样的 FastAPI 0.165.1 配 OpenTelemetry API 1.46.0 返回 500，换成 1.45.0 返回 200。这个小实验不需要加载模型就能复现依赖问题。重启模型服务时为新进程选择空闲回环端口；原端口刚关闭时再次绑定也可能报地址占用。[HTTP 对照结果](results/sglang-dependency-check.json) · [启动与测量脚本](sglang_3090.py)

```bash
uv pip install --python sglang-env/bin/python --index-url https://pypi.org/simple \
  --no-deps --target ./telemetry-fix 'opentelemetry-api==1.45.0'
PYTHONPATH="$PWD/telemetry-fix" python3 sglang_3090.py \
  /path/to/Qwen3.5-4B native-study --python sglang-env/bin/python
```

修正遥测依赖后，用 BF16 权重、4096 词元上下文和 Triton 在同一张 3090 重启。服务在 37.04 秒后就绪，整卡已用显存从 512 MiB 增至 17,350 MiB。客户端逐条收集流式正文，核对了乘法 `17 × 23 = 391`、倒写 `stressed` 得到 `desserts`、以及要求紧凑格式的 JSON 数组。三项全部匹配。第一条等了 304 毫秒才看到正文，后两条各约 36 毫秒。

接着使用 SGLang 自带的压测客户端。每轮先预热一次，再按相同种子发送 8 个请求，每个请求输入 128 个词元、输出 16 个。运行脚本后，将自己的输出吞吐与首词元耗时同时填入下表比较。[3090 请求、参数与压测数据](results/sglang-native-3090.json)

| 最大并发 | 完成请求 | 总输出吞吐（词元/秒） | 首词元耗时中位数 | 首词元耗时 P95 |
| --- | --- | --- | --- | --- |
| 1 | 8/8 | 66.24 | 47.0 毫秒 | 48.5 毫秒 |
| 2 | 8/8 | 97.90 | 78.2 毫秒 | 219.1 毫秒 |
| 1（复测） | 8/8 | 66.96 | 46.3 毫秒 | 48.1 毫秒 |

在这组短请求上，并发从 1 调到 2，总输出吞吐增加约 48%，但首词元耗时中位数也增加了 31 毫秒。每轮只有 8 个样本，P95 容易受单次等待影响。上面的 27B 量化实验用了不同模型和负载，分别在各自实验内比较配置。
