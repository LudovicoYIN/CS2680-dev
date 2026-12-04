# 从一张棋盘图找全白方的一步将死

作业 5 的 `chess-best-move` 只给一张 PNG，要求把白方的最佳着法写进 `/app/move.txt`。每行用起点和终点表示一步棋。先从图中读出局面，再枚举合法着法。这样发现第二个答案时，可以解释第一个答案为什么还不够。[原版题面](https://github.com/laude-institute/terminal-bench-2/blob/69671fbaac6d67a7ef0dfec016cc38a64ef7a77c/chess-best-move/instruction.md)

## 取出原图，先自己找一步

在本教程目录打开终端。下列命令从原版镜像取图，并为后续实验新建临时目录。

```bash
IMAGE=alexgshaw/chess-best-move:20251031
LAB=$(mktemp -d)
docker run --rm --network none --entrypoint cat "$IMAGE" \
  /app/chess_board.png > "$LAB/chess_board.png"
```

用图像查看器打开这张 640 × 640 的棋盘。左下角是 a1，黑王在 f5。先自己找一个能将军的白方走法，再检查黑方能否吃掉将军的棋子、堵住攻击线，或者让王走开。记下答案，再读下一节。

## 把图转换成可以核对的局面

每格是 80 × 80 像素。在这套图案里，黑子用接近纯黑的墨色，白子用接近纯白的轮廓，坐标字母和格子底色则使用棕色。选出每种棋子的一格作样本，脚本将其墨色像素的位置与其他格子比较。两个轮廓交集除以并集就是相似度。脚本遇到匹配不足或两个候选过于接近的格子，会给出格名供人回看。这套样本适用于本图的朝向、尺寸和配色。[识别和枚举代码](board_moves.py)

```bash
uv pip install --python python3 --target "$LAB/python" chess==1.11.2
LABELS='a8=r,c8=b,d8=q,c6=n,f5=k,a6=p,a1=R,c1=B,e1=K,e2=Q,c3=N,a3=P'
docker run --rm --network none \
  -v "$PWD/board_moves.py:/lesson/board_moves.py:ro" -v "$LAB/python:/lesson/python:ro" \
  -v "$LAB:/out" -e PYTHONPATH=/lesson/python --entrypoint sh "$IMAGE" -c \
  'python3 /lesson/board_moves.py chess_board.png --labels "$1" --output /app/move.txt &&
   cp /app/move.txt /out/move.txt' sh "$LABELS"
cat "$LAB/move.txt"
```

先对照程序打印的八行棋盘。原图有 25 枚棋子，第 5 横线从 d5 到 h5 依次是黑马、白兵、黑王、黑象、白兵。因此这一横线写成 FEN 是 `3nPkbP`。整盘的棋子位置如下。

```text
r1bq1r2/1p3pp1/p1n1p3/3nPkbP/8/P1N5/1P2QPP1/R1B1K2R
```

## 为什么输出要有两行

按无易位权利处理时，白方有 40 步合法着法。程序逐个走一步，检查黑王是否被将军以及黑方是否还存在合法应对，然后撤销这一步。只有两步能立即结束对局。

| 文件中的着法 | 棋谱写法 | 将军来自哪里 |
| --- | --- | --- |
| `e2e4` | `Qe4#` | 白后从 e2 到 e4，沿对角线攻击 f5。c3 的白马保护 e4。 |
| `g2g4` | `g4#` | 白兵从 g2 前进两格到 g4，直接攻击 f5。 |

图片无法还原白王和两只白车是否移动过。分别按无易位权利、仅长易位、仅短易位和两边都有权利试算，四种情况都得到同样两步。将生成的两行文件交给课程原版宿主评分器，获得奖励 1。另一次在干净容器中直接执行原题 pytest，也通过了 1/1。[局面、四次枚举与评分记录](../results/chess-board-replay.json)

## 三种读图方式得到了什么

| 方法 | 在这张图上的实测结果 |
| --- | --- |
| 通用文本智能体编写图像检查脚本 | 52 秒内完成 18 次有用量记录的模型回复，取得了图片尺寸和分块颜色统计。此后模型接口返回 BadRequest，原版评分器读取 `/app/move.txt` 时报告文件不存在，正式批次得分为 0。 |
| Qwen3.5-4B 直接看整张图并输出 FEN | 相同提示和贪心解码独立运行两次，答案相同。64 格中有 24 格匹配，包含 21 个空格。25 个有棋子的格子只认对 3 个，两方的王均缺失。 |
| 人工标定图中 12 种棋子，再做形状匹配和规则枚举 | 识别结果和逐格人工抄录一致，两步将死着法全部通过宿主评分。 |

要复查视觉模型，使用本地完整 Qwen3.5-4B 权重和包含 Transformers 5.12.1、PyTorch 2.13.0 的实验环境。下面的脚本在 CPU 上用 4 个线程、FP32 推理。两次生成各约 52 秒，3090 当时在跑通用智能体。输出原样保存在 JSON 中。[读图脚本](transcribe.py) · [两次原始回复和逐格对照](../results/chess-vision-transcription.json)

```bash
CUDA_VISIBLE_DEVICES="" python3 transcribe.py /path/to/Qwen3.5-4B \
  "$LAB/chess_board.png" "$LAB/model-read.json"
```

复盘时可以分别指出三处错误会出现在哪里。把 d5 的马认错，会改变候选局面。漏掉一种合法着法，会漏答。即使分析正确，忘记把两行写到题目指定的路径，评分器也取不到结果。

## 从 BadRequest 找到具体原因

对齐任务轨迹、代理时间和模型服务日志，棋盘题结束前最后一个请求为 18,595 词元，服务上下文只有 16,384 词元。之前的智能体按字符数压缩历史，反复抄入的像素统计含有大量数字，字符上限在这里没有挡住超限。新版收到服务明确的上下文拒绝时，保留原系统指令和完整题面，从最近的工具观测中提取有限长度的首尾内容，只重试一次。已经完成的工具操作保留在工作目录里。[智能体实现](../../03-mads-opt/repository_solver.py)

用真实像素输出在另一台服务进程上单独提了一个小问题：“刚才查看的 PNG 文件叫什么？” 这次服务在 CPU 上加载同一份 27B 量化权重，窗口设为 4,096。第一次请求有 15,735 个词元并被拒绝；恢复后历史从 11 条缩至 3 条，模型收到 76 个输入词元，回答 `chess_board.png`。原批次的棋盘成绩保留为零。这次实验只验证了接口恢复和证据保留。[服务计数与错误对照](../results/context-size-recovery.json) · [用自己的课程轨迹复现](check_context.py)

```bash
python3 check_context.py /path/to/fresh/starter_code /path/to/chess/run.jsonl \
  --base-url http://127.0.0.1:18325/v1
```

将同一张图交给带有视觉投影器的 27B 量化模型，要求和 4B 实验一样，只抄录棋局。27B 在 CPU 上独立认对了 46/64 格，其中有棋子的格子认对 11/25；它把白王放在 g1，漏掉了黑王。对于这种可以逐格对照的问题，报告对了多少空格、有多少棋子认错，比只问“模型能不能看图”更能说明它能承担哪一步。[27B 的原始转录与逐格结果](../results/chess-27b-vision.json)
