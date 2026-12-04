"""Repository editing loop for the CS2680 dispatcher and its Sandbox."""
import ast
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import time

from openai import APIError

from .sandbox import SandboxPathError


FIELDS = {
    "files": ("List up to 60 workspace filenames containing a literal substring.", ["query"]),
    "search": ("Find a literal string under a repository directory. Use . for the root.", ["directory", "query"]),
    "read": ("Read 50 lines starting at a one-based line number.", ["path", "start"]),
    "replace": ("Replace exactly one occurrence of old text in a repository file.", ["path", "old", "new"]),
    "create": ("Create a new repository source file. This refuses to overwrite an existing file.", ["path", "content"]),
    "diff": ("Inspect the current working tree diff.", []),
    "done": ("Finish after checking the requested changes.", []),
}


def schemas(allow_python=False, file_task=False, lookup_mode="manual"):
    tools = []
    fields = dict(FIELDS)
    if file_task:
        fields.pop("diff")
        fields.update({
            "search": ("Find literal text under a workspace directory. Use . for the root.", ["directory", "query"]),
            "replace": ("Replace exactly one occurrence of old text in a workspace file.", ["path", "old", "new"]),
            "create": ("Create a workspace file with its complete content.", ["path", "content"]),
            "compile_document": ("Compile one workspace Coq (.v) or LaTeX (.tex) file using the installed compiler. "
                                 "Returns diagnostics and leaves compiled files beside the source.", ["path"]),
        })
        if lookup_mode != "off":
            fields["coq_lookup"] = (
                "Use the installed Coq library to Search for a pattern or Check a name. "
                "Choose a library imported by the source, or an empty string for the default environment. "
                "Omit the final period.", ["library", "query"])
    if allow_python:
        fields["file_info"] = ("Check whether a requested output path exists and report its type and size in bytes.", ["path"])
        fields["run_python"] = ("Run a workspace Python program or independent self-check, with no arguments. Returns stdout, stderr, and exit status.", ["path"])
    for name, (description, keys) in fields.items():
        properties = {k: {"type": "integer" if k == "start" else "string"} for k in keys}
        tools.append({"type": "function", "function": {
            "name": name, "description": description, "parameters": {
                "type": "object", "properties": properties, "required": keys,
                "additionalProperties": False}}})
    return tools


def checked_path(value, workdir):
    path = PurePosixPath(value)
    if path.is_absolute() and path.is_relative_to(workdir):
        path = path.relative_to(workdir)
    if path.is_absolute() or ".." in path.parts or ".git" in path.parts:
        raise ValueError("Choose a path inside the working tree.")
    return str(path)


def check_python_edit(path, candidate, original=None):
    """Keep a parseable Python module parseable, using the agent interpreter's grammar."""
    if os.environ.get("CS2680_CHECK_PYTHON_EDITS") != "1" or not path.endswith(".py"):
        return
    try:
        ast.parse(candidate, filename=path)
    except SyntaxError as error:
        if original is not None:
            try:
                ast.parse(original, filename=path)
            except SyntaxError:
                # A legacy dialect or a deliberately incomplete fixture may already fail to parse.
                return
        line = (error.text or "").rstrip()
        raise ValueError(f"Edit not written. {path}:{error.lineno}:{error.offset} "
                         f"{error.msg}. Proposed line: {line}") from error


