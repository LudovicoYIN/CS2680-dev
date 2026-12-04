# 给同名作者消歧：从 4/8 到 8/8

一本书的作者署名是 Rowan Lane，生卒年为 1911–1999。目录里有两个人：一个人的本名是 Rowan Lane，生卒年为 1900–1918；另一个人的本名是 Elaine Ford，曾用名是 Rowan Lane，生卒年与书上相同。程序应当把新书归到谁名下？这个例子可以帮你定位，错误究竟发生在检索候选人、核对日期，还是选择最终记录。

## 先复现，再追查询

在本目录运行以下命令。需要 Python 3、Docker 和课程作业 3 的原始归档。先按作业说明准备 OpenLibrary 第 0 题的镜像；每个测试套件都会启动一个全新的断网容器。运行器从原始作业清单读取镜像名和 Git 提交号，仓库内的压缩包是默认路径，其他位置可用 `--archive` 指定。

```bash
python3 run_checks.py full-batch.diff --suite existing
python3 run_checks.py full-batch.diff --suite lookup
python3 run_checks.py guided.diff --suite fields
python3 run_checks.py guided.diff --suite trace
python3 run_checks.py reference.diff
```

第一条会显示项目已有的 **20 项测试全部通过**。第二条会显示课堂自建的 4 项检查有 1 项失败。回到项目的导入测试，可以看到部分用例把作者查找函数替换成固定返回空值的函数。因此，导入流程的测试可以通过，同时作者匹配仍然出错。第三条命令让你在加入调用路径提示的模型补丁上检查另外 4 项目录字段行为，其中 2 项失败。

第四条命令会依次打印程序发出的查询、返回的作者编号，以及直接查询曾用名字段得到的编号。沿着上面的例子追一次：第一次按本名取回的记录日期不符，应继续查询目录记录上的 `alternate_names`。即使导入记录没有填写曾用名，书上的署名也可能正好是另一位作者的曾用名。本次追踪中，模型补丁只检索了本名，返回 OL13A；日期检查淘汰它后，整次查询返回空值。参考补丁接着检索曾用名，返回了正确的 OL75A。

## 动手修

1. 打开 [课堂测试](check_catalog_fields.py)，找出哪一项规定只有一个年份时不能靠姓氏认定为同一人。先写下你预期每一步返回的作者编号。
2. 跟踪 `load_book.find_entity` → `find_author` → `site.things`，再读测试环境实际调用的 `MockSite.filter_index`。确认 `name~` 和 `alternate_names~` 能匹配普通字符串与列表。拿含通配符、大写字母和不同编号的输入再试一次。
3. 先检索本名，在这一组候选中核对可用日期。它们都不合适时，再按曾用名、姓氏依次检索。对这些间接匹配要求两个年份都有且一致；多条记录同样符合时比较编号的数值部分。用最后一条命令查看参考实现的完整结果。
4. 用自己的补丁替换上面命令的文件名。先跑两个课堂套件，再按[作业 3 回放步骤](../README.md#用原始评分器检验补丁回退)独立评分。把 `full-batch.diff` 放在 `src/first.diff`，把自己的候选放在 `src/second.diff`；两份补丁都应基于原始提交生成。

| 候选 | 来源 | 课程原版评分（通过项） |
| --- | --- | ---: |
| [full-batch.diff](full-batch.diff) | 五题自主运行保存的原始候选 | 4/8 |
| [guided.diff](guided.diff) | 将实际调用的源码和课堂现象提供给同一模型后生成 | 6/8 |
| [reference.diff](reference.diff) | 教程作者独立编写，供逐行对照 | 8/8 |

最后一条命令在 3090 主机上通过了 20 项项目已有测试和 8 项课堂检查。参考补丁另在课程原版调度器内通过 8/8，单题判为通过。五题自主批次的整题成绩仍为 0/5。[补丁校验值及逐次评分](results.json) · [上游许可证](UPSTREAM-LICENSE)
