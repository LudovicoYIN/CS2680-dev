"""观察台参考实现。输入来自随书文件，每个函数都可单独运行。"""
from statistics import median


def answer(events):
    for event in reversed(events):
        if event.get("type") == "result" and not event.get("parent_tool_use_id"):
            return event.get("result") or "整轮结束，未附回复文本。"
    return "节选中没有整轮回复。"


def tools(events):
    requests = {}
    results = {}
    for event in events:
        message = event.get("message")
        if not isinstance(message, dict):
            continue
        for block in message.get("content", []):
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                requests[block["id"]] = block
            elif block.get("type") == "tool_result":
                results[block["tool_use_id"]] = block
    return [(call, results.get(key)) for key, call in requests.items()]


def outcome(events):
    runtime_error = any(event.get("type") == "lens_error" for event in events)
    for event in reversed(events):
        if event.get("type") == "result" and not event.get("parent_tool_use_id"):
            failed = runtime_error or event.get("is_error") or event.get("subtype", "").startswith("error")
            return ("失败" if failed else "完成"), event.get("duration_ms")
    return ("失败" if runtime_error else "节选 · 整轮状态未知"), None


def first_visible(run):
    seconds = median(row["first_visible_s"] for row in run["requests"])
    return "首个可见输出中位时间", f"{seconds:.3f} 秒"


def throughput(run):
    tokens = sum(row["usage"]["completion_tokens"] for row in run["requests"])
    return "整批输出吞吐", f"{tokens / run['summary']['wall_s']:.2f} 词元/秒"


def cached_input(run):
    counts = [row["usage"]["prompt_tokens_details"]["cached_tokens"]
              for row in run["requests"]]
    return "按请求顺序命中的词元数", "、".join(map(str, counts))


def metrics(run):
    return [first_visible(run), throughput(run), cached_input(run)]
