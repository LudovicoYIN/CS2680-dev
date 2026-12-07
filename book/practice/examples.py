"""逐章参考解法。由 run.py 的 example 命令按需展示。"""


def chapter_01(events):
    tools = 0
    result = None
    for event in events:
        if event["type"] == "tool_use":
            tools += 1
        elif event["type"] == "result":
            result = event["is_error"]
    state = "未知" if result is None else ("失败" if result else "完成")
    return [tools, state]


def chapter_02(turns):
    sessions = {}
    for turn in turns:
        sessions.setdefault(turn["session"], []).append(turn["tools"])
    return sessions


def chapter_03(calls):
    edges = []
    for call in calls:
        edges.append([call["parent"] or "主会话", call["id"], call["tool"]])
    return edges


def chapter_04(samples):
    if not samples:
        return None
    ordered = sorted(samples)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2


def chapter_05(record):
    pauses = {}
    for line, result_for in enumerate(record["result_for"], start=1):
        if result_for == record["read_id"]:
            pauses.setdefault("文件回执", line)
        if result_for == record["agent_id"]:
            pauses.setdefault("委派回执", line)
    return pauses


def chapter_06(submissions):
    receipts = {}
    result = []
    for task, patch in submissions:
        key = (task, patch)
        if key not in receipts:
            receipts[key] = len(receipts) + 1
        result.append(receipts[key])
    return result


def chapter_07(operations):
    memory = {}
    answers = []
    for project, operation, value in operations:
        if operation == "写入":
            memory[project] = value
        elif operation == "失效":
            memory.pop(project, None)
        else:
            answers.append(memory.get(project))
    return answers


def chapter_08(groups):
    for name in ("fail_to_pass", "pass_to_pass"):
        group = groups[name]
        if group["total"] == 0 or group["passed"] != group["total"]:
            return False
    return True


def chapter_09(ticket):
    if not ticket["can_write"]:
        return ["只读", []]
    matches = ticket["matched_ids"]
    if len(matches) != 1:
        return ["澄清", []]
    return ["写入", [[matches[0], "联系时段", ticket["slot"]]]]


def chapter_10(run):
    seconds = run["wall_seconds"]
    per_success = round(seconds / run["solved"], 1) if run["solved"] else None
    return [round(run["input_tokens"] / run["requests"]), per_success]


def chapter_11(actions):
    results = []
    for item in actions:
        if not item["authorized"]:
            results.append("等待授权")
        elif item["receipt"] is None:
            results.append("待回执")
        elif item["receipt"]:
            results.append("已执行")
        else:
            results.append("执行失败")
    return results


def chapter_12(times):
    start, first, end = times
    return [round(first - start, 3), round(end - first, 3), round(end - start, 3)]


def chapter_13(device):
    bandwidth_limit = device["tb_s"] * device["flop_per_byte"]
    peak = device["tflop_s"]
    if bandwidth_limit == peak:
        label = "交点"
    elif bandwidth_limit < peak:
        label = "带宽"
    else:
        label = "算力"
    return [min(bandwidth_limit, peak), label]


def chapter_14(runs):
    edited = [(row["turn"], name) for name, row in runs.items() if row["turn"] is not None]
    if not edited:
        return None
    turn, name = min(edited)
    return [name, turn, runs[name]["tokens"]]


def chapter_15(history):
    best = history[0]
    for row in history[1:]:
        if row["failed"] < best["failed"]:
            best = row
    last = history[-1]
    return [best["attempt"], best["total"] - best["failed"], last["sha256"] == best["sha256"]]


def chapter_16(clock):
    return [
        round(clock["host_return"] - clock["host_submit"], 2),
        round(clock["gpu_end"] - clock["gpu_start"], 2),
        round(clock["reply"] - clock["send"], 2),
    ]


def chapter_17(case):
    if case["slots"] < 1:
        raise ValueError("至少需要一个槽位")
    waiting = sorted(case["jobs"], key=lambda job: job[1])
    active = {}
    schedule = []
    tick = 1
    while waiting or active:
        while waiting and waiting[0][1] <= tick and len(active) < case["slots"]:
            name, _arrival, length = waiting.pop(0)
            active[name] = length
        schedule.append(list(active))
        active = {name: left - 1 for name, left in active.items() if left > 1}
        tick += 1
    return schedule


def chapter_18(rows):
    started = sum(row["pytest_counts"] is not None for row in rows)
    solved = sum(row["solved"] for row in rows)
    return {"总题数": len(rows), "有断言记录": started, "宿主通过": solved}


def chapter_19(case):
    accepted = []
    for guess, verified in zip(case["draft"], case["target"]):
        if guess != verified:
            return accepted + [verified]
        accepted.append(guess)
    return accepted + case["target"][len(accepted) : len(accepted) + 1]


def chapter_20(case):
    per_token = 2 * case["layers"] * case["kv_heads"] * case["dim"] * case["bytes"]
    return per_token * sum(case["lengths"]) / (1024**2)


def chapter_21(rows):
    return [
        [r["profile"], r["correct"], r["n"], round(r["tokens"] / r["seconds"], 2)] for r in rows
    ]


def chapter_22(groups):
    restored = []
    for group in groups:
        peak = max(abs(value) for value in group)
        scale = peak / 3 if peak else 1
        restored.extend(round(round(value / scale) * scale, 3) for value in group)
    return restored


def chapter_23(instances):
    name, wait, compute = min(instances, key=lambda row: row[1] + row[2])
    return [name, round(wait + compute, 3)]


def chapter_24(rounds):
    return [
        [name, row["solved"], row["total"], row["wall_seconds"]] for name, row in rounds.items()
    ]
