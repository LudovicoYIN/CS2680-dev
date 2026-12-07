"""练习输入。其中的实跑样本在运行时从随书原始记录读取。"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "coursework/assignments"
LENS = "01-mads-lens/results/"
OPT = "03-mads-opt/results/"
SERVE = "04-mads-serve/results/"


def load(path):
    return json.loads((LAB / path).read_text(encoding="utf-8"))


def trace(name):
    return [
        json.loads(line) for line in (LAB / LENS / name).read_text(encoding="utf-8").splitlines()
    ]


def blocks(events):
    for event in events:
        message = event.get("message")
        if isinstance(message, dict):
            for block in message.get("content", []):
                yield event, block


def call_rows(events):
    """将外层委派标识与内层工具请求配成第 3 章的输入。"""
    return [
        {"parent": event.get("parent_tool_use_id"), "id": block["id"], "tool": block["name"]}
        for event, block in blocks(events)
        if isinstance(block, dict) and block.get("type") == "tool_use"
    ]


def samples(n):
    """每项为来源说明、输入、独立预期输出。支持逐章运行。"""
    if n in (1, 2, 3, 5):
        first = trace("nested-live-turn1.jsonl")
        second = trace("nested-live-turn2.jsonl")
        source = LENS + "nested-live-turn1.jsonl"
    if n == 1:

        def types(events):
            return [{"type": b["type"]} for _, b in blocks(events)] + [
                {"type": e["type"], "is_error": e["is_error"]}
                for e in events
                if e["type"] == "result"
            ]

        return [
            (source, types(first), [2, "完成"]),
            (LENS + "cli-failure.jsonl", types(trace("cli-failure.jsonl")), [0, "失败"]),
            ("教学变式：截断于工具请求", [{"type": "tool_use"}], [1, "未知"]),
        ]
    if n == 2:
        turns = [
            {
                "session": es[-1]["session_id"],
                "tools": sum(b["type"] == "tool_use" for _, b in blocks(es)),
            }
            for es in [first, second]
        ]
        return [
            (source + " 与 nested-live-turn2.jsonl", turns, {"session-a3738340b9c8": [2, 0]}),
            (
                "教学变式：交错到达",
                [{"session": s, "tools": t} for s, t in [("A", 1), ("B", 0), ("A", 2)]],
                {"A": [1, 2], "B": [0]},
            ),
        ]
    if n == 3:
        return [
            (
                source,
                call_rows(first),
                [["主会话", "call-reader", "Agent"], ["call-reader", "call-read", "Read"]],
            ),
            (
                "教学变式：两个平级子任务",
                [
                    {"parent": "P", "id": "x", "tool": "Read"},
                    {"parent": "P", "id": "y", "tool": "Read"},
                ],
                [["P", "x", "Read"], ["P", "y", "Read"]],
            ),
        ]
    if n == 4:
        return [
            ("教学样本：偶数个观测", [2, 4, 16, 8], 6),
            ("中间两数相同", [9, 1, 3, 3], 3),
            ("奇数个观测", [5, 1, 3], 3),
            ("无观测", [], None),
        ]
    if n == 5:

        def cues(receipts, read, agent):
            return {"read_id": read, "agent_id": agent, "result_for": receipts}

        receipts = [
            next((b["tool_use_id"] for _, b in blocks([event]) if b["type"] == "tool_result"), None)
            for event in first
        ]
        return [
            (source, cues(receipts, "call-read", "call-reader"), {"文件回执": 4, "委派回执": 6}),
            (
                "教学变式：录像在子任务结束前截断",
                cues([None, "other", "new-read"], "new-read", "new-agent"),
                {"文件回执": 3},
            ),
        ]
    if n == 6:
        return [
            ("教学提交单", [["T", "A"], ["T", "A"], ["T", "B"]], [1, 1, 2]),
            ("同一指纹属于不同任务", [["T", "A"], ["U", "A"], ["T", "A"]], [1, 2, 1]),
        ]
    if n == 7:
        return [
            (
                "教学项目记忆",
                [
                    ["甲", "写入", "A"],
                    ["乙", "写入", "B"],
                    ["甲", "读取", None],
                    ["甲", "写入", "C"],
                    ["甲", "读取", None],
                    ["乙", "读取", None],
                ],
                ["A", "C", "B"],
            ),
            (
                "单个项目失效",
                [["甲", "写入", "A"], ["甲", "失效", None], ["甲", "读取", None]],
                [None],
            ),
        ]
    if n == 8:
        source = "02-mads-loop/results/ansible-tests.json"
        groups = load(source)["conditions"]
        return [
            (source + " · baseline", groups["baseline"], False),
            (source + " · agent", groups["agent"], True),
            (
                "教学变式：保留检查退步",
                {
                    "fail_to_pass": {"passed": 4, "total": 4},
                    "pass_to_pass": {"passed": 170, "total": 171},
                },
                False,
            ),
            (
                "教学变式：目标检查未运行",
                {
                    "fail_to_pass": {"passed": 0, "total": 0},
                    "pass_to_pass": {"passed": 1, "total": 1},
                },
                False,
            ),
        ]
    if n == 9:
        return [
            (
                "教学工单：唯一匹配",
                {"can_write": True, "matched_ids": ["C17"], "slot": "下午"},
                ["写入", [["C17", "联系时段", "下午"]]],
            ),
            (
                "同名客户",
                {"can_write": True, "matched_ids": ["C17", "C28"], "slot": "上午"},
                ["澄清", []],
            ),
            ("没有匹配客户", {"can_write": True, "matched_ids": [], "slot": "上午"}, ["澄清", []]),
            (
                "只读身份",
                {"can_write": False, "matched_ids": ["C17"], "slot": "下午"},
                ["只读", []],
            ),
        ]
    if n == 10:
        source = SERVE + "public-20-draft-comparison.json"
        d = load(source)
        return [
            (source + " · baseline", d["baseline"], [6482, 961.7]),
            (source + " · candidate", d["candidate"], [6432, 930.1]),
            (
                "教学变式：没有成功案例",
                {"requests": 3, "input_tokens": 12, "solved": 0, "wall_seconds": 6},
                [4, None],
            ),
        ]
    if n == 11:

        def actions(pairs):
            return [{"authorized": allowed, "receipt": receipt} for allowed, receipt in pairs]

        return [
            (
                "教学权限轨迹",
                actions([(True, True), (False, None), (True, None)]),
                ["已执行", "等待授权", "待回执"],
            ),
            (
                "授权和结果是两个条件",
                actions([(True, False), (False, True)]),
                ["执行失败", "等待授权"],
            ),
        ]
    if n == 12:
        source = SERVE + "sglang-native-3090.json"
        r = load(source)["requests"][0]
        return [
            (
                source + " · 首条算术请求（秒）",
                [0, r["first_visible_seconds"], r["elapsed_seconds"]],
                [0.304, 0.037, 0.341],
            ),
            ("教学变式：不同起始时刻（秒）", [10, 10.4, 10.7], [0.4, 0.3, 0.7]),
        ]
    if n == 13:

        def machine(peak, bw, intensity):
            return {"tflop_s": peak, "tb_s": bw, "flop_per_byte": intensity}

        return [
            ("教学设备 A", machine(100, 1, 10), [10, "带宽"]),
            ("提高强度", machine(100, 1, 200), [100, "算力"]),
            ("移动交点", machine(100, 2, 50), [100, "交点"]),
        ]
    if n == 14:
        source = OPT + "openlibrary-trace-costs.json"
        runs = {
            name: {
                "turn": r["first_successful_edit_turn"],
                "tokens": r["input_tokens_through_first_edit"],
            }
            for name, r in load(source).items()
        }
        return [
            (source, runs, ["structured_edit", 4, 8492]),
            ("教学变式：均未完成编辑", {"A": {"turn": None, "tokens": None}}, None),
            (
                "教学变式：同轮按名字排序",
                {"Z": {"turn": 2, "tokens": 20}, "A": {"turn": 2, "tokens": 32}},
                ["A", 2, 32],
            ),
        ]
    if n == 15:
        source = OPT + "openlibrary-rollback-replay.json"
        rows = load(source)["evaluations"]
        return [
            (source, rows, [0, 4, True]),
            ("同一档案截到退步时", rows[:2], [0, 4, False]),
            (
                "教学变式：得分回升但指纹不同",
                [dict(rows[0]), dict(rows[0], sha256="new", attempt=1)],
                [0, 4, False],
            ),
        ]
    if n == 16:

        def clocks(start, submit, returned, gpu_start, gpu_end, reply):
            return {
                "send": start,
                "host_submit": submit,
                "host_return": returned,
                "gpu_start": gpu_start,
                "gpu_end": gpu_end,
                "reply": reply,
            }

        return [
            ("教学时间线（毫秒）", clocks(0, 1, 1.1, 5, 8, 9), [0.1, 3, 9]),
            ("结束后还有传输", clocks(2, 3, 3.2, 3.5, 4.5, 7), [0.2, 1, 5]),
        ]
    if n == 17:
        return [
            (
                "教学排班：全部同时到达",
                {"slots": 2, "jobs": [["A", 1, 1], ["B", 1, 4], ["C", 1, 2]]},
                [["A", "B"], ["B", "C"], ["B", "C"], ["B"]],
            ),
            (
                "C 在第 3 步到达",
                {"slots": 2, "jobs": [["A", 1, 1], ["B", 1, 4], ["C", 3, 2]]},
                [["A", "B"], ["B"], ["B", "C"], ["B", "C"]],
            ),
            ("开头没有任务", {"slots": 1, "jobs": [["A", 2, 1]]}, [[], ["A"]]),
        ]
    if n == 18:
        source = "05-mads-stack/results/paired-rounds-3090.json"
        rows = [
            {"solved": r["solved"], "pytest_counts": r["grading"]["pytest_counts"]}
            for r in load(source)["systems"]["cases"]
        ]
        return [
            (source + " · 系统题", rows, {"总题数": 4, "有断言记录": 1, "宿主通过": 1}),
            (
                "有失败断言和没有断言记录",
                [
                    {"solved": False, "pytest_counts": {"failed": 2}},
                    {"solved": False, "pytest_counts": None},
                ],
                {"总题数": 2, "有断言记录": 1, "宿主通过": 0},
            ),
        ]
    if n == 19:
        return [
            (
                "教学贪心验证",
                {"draft": ["A", "B", "C", "E"], "target": ["A", "B", "D"]},
                ["A", "B", "D"],
            ),
            (
                "全部接受且目标给出额外词元",
                {"draft": ["A", "B"], "target": ["A", "B", "C"]},
                ["A", "B", "C"],
            ),
            ("首个位置分歧", {"draft": ["A", "B"], "target": ["X", "B"]}, ["X"]),
        ]
    if n == 20:

        def kv(heads, lengths):
            return {"layers": 32, "kv_heads": heads, "dim": 128, "bytes": 2, "lengths": lengths}

        return [
            ("教学配置：单序列", kv(8, [4096]), 512),
            ("两条无共享序列", kv(8, [4096, 8192]), 1536),
            ("单个 KV 头", kv(1, [4096]), 64),
        ]
    if n == 21:
        source = SERVE + "engine-profiles-3090.json"

        def conditions(workers):
            rows = []
            for c in load(source)["study"]["conditions"][:2]:
                r = next(r for r in c["measurements"] if r["workers"] == workers)
                rows.append(
                    {
                        "profile": c["profile"],
                        "tokens": r["completion_tokens"],
                        "seconds": r["wall_s"],
                        "correct": r["correct"],
                        "n": r["n"],
                    }
                )
            return rows

        return [
            (
                source + " · 两个客户端",
                conditions(2),
                [["baseline", 4, 4, 41.46], ["parallel2", 4, 4, 68.16]],
            ),
            (
                source + " · 一个客户端",
                conditions(1),
                [["baseline", 4, 4, 41.8], ["parallel2", 4, 4, 41.62]],
            ),
        ]
    if n == 22:
        return [
            ("教学权重：共用尺度", [[-1, 0, 1, 9]], [0, 0, 0, 9]),
            ("离群值单独成组", [[-1, 0, 1], [9]], [-1, 0, 1, 9]),
            ("全零组和小权重", [[0, 0], [-1, -0.2, 0.3, 1]], [0, 0, -1, -0.333, 0.333, 1]),
        ]
    if n == 23:
        return [
            ("教学路由：有缓存的实例在排队", [["甲", 2, 0.5], ["乙", 0, 2]], ["乙", 2]),
            ("排队缩短", [["甲", 0.5, 0.5], ["乙", 0, 2]], ["甲", 1]),
            ("持平时保留输入顺序", [["乙", 0, 2], ["甲", 1.5, 0.5]], ["乙", 2]),
        ]
    source = "05-mads-stack/results/paired-rounds-3090.json"
    record = load(source)
    rounds = {
        g: {k: record[g][k] for k in ("solved", "total", "wall_seconds")}
        for g in ("systems", "repositories")
    }
    return [
        (source, rounds, [["systems", 1, 4, 638], ["repositories", 4, 5, 693]]),
        (
            "教学变式：只有一轮",
            {"试跑": {"solved": 0, "total": 3, "wall_seconds": 61}},
            [["试跑", 0, 3, 61]],
        ),
    ]
