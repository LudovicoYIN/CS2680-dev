# 三份用户表里的「不同」，什么时候才算冲突？

同一位读者在主系统登记为「小林」，旧表写成「林老师」。两边的日期也长得不同，一边只写日期，另一边带上了时间。姓名应记成一项冲突，日期按本题要求统一成日以后可以一致。作业 5 的 `multi-source-data-merger` 提供 JSON、CSV 和 Parquet 三份输入，要求交付一份合并后的 Parquet 表和一份 JSON 冲突报告。

## 先用一条记录手算

打开[独立练习](check_priority.py)。三份记录都有编号 18，只有第二、三份提供邮箱。先写下你认为应保留的姓名、邮箱、日期和状态，再查看断言。

- 先统一字段名和类型。字符串 `"18"` 与整数 `18` 是同一编号，`False`、`"false"` 和 `"inactive"` 在本例都表示未启用。
- 每个字段分别按 A、B、C 的顺序取首个非空值。A 缺邮箱时，取 B 的邮箱；最终姓名依然取 A。
- 对规范化后的非空值去重。姓名和邮箱各有两种值，因此产生两条冲突记录；日期和状态没有冲突。报告记录每个来源实际提供的值及最终选值。

## 在原版任务镜像里运行

在本目录执行。将 `TASK_DIR` 设为课程的 `multi-source-data-merger` 任务目录。首次运行前，工作机应有 Docker、Python 和已下载的任务镜像。先准备 pytest 及其依赖，随后在断网容器里使用它们。

```bash
export TASK_DIR=/path/to/tasks/multi-source-data-merger
export IMAGE=alexgshaw/multi-source-data-merger:20251031
mkdir -p wheels
docker run --rm -v "$PWD/wheels:/wheels" --entrypoint python "$IMAGE" \
  -m pip download --dest /wheels 'pytest==8.4.1'
docker run --rm --network none \
  -v "$PWD:/lesson:ro" -v "$TASK_DIR/tests:/tests:ro" \
  --entrypoint sh "$IMAGE" -ec '
    cd /app
    sha256sum /data/*/users.* > /tmp/original-inputs
    python /lesson/check_priority.py
    python /lesson/merge_users.py
    sha256sum -c /tmp/original-inputs
    python -m pip install --no-index --find-links=/lesson/wheels pytest==8.4.1
    python -m pytest -q -p no:cacheprovider /tests/test_outputs.py
  '
```

这次 3090 主机上的输入每份各有 2 行，合并得到 **4 位不同用户、3 个冲突字段**。三个输入文件处理前后的 SHA-256 全部相同。课堂手算用例通过 1/1，原版测试文件在任务镜像中通过 3/3。这里运行的是教程编写的参考程序；通用智能体在另一份干净工作区单独作答。[参考实现](merge_users.py) · [实测记录](results.json)

想保留输出时，在启动容器前创建主机目录，并加入 `-v "$PWD/output:/result"`，然后用 `python /lesson/merge_users.py --output /result` 运行。原版测试按题目约定读取 `/app`，运行上面的测试时保持默认输出位置。
