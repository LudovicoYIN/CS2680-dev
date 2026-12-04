# 把 112 秒的 SQLite 查询改到 0.16 秒

作业 5 的 `query-optimize` 给了一份 49 MiB 的 Open English WordNet 数据库。任务要求返回与原查询完全相同的前 500 个词，每行还要给出这个词最常见的同义词集及其义项数。交付文件是 `/app/sol.sql`，只含一条以分号结尾的 SQLite 查询。[原版题面](https://github.com/laude-institute/terminal-bench-2/blob/69671fbaac6d67a7ef0dfec016cc38a64ef7a77c/query-optimize/instruction.md)

## 先手算两个容易写错的词

`bank` 有四个义项，同义词集 10 和 20 各占两个。次数并列时，题目要求选编号较小的 10。`scale` 有三个义项，其中两个属于 20。另一个词的两个义项虽然分属不同词集，却处于同一语义域，应该在汇总时排除。运行小样本，可以同时检查并列、去重、过滤、八个列名和排序。[手算样本](check_edges.py)

```bash
python3 check_edges.py agent.sql top_words.sql late_join.sql
```

## 看执行计划，找出重复工作

在本目录打开终端。取出镜像内的两份原始输入，再用 Python 3.11 或更新版本逐一计时。数据库以只读方式打开。原查询在本次实验用了将近两分钟。

```bash
LAB=$(mktemp -d)
IMAGE=alexgshaw/query-optimize:20251031
docker run --rm --network none --entrypoint cat "$IMAGE" /app/oewn.sqlite > "$LAB/oewn.sqlite"
docker run --rm --network none --entrypoint cat "$IMAGE" /app/my-sql-query.sql > "$LAB/original.sql"
for query in "$LAB/original.sql" agent.sql top_words.sql late_join.sql; do
  python3 measure_query.py "$LAB/oewn.sqlite" "$query"
done
```

观察原计划中的三处 `CORRELATED SCALAR SUBQUERY`。其中一处为当前词查出现次数最多的同义词集，另一处为取得次数又嵌套执行了相同的分组。原库有 212,508 个义项，相关表没有持久化索引。执行计划中的自动索引和排序用临时 B 树只服务于当次查询。[计时与结果指纹脚本](measure_query.py)

| 查询 | 做了什么 | 原镜像中的实际用时 |
| --- | --- | --- |
| 题目原查询 | 对外层的词反复执行相关子查询 | 112.063 秒 |
| [模型交付](agent.sql) | 将每一对词和词集的出现次数分组，用窗口函数取各词的第一名 | 0.331、0.331 秒 |
| [第一份课堂改写](top_words.sql) | 先保存所有词与词集的计数，给前 500 个词再选第一名 | 0.273、0.272 秒 |
| [最终课堂改写](late_join.sql) | 先按整数词 ID 汇总，再联接拼写，只为最终候选的义项排名 | 0.159、0.158 秒 |

每次都取完 500 行后停止计时。四种查询的**八个列名、行序与所有值**序列化后得到同一 SHA-256。在这份库中，152,332 个词 ID 全部唯一，因此可以先按 ID 分组，随后再取得拼写。全库有 212,461 个不同的「词 ID、词集 ID」组合，最终 500 个词只有 9,074 个。这是最后一步缩小排名范围的依据。复用到其他库时，先核对 ID 唯一性和筛选条件，再移动联接或 LIMIT。[数据库特征、查询计划、结果指纹和逐次计时](../results/wordnet-query.json)

## 为什么模型已经快了几百倍，课程仍判零分

课程用另一份已优化的参考查询作性能基准。原始通用智能体确实交付了 1,089 字节的 SQL，通过六项中的五项。评分器交替运行两份查询五次，模型中位数为 0.686 秒，同一轮参考为 0.512 秒，超过允许的 1.05 倍。第一份课堂改写的独立复验也只过五项。最终改写再走原版宿主，六项全部通过，奖励 1。这一轮候选中位数为 0.309 秒，参考为 0.510 秒。性能比较要配对看同一轮数据。[三份候选的评分细目](../results/wordnet-query.json)

在已用 `prepare_terminal.py` 备好该题的机器上，以下命令会把你的 SQL 送进一个全新的原版容器，再由课程宿主判分。把 `late_join.sql` 换成自己改写的文件就能复验。

```bash
python3 ../grade_reference.py query-optimize /path/to/tb-math-data sql-host-grade \
  --artifact late_join.sql /app/sol.sql
```

### 把执行计划交回模型后发生了什么？

给同一个 27B 模型提供原题、它自己的查询、执行计划，以及全表和候选词对应的词义组合数（212,461 与 9,074）。模型在同一台机器的 CPU 上用四个线程推理。第一次用了 140 秒，只生成一个结束词元。第二次要求用含有 SQL 字段的 JSON 返回，耗时 338 秒，生成 375 个词元。取出查询后逐字节核对，SHA-256 与[模型首稿](agent.sql)完全相同。因此这次反馈没有产生新的候选查询，原始成绩仍为 5/6。可以把模型返回的查询与本课最后一个版本并排读，定位究竟在哪一步缩小了窗口函数处理的集合。
