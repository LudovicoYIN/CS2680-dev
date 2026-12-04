# 一位教授的两个系，学生人数能相加吗？

某教授任职的两个系分别有 6 人和 5 人，每个人只选一门课。按原题「至少一个系有超过 10 名在读学生」的要求，这位教授能入选吗？如果另一位教授在西班牙的小系任职，同时在美国一个有 11 名学生的大系任职，结果里又该出现哪些国家？

## 用一张小图验证

下面的脚本只在内存中生成虚构的数据。A 系在西班牙，有 10 名在读学生，其中一人选了两门课。还有一名学生明天入学，一名学生在参考日期当天毕业。B 系在美国，有 11 人。C、D 两系分别有 6 人和 5 人。参考日期是 2025 年 8 月 16 日。[图的生成过程](department_demo.py)

```bash
python3 -m venv .venv
.venv/bin/python -m pip install rdflib==7.1.4 pyparsing==3.2.5
.venv/bin/python department_demo.py agent.sparql
.venv/bin/python department_demo.py department.sparql
```

原始智能体留下的查询会额外选中 Ten 和 Split。Ten 只在 A 系任职，Split 任职的两个系分别是 C 和 D。修改后只有 Joint 入选，结果保留 ES 和 US 两个国家。欧盟任职和大系任职可以由不同的系满足。[模型候选](agent.sparql) · [课堂改写](department.sparql)

## 分三步读查询

1. 内层查询以系为单位分组。先根据入学和毕业日期筛选在读学生，再用 `COUNT(DISTINCT ?student)` 消除一人选多门课造成的重复。`HAVING(… > 10)` 只留下合格的系。
2. 将教授与这些系连接，再用 `FILTER EXISTS` 检查这位教授有没有一处欧盟任职。这个条件只要成立一次。
3. 另走一次任职关系，汇总教授的所有任职国家。如果复用上一步筛出的国家，美国就会从 Joint 的结果里消失。

## 看清评分在哪一步停止

原始 12 题批次在安装 `uv` 时失败。取出当时已经写入的查询，在新容器重走宿主评分入口，仍因缺少 `uvx` 停止。备齐评分器指定的 RDFLib 7.1.4、pytest 8.4.1 和 CTRF 插件后，在同款原版镜像里断网运行同一测试文件，**模型候选通过 2/3，课堂查询通过 3/3**。模型候选能执行，但返回的集合多出一人。这解释了查询本身的问题，也保留了批次当时真实的零分。[用例名、候选与测试文件校验值](../results/sparql-comparison.json)

要在自己的环境走一遍课程宿主评分，从本目录运行以下命令。可将 `department.sparql` 换成 `agent.sparql`，每次使用新的输出目录。

```bash
python3 ../grade_reference.py sparql-university /path/to/tb-math-data rdf-reference-grade \
  --artifact department.sparql /app/solution.sparql
```

### 缓存依赖后重走原版入口

第一次将课堂查询交给普通宿主评分时，容器无法解析依赖下载站点，整题也得了 0。要把评分环境固定下来，可以在有网络的 Linux x86-64 主机备齐依赖，再把原版任务容器设为断网。下面的两次复跑都由课程的 `grade_tb.sh` 调用原有 `tests/test.sh`，测试文件、RDF 数据和判分逻辑均来自原题。模型候选得到 **2/3、奖励 0**，课堂查询得到 **3/3、奖励 1**。[可复现的宿主评分入口](grade_cached.py)

```bash
python3 -m pip download --only-binary=:all: --no-deps -d wheels \
  uv==0.9.5 rdflib==7.1.4 pyparsing==3.2.5 pytest==8.4.1 \
  pytest-json-ctrf==0.3.5 iniconfig==2.3.1 packaging==26.4 pluggy==1.7.0 pygments==2.21.0
UV_PYTHON_INSTALL_DIR="$PWD/interpreters" uv python install 3.13.9
prefix="$PWD/interpreters/cpython-3.13.9-linux-x86_64-gnu"
python3 grade_cached.py /path/to/tb-math-data agent.sparql wheels "$prefix" cached-agent
python3 grade_cached.py /path/to/tb-math-data department.sparql wheels "$prefix" cached-reference
```

依赖准备步骤需要宿主机装有 uv，评分脚本要求宿主 Python 3.11 或更新版本。第一条评分命令应以状态码 1 退出，最后一条应以 0 退出。打开各自的 `grading/verifier/test-stdout.txt`，确认 pytest 已经执行，最后再读奖励。这样就能区分「评分工具没启动」和「查询执行成功但结果多了一人」。
