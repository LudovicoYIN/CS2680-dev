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

## 同一个题面交给模型，五项绿灯能说明什么？

机器上已有 R 后，把原题和函数签名交给本地 Qwen3.6-35B-A3B，让它直接生成 `ars.R`。模型没有看到前面的课堂实现。首个响应写满 4,800 个词元，在测试函数的 `domain = c` 处截断。模型续写了 280 个词元，以 `-10, 10)` 开头。两段拼接后少了左括号。R 解释器在这一行就报告语法错误。把这份原样拼接的候选交给原版宿主仍有 **5/9** 项通过，整题奖励为 0。可以直接运行下面的命令，看哪一层最先发现问题。[模型候选文本](model-candidate.R.txt) · [两次生成用量、R 诊断与原版判分](model-results.json)

```bash
Rscript -e 'invisible(parse(file="model-candidate.R.txt"))'
```

再问一个不同的问题：把出错的测试函数去掉，已经生成完整的采样器本身是否正确？从这份文本中单独取出主函数和辅助函数，对两套实现使用同一份黑盒检查。每个分布抽 2,000 个样本，将观测值代入给定区间内归一化的理论累积分布函数。若样本来自目标分布，转换结果应该近似均匀。程序计算经验分布与理论分布的最大差值 D。四项同时检验时，用 DKW 界将总误报概率控制在 1% 以内，本例阈值是 0.04088。[黑盒检查](check_distribution.R) · [Massart 关于 DKW 界的论文](https://doi.org/10.1214/aop/1176990746)

| 目标分布 | 课堂实现的 D | 模型主函数 |
| --- | ---: | --- |
| 均值 2、标准差 0.7 的截断正态 | 0.01565 | 在 45 秒内未返回 |
| Beta(2,5) | 0.02340 | 初始支撑点落在零密度端点，报错 |
| 速率 1.7 的截断指数 | 0.01458 | 在 45 秒内未返回 |
| 区间 [2,3] 上的均匀分布 | 0.01996 | 通过，D 为 0.01313 |

在 Linux 工作机运行。每一项单独启动 R，超时会返回状态码 124。提取步骤保留了模型采样算法的原文。

```bash
sed '/^test <- function()/,$d' model-candidate.R.txt > candidate-functions.R
for impl in ars.R candidate-functions.R; do
  for family in normal beta exponential uniform; do
    timeout 45 Rscript check_distribution.R "$impl" "$family"
  done
done
```

甚至无需等它抽满 2,000 个样本。给模型的包络函数三个节点 −1、0、1，将标准正态的对数密度代入。取 x = −0.5，它返回的「上界」为 −1.41894，实际高度为 −1.04394，**上界低了 0.375**。均匀分布在区间内恰好是水平直线，单靠那个通过的用例就会漏掉这个错误。用同一组点画出上界和真实曲线，比继续增加随机样本更容易定位原因。
