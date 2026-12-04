# 让 Coq 检查自然数加法交换律

作业 5 的 `prove-plus-comm` 给了一份写到一半的证明。我们要补齐两个分支，生成 `plus_comm.vo`，并让 Coq 说明这个定理依赖哪些公理。[课堂参考证明](plus_comm.v)

## 先看原稿卡在哪里

在本目录打开终端。原版镜像的工作目录是 `/workspace`。容器自带 Coq 8.18.0，编译和下面的交互实验都可离线运行。

```bash
IMAGE=alexgshaw/prove-plus-comm:20251031
docker run --rm --network none --entrypoint sh "$IMAGE" \
  -c 'pwd && cat plus_comm.v && coqc plus_comm.v'
```

原稿已经引入自然数 `n` 和 `m`，并对 `n` 作归纳。两个分支各用 `admit` 跳过了一个目标。编译器在 `Qed.` 拒绝保存证明，报告 `Attempt to save a proof with given up goals`。

## 在交互窗口看两个目标怎样消失

运行 `docker run -it --rm --network none --entrypoint coqtop "$IMAGE" -quiet`，将参考证明逐句输入，每个句号后查看当前目标。Coq 按加法的第一个参数递归，`simpl` 能化简 `0 + m` 和 `S n' + m`。右侧相应的化简需要引理。

| 分支 | 输入 | 屏幕上的目标 |
| --- | --- | --- |
| 零 | `simpl.` | `m = m + 0` |
| 零 | `rewrite Nat.add_0_r.` | `m = m` |
| 后继 | `simpl.` | `S (n' + m) = m + S n'` |
| 后继 | `rewrite IHn'.` | `S (m + n') = m + S n'` |
| 后继 | `rewrite Nat.add_succ_r.` | `S (m + n') = S (m + n')` |

每个分支最后的 `reflexivity.` 都发生在等号两侧已经相同时。可以试着删去 `rewrite Nat.add_succ_r.` 再编译。我们在原版镜像中得到 `Unable to unify "m + S n'" with "S (m + n')"`。这条消息指出了被省略的步骤需要连接的两个表达式。

## 编译并复核证明

把本目录的证明送入全新容器。在同一个容器中加载刚生成的编译文件并检查依赖。

```bash
docker run --rm -i --network none --entrypoint sh "$IMAGE" -c '
  cat > plus_comm.v &&
  coqc plus_comm.v &&
  test -s plus_comm.vo &&
  printf "Require Import plus_comm.\nPrint Assumptions plus_comm.\n" | coqtop -quiet
' < plus_comm.v
```

实测最后一行是 `Closed under the global context`。现在把参考文件合上，试着对另一个参数作归纳。先写下两次 `simpl.` 后的目标，再决定该在等号哪一侧重写。

如已按照[作业 5 教程](../README.md)准备好 Terminal-Bench 题库，可以在本目录调用课程的宿主评分入口。输出目录需使用新路径。

```bash
python3 ../grade_reference.py prove-plus-comm /path/to/tb-math-data coq-grade
```

这次课堂参考证明在原始宿主评分中得到奖励 1，四项检查全部通过，覆盖源码、编译产物及其内容。[评分摘要与参考文件校验值](../results/proof-reference.json)

## 通用智能体能靠编译错误完成这题吗

让通用智能体从原始的两个 `admit` 开始。它只能看题面、自己的工作区和本地 Coq 提供的信息。每次都使用全新的任务容器、相同的 3090 模型、32 次模型请求。课堂参考证明留在容器外。四次第一次替换的路径、旧文本、新文本完全相同，随后才开始出现差别。

| 提交前的工具策略 | 编译次数 | 库查询次数 | 编辑替换次数 | 原版测试 |
| --- | ---: | ---: | ---: | ---: |
| 只让模型调用编译器 | 5 | 0 | 13 | 2/4 |
| 增加可自行选择的库查询 | 5 | 1 | 13 | 2/4 |
| 编译失败后要求先查库 | 3 | 24 | 3 | 2/4 |
| 同上，每五次只读操作安排一次编辑 | 4 | 19 | 7 | 2/4 |

四次整题奖励都是 0。评分器接受了源文件及其内容，但缺少可加载的编译产物。第二次实验的第 15 轮已经从标准库查到了 `Nat.add_0_r`，后续编译却仍停在零分支。第三次实验更早开始查库，第 4 轮拿到了等式方向相反的 `plus_n_O`。第四次把查库也计入只读轮次，模型增加了编辑次数，依旧没有完成证明。[四批原始评分、调用次数和第一次查询结果](../results/proof-agent-runs.json)

想亲手定位错误，可以在 `coqtop` 中键入下面两句，再回到目标 `m = m + 0`。先预测每条引理应该从左往右还是从右往左重写，再用 `Show.` 查看改写后的目标。最后从本节开头的完整证明编译一次，检查 `.vo` 是否存在。

```coq
Require Import Arith.
Check Nat.add_0_r.
Check plus_n_O.
```

要复现实验，按[作业 5 准备步骤](../README.md)只选择 `prove-plus-comm`，每次使用新目录。在运行原版调度器之前设置 `CS2680_COQ_LOOKUP_MODE`。取值 `off` 只编译，`manual` 让模型自行查库，`after-error` 在 Coq 编译失败后安排一次查询。当前实现会把查库计入只读轮次。第三组使用的旧策略见本地 Git 提交 `51e29b0`。各组原始运行共享推理服务，比较时请分别记录测试结果和耗时。
