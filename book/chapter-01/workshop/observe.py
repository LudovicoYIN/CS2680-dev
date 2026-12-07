"""用 Python 标准库将本地运行记录排成可离线打开的 HTML。"""
import argparse
import json
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSIGNMENTS = HERE.parents[2] / "coursework" / "assignments"
TRACES = ASSIGNMENTS / "01-mads-lens" / "results"
SERVING = ASSIGNMENTS / "04-mads-serve" / "results" / "engine-profiles-3090.json"
SAMPLES = {
    "session": [
        ("请子智能体读 sample.txt，返回批次编号。", "nested-live-turn1.jsonl"),
        ("刚才的编号是什么？", "nested-live-turn2.jsonl"),
    ],
    "failure": [("模型服务鉴权", "cli-failure.jsonl")],
    "repair": [("中位数修复 · 工具事件节选", "latency-excerpt.jsonl")],
}


def text(value):
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, indent=2)
    return escape(value)


def load_events(path):
    events = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except ValueError as error:
            raise ValueError(f"{path.name} 第 {line_no} 行无法读取为 JSON") from error
        if not isinstance(event, dict):
            raise ValueError(f"{path.name} 第 {line_no} 行应为一个事件对象")
        events.append(event)
    if not events:
        raise ValueError(f"{path.name} 没有事件")
    return events


def tool_card(call, result):
    state, content = "尚无回执", "文件中没有匹配的工具结果。"
    if result is not None:
        content = result.get("content", "")
        state = "完成"
        if result.get("is_error"):
            state = "失败"
            if isinstance(content, str) and "require approval" in content.lower():
                state = "需要批准"
    return (f'<details><summary>{text(call["name"])} · {state}　<code>{text(call["id"])}</code></summary>'
            f'<p>请求参数</p><pre>{text(call.get("input", {}))}</pre>'
            f'<p>工具返回</p><pre>{text(content)}</pre></details>')


def turn(part, title, path, index):
    events = load_events(path)
    state, millis = part.outcome(events)
    duration = f" · 整轮 {millis / 1000:.3f} 秒" if millis is not None else ""
    cards = "".join(tool_card(call, result) for call, result in part.tools(events))
    return (f'<section><h2>第 {index} 轮 · {text(title)}</h2><small>{text(path.name)}</small>'
            f'<p class="status">{text(state)}{duration}</p><pre>{text(part.answer(events))}</pre>{cards}</section>')


def test_evidence():
    report = json.loads((TRACES / "latency-tests.json").read_text(encoding="utf-8"))
    return ('<section><h2>独立终端的测试记录</h2><small>latency-tests.json</small>'
            f'<h3>修改前</h3><pre>{text(report["before"])}</pre>'
            f'<h3>修改后</h3><pre>{text(report["after"])}</pre></section>')


def serving_panels(part):
    data = json.loads(SERVING.read_text(encoding="utf-8"))
    panels = []
    for profile in data["request_records"][:2]:
        for run in profile["runs"]:
            summary = run["summary"]
            offsets = "、".join(str(r["offset"]) for r in run["requests"])
            rows = "".join(f"<dt>{text(k)}</dt><dd>{text(v)}</dd>" for k, v in part.metrics(run))
            panels.append(f'<section><h2>{text(profile["profile"])} · {summary["workers"]} 个客户端</h2>'
                          f'<p>输入编号 {offsets} · 正确 {summary["correct"]}/{summary["n"]}</p>'
                          f'<dl>{rows}</dl></section>')
    return "".join(panels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--case", choices=[*SAMPLES, "serving"], default="session")
    group.add_argument("--log", type=Path, nargs="+", help="按顺序载入其他本地 JSONL 文件")
    parser.add_argument("--with-tests", action="store_true", help="附上这份修复节选对应的独立测试")
    parser.add_argument("--reference", action="store_true", help="使用随书参考实现")
    parser.add_argument("--output", type=Path, default=HERE / "report.html")
    args = parser.parse_args()
    if args.with_tests and (args.case != "repair" or args.log):
        parser.error("--with-tests 只与 --case repair 一起使用")
    if args.output.suffix.lower() != ".html":
        parser.error("输出文件应使用 .html 后缀")
    if args.reference:
        import reference as part
    else:
        import work as part

    if args.case == "serving":
        description = "3090 服务实测 · 同一批四个请求 · engine-profiles-3090.json"
        panels = serving_panels(part)
    else:
        samples = ([(p.name, p) for p in args.log] if args.log else
                   [(label, TRACES / name) for label, name in SAMPLES[args.case]])
        description = "会话回放 · 每轮标题为练习说明，回复、调用和耗时取自各自的事件记录。"
        panels = "".join(turn(part, title, path, i) for i, (title, path) in enumerate(samples, 1))
        if args.with_tests:
            panels += test_evidence()
    css = (HERE / "report.css").read_text(encoding="utf-8")
    html = (f'<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>会话观察台</title><style>{css}</style><main>'
            f'<h1>会话观察台</h1><p>{description}</p>{panels}</main></html>')
    args.output.write_text(html, encoding="utf-8")
    print(f"已生成 {args.output.resolve()}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
