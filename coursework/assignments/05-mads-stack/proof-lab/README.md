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