def action(sandbox, name, args, allow_python=False, file_task=False, lookup_mode="manual"):
    if file_task and lookup_mode != "off" and name == "coq_lookup" and set(args) == {"library", "query"}:
        if not isinstance(args["library"], str) or not isinstance(args["query"], str):
            raise ValueError("The library name and lookup query must be text.")
        library = args["library"].strip()
        query = args["query"].strip()
        if library and not re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*", library):
            raise ValueError("Choose one qualified Coq library name.")
        if (len(query) > 500 or not re.fullmatch(r"(?:Search|Check) [\w .()=+*<>?:,'/\-]+", query)
                or re.search(r"\.(?!\w)|\(\*|\*\)", query)):
            raise ValueError("Provide one Search or Check query without its terminating period.")
        source = (f"Require Import {library}.\n" if library else "") + query + ".\n"
        report = sandbox.exec(shlex.join(["printf", "%s", source]) + " | coqtop -quiet", timeout_s=15)
        output = report["output"].strip()
        if report["exit_code"] or report["timed_out"] or "Error:" in output:
            raise ValueError("Coq lookup failed: " + output[-1800:])
        return output[:3600]
    if file_task and name == "compile_document" and set(args) == {"path"}:
        path = PurePosixPath(checked_path(args["path"], sandbox.workdir))
        compilers = {
            ".v": ["coqc"],
            ".tex": ["env", "openin_any=p", "openout_any=p", "pdflatex",
                     "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error"],
        }
        if path.suffix not in compilers:
            raise ValueError("Choose a Coq (.v) or LaTeX (.tex) source.")
        command = shlex.join([*compilers[path.suffix], "./" + path.name])
        cwd = str(PurePosixPath(sandbox.workdir) / path.parent)
        report = sandbox.exec(command, cwd=cwd, timeout_s=40)
        output = report["output"][-3000:]
        if report["exit_code"] or report["timed_out"]:
            hint = " Use coq_lookup to search the installed library for the remaining goal." if path.suffix == ".v" and lookup_mode != "off" else ""
            raise ValueError(f"Compilation failed: {output}{hint}")
        return "Compilation succeeded. " + output
    if allow_python and name == "file_info" and set(args) == {"path"}:
        path = checked_path(args["path"], sandbox.workdir)
        command = shlex.join(["stat", "-c", "%F, %s bytes", "--", path])
        report = sandbox.exec(command, timeout_s=10)
        if report["exit_code"]:
            raise ValueError(report["output"][:400] or "Path could not be inspected.")
        return report["output"].strip()
    if allow_python and name == "run_python" and set(args) == {"path"}:
        file = checked_path(args["path"], sandbox.workdir)
        if not file.endswith(".py"):
            raise ValueError("Choose a Python file.")
        wrapper = Path(__file__).with_name("check_program.py").read_text()
        # Some task images ship only their domain toolchain; the dispatcher also mounts CPython.
        interpreter = ('if command -v python3 >/dev/null 2>&1; then py=python3; '
                       'elif test -e /lib/ld-musl-x86_64.so.1; then py=/opt/agentpy_musl/bin/python3; '
                       'else py=/opt/agentpy/bin/python3; fi')
        command = interpreter + '; exec "$py" ' + shlex.join(["-I", "-B", "-c", wrapper, file])
        report = sandbox.exec(command, timeout_s=20)
        text = report["output"][-3000:]
        if report["exit_code"] or report["timed_out"]:
            raise ValueError(f"Program failed: {text}")
        return "Program exited successfully. " + text
    if name not in FIELDS or set(args) != set(FIELDS[name][1]):
        raise ValueError("Unknown tool or incorrect arguments.")
    if name == "done":
        return "Finished."
    if name == "files":
        listing = ("if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then "
                   "git ls-files --cached --others --exclude-standard; else find . -type f; fi")
        select = shlex.join(["grep", "-F", "-e", args["query"]])
        command = f"{listing} | {select} | head -n 60 | head -c 3200"
        return sandbox.exec(command, timeout_s=15)["output"] or "No files."
    if name == "search":
        path = checked_path(args["directory"], sandbox.workdir)
        arguments = ["-n", "-I", "-F", "-e", args["query"], "--", path]
        repository = shlex.join(["git", "grep", *arguments])
        directory = shlex.join(["grep", "-r", *arguments])
        command = (f"if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then {repository}; "
                   f"else {directory}; fi | head -c 3200")
        return sandbox.exec(command, timeout_s=20)["output"] or "No matches."
    if name == "diff":
        command = ("if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then git diff --no-ext-diff | head -c 4500; "
                   "else echo 'This directory has no Git history. Inspect the requested output file directly.'; fi")
        return sandbox.exec(command, timeout_s=20)["output"] or "Empty diff."
    path = checked_path(args["path"], sandbox.workdir)
    if name == "create":
        exists = sandbox.exec(shlex.join(["test", "-e", path]), timeout_s=10)
        if exists["exit_code"] != 1:
            raise ValueError("Choose a new file or use replace.")
        check_python_edit(path, args["content"])
        sandbox.write_text(path, args["content"])
        tracked = sandbox.exec("if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then " + shlex.join(["git", "add", "-N", "--", path]) + "; fi", timeout_s=10)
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
    candidate = text.replace(old, args["new"], 1)
    check_python_edit(path, candidate, text)
    sandbox.write_text(path, candidate)
    return "Replaced one occurrence."


def evidence_notes(evidence):
    return "\n".join(entry[:220] + (" … " + entry[-160:] if len(entry) > 220 else "")
                     for entry in evidence[-8:])


