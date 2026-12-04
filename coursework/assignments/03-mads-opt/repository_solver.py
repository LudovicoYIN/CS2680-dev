"""Repository editing loop for the CS2680 dispatcher and its Sandbox."""
import json
from pathlib import PurePosixPath
import shlex
import time

from .sandbox import SandboxPathError


FIELDS = {
    "files": ("List up to 60 tracked filenames containing a literal substring.", ["query"]),
    "search": ("Find a literal string under a repository directory. Use . for the root.", ["directory", "query"]),
    "read": ("Read 50 lines starting at a one-based line number.", ["path", "start"]),
    "replace": ("Replace exactly one occurrence of old text in a repository file.", ["path", "old", "new"]),
    "create": ("Create a new repository source file. This refuses to overwrite an existing file.", ["path", "content"]),
    "diff": ("Inspect the current working tree diff.", []),
    "done": ("Finish after checking the requested changes.", []),
}


def schemas():
    tools = []
    for name, (description, keys) in FIELDS.items():
        properties = {k: {"type": "integer" if k == "start" else "string"} for k in keys}
        tools.append({"type": "function", "function": {
            "name": name, "description": description, "parameters": {
                "type": "object", "properties": properties, "required": keys,
                "additionalProperties": False}}})
    return tools


def checked_path(value):
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or ".git" in path.parts:
        raise ValueError("Choose a path inside the working tree.")
    return str(path)


def action(sandbox, name, args):
    if name not in FIELDS or set(args) != set(FIELDS[name][1]):
        raise ValueError("Unknown tool or incorrect arguments.")
    if name == "done":
        return "Finished."
    if name == "files":
        output = sandbox.exec("git ls-files", timeout_s=15)["output"]
        return "\n".join(p for p in output.splitlines() if args["query"] in p)[:3200] or "No files."
    if name == "search":
        path = checked_path(args["directory"])
        command = shlex.join(["git", "grep", "-n", "-I", "-F", "-e", args["query"], "--", path])
        return sandbox.exec(command + " | head -c 3200", timeout_s=20)["output"] or "No matches."
    if name == "diff":
        return sandbox.exec("git diff --no-ext-diff | head -c 4500", timeout_s=20)["output"] or "Empty diff."
    path = checked_path(args["path"])
    if name == "create":
        exists = sandbox.exec(shlex.join(["test", "-e", path]), timeout_s=10)
        if exists["exit_code"] != 1:
            raise ValueError("Choose a new file or use replace.")
        sandbox.write_text(path, args["content"])
        tracked = sandbox.exec(shlex.join(["git", "add", "-N", "--", path]), timeout_s=10)
        if tracked["exit_code"]:
            raise ValueError(tracked["output"][:500])
        return "Created file."
    text = sandbox.read_text(path)
    if name == "read":
        start = max(1, args["start"])
        return "\n".join(f"{i}: {line}" for i, line in enumerate(text.splitlines()[start-1:start+49], start))
    old = args["old"]
    if not old or text.count(old) != 1:
        raise ValueError("Choose a unique nonempty old text and preserve indentation.")
    sandbox.write_text(path, text.replace(old, args["new"], 1))
    return "Replaced one occurrence."


def solve_repository(client, model, sandbox, instruction, logger, deadline=None, limit=32):
    messages = [
        {"role": "system", "content": "Resolve the requested repository maintenance task. Search the implementation, read it, then edit as soon as you know the relevant location. Inspect your diff before finishing. Use only the supplied repository tools."},
        {"role": "user", "content": instruction}]
    tools = schemas()
    for turn in range(1, limit + 1):
        remaining = 150 if deadline is None else min(150, deadline - time.monotonic() - 2)
        if remaining <= 0:
            return turn - 1, "time_limit"
        if sum(len(str(m)) for m in messages) > 30000:
            for older in messages[2:-8]:
                if older["role"] == "tool" and len(older["content"]) > 350:
                    older["content"] = older["content"][:300] + "\n[abbreviated]"
        options = {}
        if model == "course-local":
            options["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}
        response = client.chat.completions.create(
            model=model, messages=messages, tools=tools, temperature=0,
            max_tokens=2000, timeout=remaining, **options)
        usage = response.usage
        logger.api_request(turn, usage.prompt_tokens, usage.completion_tokens, usage.total_tokens, model)
        message = response.choices[0].message
        calls = message.tool_calls or []
        if not calls:
            return turn, "no_tool_calls"
        messages.append({"role": "assistant", "content": message.content,
                         "tool_calls": [c.model_dump(exclude_none=True) for c in calls]})
        done = False
        for call in calls:
            name = call.function.name
            raw = call.function.arguments
            try:
                args = json.loads(raw)
            except ValueError:
                args = raw
            logger.tool_call(turn, name, args)
            try:
                result = action(sandbox, name, args)[:4500]
                failed = False
                done = done or name == "done"
            except (ValueError, TypeError, KeyError, RuntimeError, OSError, SandboxPathError) as error:
                result, failed = str(error)[:4500], True
            logger.tool_result(turn, name, result, failed)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
        if done:
            return turn, "done"
    return limit, "iteration_limit"
