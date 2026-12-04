# 三个人都能参加的最早一小时

作业 5 的 `constraints-scheduling` 给了三份日历和五个工作日。Alice 最晚 14:00 结束，Bob 最早 10:00 开始，Carol 不能占用 12:00–12:30 的午休。先取共同工作时段，再扣除午休和三人的既有会议。某人周五 11:30 有空，还不足以说明她能参加从那时开始的一小时会议。

## 从边界手算起

假设原会议从 10:00 开到 11:00，下一个会议能否恰在 11:00 开始？可以。用半开区间表示两个会议，只要新会议结束不晚于旧会议开始，或新会议开始不早于旧会议结束，它们就不冲突。试着把候选从 11:00 改成 11:01：那会让一小时会议跨入 Carol 的午休。

每个工作日共有 181 个可供检查的整分钟开始时间，从 10:00 到 13:00，包含两端。原始三份日历分别有 8、6、6 个事件。在这组输入里，周一至周五合格的开始时间个数依次为 **0、0、1、1、0**。最早的是 **1 月 17 日星期三 11:00–12:00 UTC**，星期四也有一个可行时段。同一批数据既避开了周一，也满足 Alice 对上午的偏好。题目把最早时间放在偏好前面，Bob 对下午的偏好不会把会议推迟。

## 跑原题并校验

这里的[参考程序](schedule.py)按分钟枚举，输出标准 ICS 事件，其中有三位出席人、UTC 时间和事件编号。输入限定为本题给出的 UTC 非循环事件。请在本目录运行，把 `TASK_DIR` 指向该题原始目录。镜像自带日历和 Python；测评依赖下载一次后，实验本身可以断网运行。

```bash
export TASK_DIR=/path/to/tasks/constraints-scheduling
export IMAGE=alexgshaw/constraints-scheduling:20251031
mkdir -p wheels
docker run --rm -v "$PWD/wheels:/wheels" --entrypoint python3 "$IMAGE" \
  -m pip download --dest /wheels 'pytest==8.4.1'
docker run --rm --network none \
  -v "$PWD:/lesson:ro" -v "$TASK_DIR/tests:/tests:ro" \
  --entrypoint sh "$IMAGE" -ec '
    cd /app
    sha256sum *_calendar.ics > /tmp/inputs
    python3 /lesson/schedule.py
    cat meeting_scheduled.ics
    sha256sum -c /tmp/inputs
    python3 -m pip install --target /tmp/test-env --no-index --find-links=/lesson/wheels pytest==8.4.1
    PYTHONPATH=/tmp/test-env python3 -m pytest -q -p no:cacheprovider /tests/test_outputs.py
  '
```

3090 实验机上的任务镜像读入了 20 个原始事件，三份输入的校验值前后一致，参考程序生成的会议通过原版测试 **3/3**。核对输出文件时请看 `DTSTART` 和 `DTEND`；`DTSTAMP` 记录此次生成文件的时间。[完整测量摘要](results.json)
