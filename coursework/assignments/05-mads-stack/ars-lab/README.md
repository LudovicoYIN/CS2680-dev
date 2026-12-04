# 只知道密度，怎样抽出形状正确的随机数？

给你一条钟形曲线，纵轴整体乘上 100 倍，随机数的分布应该改变吗？作业 5 的 `adaptive-rejection-sampler` 要求用 R 编写采样器，接受调用方提供的一维密度，检测不合法的输入，并用已知分布检验输出。十二题批次中，原智能体在本题用了 32 次模型请求，多次探查或尝试安装 R，直到轮数耗尽。写文件的工具调用中没有一次指向 `ars.R`。随后评分端下载 Python 时连接中断。本实验在相同任务镜像内装好 R，用独立编写的课堂版本跑通原版评分，**9/9 通过，奖励 1**。[原题](https://github.com/laude-institute/terminal-bench-2/blob/69671fbaac6d67a7ef0dfec016cc38a64ef7a77c/tasks/adaptive-rejection-sampler/instruction.md) · [实测记录](results.json)

## 从三个黑点读懂一次提议

标准正态的对数密度是向下弯的抛物线。选三个支撑点，各画一条切线。取这三条切线中最低的一条，得到图中棕色的上界。连接相邻黑点，得到青色虚线下界。两端没有弦，下界取负无穷。右图用本次程序实际输出的五千个样本绘制。[Gilks 与 Wild 的原论文](https://academic.oup.com/jrsssc/article/41/2/337/6990256)

![左侧是标准正态的对数密度、三点切线上界和弦下界，右侧是实跑样本直方图与理论密度](normal-hull.png)

1. 在每段上界下方取指数并积分。按各段的积分占比挑一段，再用截断指数分布的反函数在这一段抽出位置 `x`。水平段内均匀抽样。
2. 另抽一个均匀数 `u`，把 `上界(x) + log(u)` 作为门槛。门槛低于弦就可以直接接受。门槛落在弦上方时才求真实对数密度，真实高度达到门槛就接受。
3. 若提议被拒且密度为正，将这个位置加入支撑点，重新计算包络。后续提议用到刚得到的信息。目标密度乘上常数时，每段对数面积同时加上相同常数，各段相对权重和接受判断都保持一致。

打开 `build_hull()` 可以看到两种构造。传入对数密度的导数 `dlog` 时，程序求相邻切线交点。直接传入 `dnorm` 等普通密度函数时，程序将相邻区间的割线向当前区间外推来构造上界。凹函数在两个端点之间高于弦，越过端点后低于这条直线的延长线。默认路径用这个性质省去了数值求导。这个实现适用于一维对数凹密度；有限次检查只能发现已经观测到的违反条件之处。[R 实现](ars.R)

## 运行一次，再换两个输入

在本目录运行，需要 R。中文绘图使用 Noto Sans CJK SC 字体，Ubuntu 上可通过软件包 `fonts-noto-cjk` 安装。直接运行第一条命令会将样本保存至当前目录的 `normal_samples.txt`。

```bash
Rscript ars.R
Rscript check_edges.R
Rscript plot.R
```

实跑的 R 版本为 4.3.3。固定种子后，标准正态样本的均值为 0.00174，标准差为 1.00132；单位指数分布的均值为 0.98222，标准差为 1.00129。自检同时比较 10%、50%、90% 理论分位点两侧的样本比例。一组只碰巧有正确均值的样本，也要接受这些形状检查。[绘图代码](plot.R)

在 R 中试试下面两次调用。第一个传入未归一化密度和导数；第二个把峰值移到 20，并用对数刻度传入极小的密度。无穷区间的初始支撑点必须让两端包络均可积，峰值明显偏离原点时可以显式传入 `initial`。

```r
source("ars.R")
set.seed(2680)
x <- ars(function(x) exp(-x*x/2), c(-Inf, Inf), n=3000, dlog=function(x) -x)
y <- ars(function(x) -1000 - (x-20)^2/2, n=3000,
         initial=c(17, 19, 20, 23), log_density=TRUE)
rbind(c(mean(x), sd(x)), c(mean(y), sd(y)))
```

**检查一个只在运行中暴露的问题。** 在标准正态的对数密度上，把 0.7 到 1.2 之间挖低 8。三个初始点取 −2、0、2，初始化看不到这个凹坑。固定种子的运行随后遇到低于弦的实际密度，在提议点报出 `Log-concavity violated at a proposed point`。[边界实验](check_edges.R) 还验证了两种包络在不等距网格上的方向，并用同一种子分别对加减 1000 的对数密度采样，两组均值都是 20.01722。

## 用课程评分器复验

在 Linux Docker 主机进入本目录，将 `A5_LAB` 设为已准备好的作业 5 目录，其中包含 `tasks/` 和 `starter_code/`。镜像原始状态没有 R，下面的安装仅作用于此次实验容器。首次安装 R 和评分依赖时需要联网。

```bash
export A5_LAB=/path/to/tb-math-data
out=$(mktemp -d)
c=$(docker run -d --cpus 1 --memory 2g -v "$PWD:/lesson:ro" \
  --entrypoint sh alexgshaw/adaptive-rejection-sampler:20251031 -c 'exec sleep infinity')
trap 'docker rm -f "$c" >/dev/null' EXIT
docker exec "$c" sh -ec 'apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends r-base-core curl'
docker exec -w /app "$c" sh -ec 'cp /lesson/ars.R . && Rscript ars.R'
bash "$A5_LAB/starter_code/evaluation_scripts/grade_tb.sh" "$c" \
  "$A5_LAB/tasks/adaptive-rejection-sampler/tests" /app 900 "$out/grading"
cat "$out/grading/reward.txt"
tail -n 2 "$out/grading/verifier/test-stdout.txt"
```
