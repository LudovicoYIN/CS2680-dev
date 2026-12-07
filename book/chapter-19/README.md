# 第 19 章　推测解码：猜对多少，才值得多跑一个模型？

原课 11 月 11 日 · [本讲课件与阅读](../../coursework/lectures/19-speculative-decoding/README.md)

普通自回归生成的下一步必须等待上一步。推测解码先用便宜的办法猜出一小段，再请目标模型一次验证多个位置。这里的关键是“有条件地接受”，猜一长串并不意味着那一串都能交给用户。

草稿已经抢先给出四个词元。你要替目标模型决定这一轮究竟能提交多少，并用第一次分歧说明后面的草稿为什么需要重新验证。

**动笔前**　在仓库根目录运行 `python3 book/practice/run.py start 19`，可以取到本章的第一份输入。

## 19.1 跟一串候选走到第一次分歧

用确定性的贪心版本入门。设草稿给出 A、B、C，目标模型在相同前缀上依次同意 A 和 B，但第三个位置选 D。这一步可以交付 A、B、D。草稿中依赖 C 的后续位置全部失去依据，随后从包含 D 的新前缀继续。若三个位置都对，还可用目标模型此次计算的最后一个位置继续生成一个词元。

拿四张纸表示各个位置，将接受前缀涂绿，在第一次分歧处停止。假如只逐位置比较“猜对了几个”，把错误之后恰好相同的字也算进去，就会高估一次验证能前进多远。服务需要记的是每轮实际提交了几个词元。

把草稿加长到 A、B、C、E，目标在第三步选 D，即便写在纸上的下一个字恰好也是 E，也要在新前缀 A、B、D 上验证。未经这次验证就把 E 交给用户，相当于用了另一个上下文的答案。

**卡住时**　把 A B C E 与 A B D 上下对齐。到第三列时，先写此次可提交的目标词，再遮住右侧所有草稿。另试一组完全匹配的输入，检查目标多给的那个词是否丢失。

> 课程出处　[中文课件 · 第 5 页](../../doc/zh-doc/slides/12_llm_serving_spec_decoding.html#page=5) · [原课 PDF 第 5–10 页](https://cs2680.seas.harvard.edu/slides/12_llm_serving_spec_decoding.pdf#page=5)

## 19.2 从“猜中”走到保持采样分布

采样场景中，草稿分布 q 与目标分布 p 可能各自偏向不同的词元。经典接受规则对草稿抽到的 x 以 min(1, p(x)/q(x)) 接受，拒绝时从目标相对草稿欠采样的部分重新抽。这样做是为了让最终输出遵循目标分布。简单地保留所有看起来合理的猜测，会悄悄改变结果。

手算一个两词元例子。草稿对 A、B 的概率为 0.8、0.2，目标为 0.5、0.5。抽到 A 的接受率为 0.625，所以总概率中有 0.5 留给 A；抽到 B 全部接受，先留 0.2。剩下被拒的 0.3 用正残差补给 B。最终刚好各 0.5。这里说明的是算法性质，特定引擎的精度、采样设置和任务轨迹还要实验验证。

![草稿给 A 的 0.8 中保留 0.5，拒绝的 0.3 补给 B，最终 A 和 B 各占一半。](assets/acceptance.png)

沿图中橙色的 0.30 往下看，这部分概率流到了 B。遮住下排自己填一遍，左右两种最终结果的概率应加起来等于 1。

**动手**　换成全部匹配和首词就分歧两种输入。在笔记上另标“贪心”；回到本节的概率例子说明要保持采样分布还需知道哪些概率。

**延伸阅读**　[Datawhale《Zero-to-SGLang》〈投机解码〉第 3.4 节](https://github.com/datawhalechina/zero-to-sglang/blob/deaa48bc6d8b3efe31e6038d1e313ee4b8f7ba45/course-material/ch/part2/第10章_投机解码.md#34-验证方法2随机采样验证保持目标分布)推导随机采样时的接受和修正规则。用本节的小概率表核对一次：草稿被拒以后，剩余概率应当分给哪个词元？

> 课程出处　[中文课件 · 第 8 页](../../doc/zh-doc/slides/12_llm_serving_spec_decoding.html#page=8) · [原课 PDF 第 8–20 页](https://cs2680.seas.harvard.edu/slides/12_llm_serving_spec_decoding.pdf#page=8)

## 19.3 速度收益的账怎么算？

作一个理想化估算：普通解码每个词元 10 毫秒，一轮草稿加验证需 16 毫秒。平均每轮交付 2.4 个词元时，平均代价约 6.67 毫秒/词元；若只能交付 1.2 个，则涨到约 13.33 毫秒。盈亏点在每轮交付 1.6 个。改变并发、草稿长度或输入类型都会改变这些量。

打开[同批二十题实测](../../coursework/assignments/04-mads-serve/results/public-20-draft-comparison.json)。整批墙钟加速约 1.45 倍，但成功数从 7 变为 5。用 gained 和 lost 看是同一道题变快还是解题集合变了。这个是 DFlash2 课堂扩展的观察，无法仅凭总分推断接受算法有误，也不能据一次批次推断所有负载都能加速。

用真实统计区分“草稿接受率”和“整题通过率”。从仓库根目录运行：

```python
import json
from pathlib import Path

p = Path("coursework/assignments/04-mads-serve/results/public-20-draft-comparison.json")
r = json.loads(p.read_text())
draft = r["draft"]
print(round(draft["accepted"] / draft["generated"], 4))
print(r["candidate"]["solved"], "/", r["total"])
```

第一行约 0.8952，第二行是 5 / 20。二者都来自同一份记录，却服务于不同问题。接受率的分母是草稿词元；任务分母是仓库题。还要知道每轮提议长度、验证耗时和负载，才能把接受率转成速度预测。

**动手**　数一下每种输入实际提交了多少词，再写出还缺的草稿与验证耗时。仅有正确词元列表时，能核对输出，尚不能报告加速比。在根目录运行 `python3 book/practice/run.py check 19` 核对本章样本。

**延伸阅读**　[Datawhale《Zero-to-SGLang》〈投机解码〉第 4.1 节](https://github.com/datawhalechina/zero-to-sglang/blob/deaa48bc6d8b3efe31e6038d1e313ee4b8f7ba45/course-material/ch/part2/第10章_投机解码.md#41-比较每个有效输出-token-的成本)把验证开销摊到每个有效输出词元。用这个分母解释草稿何时能省时，再用本章的二十题实测单独核对解题成功数。

> 课程出处　[中文课件 · 第 62 页](../../doc/zh-doc/slides/12_llm_serving_spec_decoding.html#page=62) · [原课 PDF 第 62–75 页](https://cs2680.seas.harvard.edu/slides/12_llm_serving_spec_decoding.pdf#page=62)

### 章末练习　草稿接受率多高才划算？

普通解码每词元 10 毫秒，推测解码每轮 24 毫秒。只知道一轮最多交付 4 个词元。写出持平所需的平均交付数，再分别算平均 2 个、3 个时的代价。

**参考解答**　持平需每轮平均交付 2.4 个词元。平均 2 个时每词元 12 毫秒，平均 3 个时为 8 毫秒。上限 4 不能替代实际平均值。
