# 从石墨烯原始光谱拟合 G 峰与 2D 峰

题目给出一份名为 `graphene.dat` 的仪器输出，要求为两个峰分别交付中心 `x0`、半高半宽 `gamma`、峰高 `amplitude` 和背景 `offset`。本题实际难点有两个：原文件没有标轴单位，拟合窗口又会影响你得到的背景值。[原版题面](https://github.com/laude-institute/terminal-bench-2/blob/69671fbaac6d67a7ef0dfec016cc38a64ef7a77c/raman-fitting/instruction.md)

## 从第一行判断怎么读

在本教程目录执行下列命令。原始文件共 3,565 行，两列以制表符分隔，逗号是小数点。第一行的两个数是 47183.554644 和 19261.547207。

```bash
LAB=$(mktemp -d)
IMAGE=alexgshaw/raman-fitting:20251031
docker run --rm --network none --entrypoint cat "$IMAGE" /app/graphene.dat > "$LAB/graphene.dat"
head -3 "$LAB/graphene.dat"
```

文献中的石墨烯 G 峰约在 1580 cm⁻¹，2D 峰在 2700 cm⁻¹ 附近。这些位置能用来检查横轴量级。就**这份数据**而言，课程作者将第一列按波长 nm 处理，用 `10⁷ / 第一列` 转成 cm⁻¹。换算后，两个局部强度最大值分别在 1579.94 和 2670.19 cm⁻¹。若换用其他仪器的未标注文件，需核对该仪器导出的横轴定义与激光信息。[Ferrari 等人的实验论文](https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.97.187401) · [题目作者的单位与取窗约定](https://github.com/laude-institute/terminal-bench-2/blob/69671fbaac6d67a7ef0dfec016cc38a64ef7a77c/raman-fitting/solution/solve.sh)

## 先拟合，再看窗口改变了什么

采用带常数背景的洛伦兹峰模型：

$$
I(x)=b+\frac{A}{1+[(x-x_0)/\gamma]^2}.
$$

在峰心，强度是背景加峰高；距峰心一个 `gamma` 时，峰贡献恰好减半。因此全宽是 `2 × gamma`。给定中心与宽度后，峰高和背景可直接用线性最小二乘求解。程序只需在中心和宽度两个方向上搜索，原任务镜像自带的 Python 即可运行。[拟合程序](fit_peaks.py)

```bash
python3 fit_peaks.py "$LAB/graphene.dat" "$LAB/narrow.json" --window narrow
python3 fit_peaks.py "$LAB/graphene.dat" "$LAB/results.json"
cat "$LAB/results.json"
```

第一次用较窄的窗口，G 峰取 1530–1630、2D 峰取 2595–2745 cm⁻¹。第二次沿用作者的窗口，分别取 1500–1700 和 2500–2900 cm⁻¹。两次使用相同数据、模型和优化方法。

| 窗口与峰 | 中心（cm⁻¹） | 半高半宽（cm⁻¹） | 峰高（任意单位） | 背景（任意单位） |
| --- | ---: | ---: | ---: | ---: |
| 窄窗口 · G | 1580.34 | 8.72 | 8351.01 | 5665.95 |
| 课程窗口 · G | 1580.30 | 9.06 | 8382.67 | 5561.03 |
| 窄窗口 · 2D | 2670.11 | 18.98 | 12637.37 | 754.66 |
| 课程窗口 · 2D | 2670.08 | 17.52 | 12314.45 | 1239.10 |

先看右上图，两条曲线的峰心几乎重合。再看右下的有符号残差，扩大窗口把更多峰翼与背景纳入拟合，2D 峰的估计背景相差约 484 个强度单位。在课程窗口两端，残差还有方向性，这也提示了常数背景模型的局限。

![两种窗口对 G 峰和 2D 峰的拟合，下面两幅图显示实测强度减去拟合值](peaks.png)

用 Matplotlib 重画上图，可用 `--font` 指定本机中文字体。[作图程序](plot_peaks.py)

```bash
python3 plot_peaks.py "$LAB/graphene.dat" "$LAB/peaks.png" --font /path/to/chinese-font.ttf
```

## 用原版评分器交卷

通用智能体生成了 `results.json`，但将 G 峰中心报成 18897.33，2D 的四个值均为 `NaN`。原始批次只通过文件存在这项检查，计 1/3。窄窗口的课堂实现通过 2/3，失败项是 2D 峰参数。沿用作者窗口后，原版宿主三项全部通过，奖励 1。输出使用严格 JSON 序列化，遇到非有限数值会报错。[三次实测、逐峰参数与评分](../results/raman-window-replay.json)

```bash
python3 ../grade_reference.py raman-fitting /path/to/tb-math-data raman-host-grade \
  --artifact "$LAB/results.json" /app/results.json
```