def complete_with_context_retry(client, messages, instruction, evidence, timeout, **params):
    """Retry one context-size rejection from the intact task and bounded observations."""
    started = time.monotonic()
    try:
        return client.chat.completions.create(messages=messages, timeout=timeout, **params)
    except APIError as error:
        body = getattr(error, "body", None)
        details = body.get("error", body) if isinstance(body, dict) else {}
        details = details if isinstance(details, dict) else {}
        kinds = (details.get("code"), details.get("type"))
        message = str(details.get("message", error)).lower()
        recognized = "context_length_exceeded" in kinds or "exceed_context_size_error" in kinds or any(
            phrase in message for phrase in ("exceeds the available context size", "maximum context length")
        )
        remaining = timeout - (time.monotonic() - started)
        if getattr(error, "status_code", None) != 400 or not recognized or remaining <= 0:
            raise
        condensed = [messages[0], {"role": "user", "content": instruction}]
        if evidence:
            condensed.append({"role": "user", "content": "Recent workspace observations:\n" + evidence_notes(evidence)})
        if sum(len(str(m)) for m in condensed) >= sum(len(str(m)) for m in messages):
            raise
        messages[:] = condensed
    return client.chat.completions.create(messages=messages, timeout=remaining, **params)


def propose_edit(client, model, sandbox, instruction, evidence, logger, turn, remaining, options, file_task=False):
    fields = {key: {"type": "string"} for key in ("path", "old", "new")}
    fields["operation"] = {"type": "string", "enum": ["replace", "create"]}
    schema = {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
    response_format = {"type": "json_object"}
    if model == "course-local":
        response_format = {"type": "json_schema", "json_schema": {"name": "source_edit", "schema": schema}}
    messages = [{"role": "system", "content":
        "Submit a concrete source edit using JSON with string fields operation, path, old, new. "
        "For replace, old must occur exactly once, including indentation. Remove displayed line numbers. "
        "For create, old is empty and new is the complete new file. Use an existing directory. "
        "Pick one missing behavior and implement a short, complete edit. Generate large outputs with a compact program."},
        {"role": "user", "content": instruction + ("\nRecent workspace observations:\n" if file_task else "\nRecent repository evidence:\n") + "\n".join(evidence)[-22000:]}]
    response = complete_with_context_retry(client, messages, instruction, evidence, remaining, model=model,
        temperature=0, max_tokens=3200, response_format=response_format, **options)
    usage = response.usage
    logger.api_request(turn, usage.prompt_tokens, usage.completion_tokens, usage.total_tokens, model)
    try:
        edit = json.loads(response.choices[0].message.content)
        name = edit["operation"]
        if name not in ("create", "replace"):
            raise ValueError("invalid edit operation")
        args = {"path": edit["path"], "content": edit["new"]} if name == "create" else {
            "path": edit["path"], "old": edit["old"], "new": edit["new"]}
    except (ValueError, KeyError, TypeError):
        return "No edit applied. Expected a JSON source edit."
    logger.tool_call(turn, name, args)
    try:
        result = action(sandbox, name, args)
        failed = False
    except (OSError, ValueError, TypeError, KeyError, SandboxPathError) as error:
        result, failed = str(error), True
    logger.tool_result(turn, name, result, failed)
    return f"{name} {args['path']}: {result}"


def compact_history(messages, evidence):
    """Retain the original task and complete recent model/tool exchanges."""
    if sum(len(str(message)) for message in messages) <= 30000:
        return messages
    start = len(messages)
    used = 0
    for index in range(len(messages) - 1, 1, -1):
        message = messages[index]
        used += len(str(message))
        if message["role"] in ("assistant", "user"):
            if used > 15000 and start < len(messages):
                break
            start = index
    notes = evidence_notes(evidence)
    return [*messages[:2], {"role": "user", "content": "Earlier workspace observations:\n" + notes},
            *messages[start:]]


def solve_repository(client, model, sandbox, instruction, logger, deadline=None, limit=32, start_turn=0,
                     allow_python=False, file_task=False):
    messages = [
        {"role": "system", "content": "Complete the requested task in the workspace. When a file must be created, use create with its full content as soon as the specification is clear. For existing source, search and read before making focused edits. Inspect the output before finishing. Use only the supplied repository tools."},
        {"role": "user", "content": instruction}]
    if file_task:
        messages[0]["content"] = (
            "Complete the instruction in this task's working directory. Locate its inputs and create the requested "
            "deliverables at their specified paths. Use the installed compiler for supported document formats. "
            "Independently check the resulting files and fix any failures before finishing."
        )
    if allow_python:
        messages[0]["content"] += (" Use run_python to actually generate requested data files or run an independent "
            "behavioral self-check based on the task instructions. Check boundary conditions, inspect failures, "
            "and correct your solution before finishing.")
    lookup_mode = os.environ.get("CS2680_COQ_LOOKUP_MODE", "manual") if file_task else "off"
    if lookup_mode not in {"off", "manual", "after-error"}:
        raise ValueError("CS2680_COQ_LOOKUP_MODE must be off, manual or after-error.")
    tools = schemas(allow_python, file_task, lookup_mode)
    needs_lookup = False
    reads_since_edit = 0
    malformed_edits = 0
    evidence = []
    thinking = os.environ.get("CS2680_ENABLE_THINKING", "0" if model == "course-local" else None)
    options = {}
    if thinking is not None:
        if thinking not in {"0", "1"}:
            raise ValueError("CS2680_ENABLE_THINKING must be 0 or 1.")
        options["extra_body"] = {"chat_template_kwargs": {"enable_thinking": thinking == "1"}}
    for turn in range(start_turn + 1, start_turn + limit + 1):
        remaining = 150 if deadline is None else min(150, deadline - time.monotonic() - 2)
        if remaining <= 0:
            return turn - 1, "time_limit"
        if allow_python and turn == start_turn + max(1, 3 * limit // 4):
            messages.append({"role": "user", "content":
                "You have used three quarters of the available iterations. Re-read the original deliverables. "
                "Write the most complete result you can now, verify its path with file_info, and use the remaining "
                "turns to check its behavior and fix specific failures."})
        messages = compact_history(messages, evidence)
        if not needs_lookup and (reads_since_edit >= 5 or malformed_edits >= 2):
            try:
                outcome = propose_edit(client, model, sandbox, instruction, evidence, logger, turn, remaining, options, file_task)
            except APIError as error:
                return turn, f"model_api_error_{error.__class__.__name__}"
            evidence.append(outcome)
            review = "Check the resulting output files" if file_task else "Inspect the diff"
            messages.append({"role": "user", "content": f"Edit step: {outcome}. {review} and tackle the next outstanding requirement."})
            reads_since_edit = 0
            malformed_edits = 0
            continue
        if needs_lookup:
            messages.append({"role": "user", "content":
                "Use the compiler diagnostic to search the installed Coq library before editing again. "
                "Construct a Search pattern for a useful subexpression with wildcard arguments, or Check a lemma name. "
                "Choose the library from the source file. Inspect the returned type before using it."})
            options["tool_choice"] = {"type": "function", "function": {"name": "coq_lookup"}}
            needs_lookup = False
        try:
            response = complete_with_context_retry(client, messages, instruction, evidence, remaining,
                model=model, tools=tools, temperature=0, max_tokens=2000, **options)
        except APIError as error:
            return turn, f"model_api_error_{error.__class__.__name__}"
        usage = response.usage
        logger.api_request(turn, usage.prompt_tokens, usage.completion_tokens, usage.total_tokens, model)
        message = response.choices[0].message
        calls = message.tool_calls or []
        if not calls:
            return turn, "no_tool_calls"
        history_calls = [call.model_dump(exclude_none=True) for call in calls]
        messages.append({"role": "assistant", "content": message.content, "tool_calls": history_calls})
        done = False
        for index, call in enumerate(calls):
            name = call.function.name
            raw = call.function.arguments
            try:
                args = json.loads(raw)
            except ValueError:
                args = raw
            if not isinstance(args, dict):
                if name in {"replace", "create"}:
                    malformed_edits += 1
                history_calls[index]["function"]["arguments"] = "{}"
                logger.tool_call(turn, name, raw)
                result = "Invalid JSON arguments. Retry with a shorter, complete JSON object."
                logger.tool_result(turn, name, result, True)
                messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
                continue
            logger.tool_call(turn, name, args)
            try:
                result = action(sandbox, name, args, allow_python=allow_python, file_task=file_task,
                                lookup_mode=lookup_mode)[:4500]
                failed = False
                done = done or name == "done"
            except (ValueError, TypeError, KeyError, RuntimeError, OSError, SandboxPathError) as error:
                result, failed = str(error)[:4500], True
            if (lookup_mode == "after-error" and name == "compile_document" and failed
                    and str(args.get("path", "")).endswith(".v")):
                needs_lookup = True
            if not failed and name in {"replace", "create"}:
                reads_since_edit = 0
                malformed_edits = 0
            elif name in {"files", "search", "read", "coq_lookup"}:
                reads_since_edit += 1
            logger.tool_result(turn, name, result, failed)
            evidence.append(f"{name} {str(args)[:450]}\n{result}")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
        if done:
            return turn, "done"
    return start_turn + limit, "iteration_limit"
