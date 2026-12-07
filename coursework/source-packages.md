# 从实跑目录取出作业代码

课程的宿主机会把学生代码放进一份新的起始环境。打包时从 `starter_code/` 这一层开始。作业 2 的[代码包及检验记录](assignments/02-mads-loop/README.md#从空目录检查可交付的代码)含原版十题入口和四份自建题。下面三包保留了 3090 实验机上对应运行目录的源码快照，解压后的第一层就是评分器查找的目录。

| 作业及下载 | 代码来自哪次实验 | ZIP 根目录 | 文件数 |
| --- | --- | --- | ---: |
| [作业 3 · src.zip](assignments/03-mads-opt/results/src.zip) | 五道公开题整批实跑 | `src/` | 6 |
| [作业 4 · submission.zip](assignments/04-mads-serve/results/submission.zip) | 二十道公开题批次 | `src/`、`engine/` | 9 |
| [作业 5 · submission.zip](assignments/05-mads-stack/results/submission.zip) | 为四道系统题准备的通用智能体 | `src/`、`engine/` | 10 |

作业 4、5 的 `engine/` 均沿用各自原版的 SGLang 配置。逐字节比对过 `engine.json`、`flags.txt` 和 `launch.sh`。课程集群会提供 NVIDIA NVFP4 权重和 `a4-serve` 启动程序。要在 3090 重做这里的实验，先按[单卡环境](3090-lab.md)启动实验模型，再用对应作业的调度器连接它。课程排行榜尚未运行这些包。

## 在自己的运行目录重做

下面的命令从当前的源码生成新包，输出用临时目录隔开，避免旧 ZIP 中的文件混入这一次。先进入已准备好的作业目录，并确认 `ls src` 能看到 `agentic_loop.py`。

```bash
out=$(mktemp -d)
# 作业 3
zip -X -r "$out/src.zip" src
unzip -t "$out/src.zip"
# 作业 4 或 5
zip -X -r "$out/submission.zip" src engine
unzip -Z1 "$out/submission.zip"
```

作业 5 要特别核对 `src/sandbox_server.py` 来自作业 5。它需要进入每个镜像自己的工作目录，本课程实跑的日历题使用 `/app`，Coq 题使用 `/workspace`。原版宿主会另外提供 `dispatcher/` 和 `evaluation_scripts/`。会话归档是独立的课程交付物。

## 校验下载和入口

下载后可用 `sha256sum 文件名` 核对内容。macOS 使用 `shasum -a 256 文件名`。

| 包 | SHA-256 |
| --- | --- |
| 作业 3 | `86ce9bca97c47b20afc8bf8a96c00026b34bbfe5b7d1c35c0b164fd7b2cc8c24` |
| 作业 4 | `298a274f821cf07a316baaba52bc3dcd4e69896a3a24a29b1ecacc55efdd0011` |
| 作业 5 | `640581055e3c689f38997360a19c5737a4fc06dff286e325c4791bc319d4c9c7` |

三个包都在 3090 主机上解压到新目录，与各自运行目录逐文件比对，然后用原版代理镜像离线启动。作业 3 使用 `madsOpt.py`，作业 4、5 使用 `madsServe.py`。每个入口都成功向调度器发出 `next_task`，读取预先放置的停机标记后正常退出。这项检查能发现多套了一层目录、漏打包模块或入口无法导入等问题。实际题目的通过数见[作业实跑记录](assignments/README.md)。
