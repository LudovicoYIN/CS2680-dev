"""Replay successful Python edits in memory and report syntax regressions without running project code."""
import argparse
import ast
import json
from pathlib import Path, PurePosixPath
import subprocess


def syntax_issue(source, filename):
    try:
        ast.parse(source, filename)
    except SyntaxError as error:
        return {"line": error.lineno, "column": error.offset, "message": error.msg}
    return None


def audit(trace, repo, revision):
    files = {}
    changed = 0
    transitions = []
    pending = None
    for line in trace:
        event = json.loads(line)
        name = event.get("tool_name")
        if name not in {"create", "replace"}:
            continue
        if event["event"] == "tool_call":
            pending = event
            continue
        if event["event"] != "tool_result":
            continue
        if not pending or (pending["iteration"], pending["tool_name"]) != (event["iteration"], name):
            raise ValueError("Trace has an unmatched file edit")
        call, pending = pending, None
        if event["is_error"]:
            continue
        args = call["arguments"]
        path = PurePosixPath(args["path"])
        if path.is_absolute() and path.is_relative_to("/app"):
            path = path.relative_to("/app")
        if path.suffix != ".py":
            continue
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Unsupported traced path: {path}")
        if name == "create":
            if path in files:
                raise ValueError(f"Duplicate successful create: {path}")
            original, candidate = "", args["content"]
        else:
            if path not in files:
                files[path] = subprocess.check_output(
                    ["git", "-C", str(repo), "show", f"{revision}:{path}"], text=True)
            original = files[path]
            old = args["old"]
            if not old or original.count(old) != 1:
                raise ValueError(f"Trace diverges from source at iteration {event['iteration']}: {path}")
            candidate = original.replace(old, args["new"], 1)
        before = syntax_issue(original, str(path))
        after = syntax_issue(candidate, str(path))
        if bool(before) != bool(after):
            transitions.append({"turn": event["iteration"], "file": str(path),
                                "state": "invalid" if after else "valid", "diagnostic": after})
        files[path] = candidate
        changed += 1
    if pending:
        raise ValueError("Trace ends before the last edit result")
    return {"python_edits_replayed": changed, "syntax_transitions": transitions}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=argparse.FileType("r", encoding="utf-8"))
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="matching Git checkout")
    parser.add_argument("--revision", default="HEAD", help="original task commit")
    args = parser.parse_args()
    print(json.dumps(audit(args.trace, args.repo, args.revision), indent=2))
