"""A bounded coding-agent loop. Run inside an isolated exercise checkout."""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from uuid import uuid4

SPECS = {
    "search": (
        "Find literal text matches in tracked files. Supply a directory prefix, or . for all files.",
        ["query", "directory"],
    ),
    "files": ("List tracked file paths containing a substring.", ["query"]),
    "read": (
        "Read up to 80 numbered lines of a file, beginning at start (1-based).",
        ["path", "start"],
    ),
    "replace": (
        "Replace exactly one occurrence of old text with new text in a tracked file.",
        ["path", "old", "new"],
    ),
    "create": (
        "Create a new regression test or source file under an existing repository directory.",
        ["path", "content"],
    ),
    "diff": ("Inspect current source changes against the initial tree.", []),
    "test": (
        "Run the specified repository unittest file. Use a relative path to test_*.py.",
        ["path"],
    ),
    "go_check": (
        "Compile one Go package without selecting any tests. Supply its repository-relative directory. Module downloads are disabled.",
        ["directory"],
    ),
    "done": ("Finish after inspecting the resulting change.", ["summary"]),
}


def tool_schema(name, spec):
    description, fields = spec
    props = {key: {"type": "integer" if key == "start" else "string"} for key in fields}
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": props,
                "required": fields,
                "additionalProperties": False,
            },
        },
    }


def git(root, *args):
    run = subprocess.run(["git", *args], cwd=root, capture_output=True, timeout=12)
    if run.returncode > 1:
        raise ValueError("git query failed")
    return run.stdout.decode(errors="replace")


def execute(root, name, args):
    if name == "done":
        return args["summary"]
    if name == "diff":
        return git(root, "diff", "--no-ext-diff")[:4500] or "No changes."
    if name == "search":
        directory = (root / args["directory"]).resolve()
        if not directory.is_relative_to(root):
            raise ValueError("Directory outside the repository")
        return (
            git(
                root,
                "grep",
                "-n",
                "-I",
                "-F",
                "-e",
                args["query"],
                "--",
                str(directory),
            )[:2500]
            or "No matches."
        )
    if name == "files":
        return "\n".join(
            p for p in git(root, "ls-files").splitlines() if args["query"] in p
        )[:4700]
    if name == "go_check":
        package = (root / args["directory"]).resolve()
        if not package.is_relative_to(root) or not package.is_dir():
            raise ValueError("Choose an existing Go package inside the repository.")
        relative = package.relative_to(root)
        result = subprocess.run(
            ["go", "test", "-mod=readonly", "-run", "^$", "./" + str(relative)],
            cwd=root, capture_output=True, text=True, timeout=90,
            env={**os.environ, "GOPROXY": "off", "GOSUMDB": "off", "GOTOOLCHAIN": "local"},
        )
        output = (result.stdout + result.stderr)[-3200:]
        if result.returncode:
            raise ValueError(output or "Go build failed.")
        return output
    path = (root / args["path"]).resolve()
    if not path.is_relative_to(root) or ".git" in path.relative_to(root).parts:
        raise ValueError("Choose a file inside the working tree.")
    if name == "create":
        if not path.parent.is_dir():
            raise ValueError("Choose an existing parent directory.")
        with path.open("x") as stream:
            stream.write(args["content"])
        subprocess.run(
            ["git", "add", "-N", "--", str(path)],
            cwd=root,
            check=True,
            capture_output=True,
        )
        return "Created a new file."
    if not path.is_file() or not git(root, "ls-files", "--", str(path)):
        raise ValueError("Choose a tracked file inside the exercise checkout.")
    if name == "test":
        if not path.match("test_*.py"):
            raise ValueError("Choose a test_*.py unittest file.")
        result = subprocess.run(
            [sys.executable, "-m", "unittest", str(path.relative_to(root))],
            cwd=root,
            capture_output=True,
            timeout=25,
            text=True,
        )
        output = (result.stdout + result.stderr)[-3200:]
        if result.returncode or "Ran 0 tests" in output:
            raise ValueError(output or "No passing test run.")
        return output
    body = path.read_text()
    if name == "read":
        start = max(1, args["start"])
        return "\n".join(
            f"{i}: {s}"
            for i, s in enumerate(body.splitlines()[start - 1 : start + 79], start)
        )
    if name == "replace" and args["old"] and body.count(args["old"]) == 1:
        path.write_text(body.replace(args["old"], args["new"], 1))
        return "Replaced one occurrence."
    raise ValueError("Expected a unique nonempty match.")


def grade_probe_suite(folder):
    """Exit 3 only for a behavioral failure reached during an actual test method."""
    import traceback
    import unittest

    root = Path.cwd().resolve()
    sys.path.insert(0, str(root))

    class ProbeResult(unittest.TextTestResult):
        def __init__(self, *args):
            super().__init__(*args)
            self.invalid_errors = []

        def check_origin(self, test, err, require_project):
            frames = [frame for frame, _ in traceback.walk_tb(err[2])]
            in_test = any(frame.f_code.co_name == getattr(test, "_testMethodName", None)
                          and Path(frame.f_code.co_filename).resolve() == folder / "test_behavior.py"
                          for frame in frames)
            in_project = any(Path(frame.f_code.co_filename).is_absolute()
                             and Path(frame.f_code.co_filename).resolve().is_relative_to(root)
                             for frame in frames)
            if not in_test or (require_project and (not in_project or isinstance(err[1], (ImportError, SyntaxError)))):
                self.invalid_errors.append(test.id())

        def addError(self, test, err):
            self.check_origin(test, err, require_project=True)
            super().addError(test, err)

        def addFailure(self, test, err):
            self.check_origin(test, err, require_project=False)
            super().addFailure(test, err)

    suite = unittest.defaultTestLoader.discover(str(folder), pattern="test_behavior.py")
    result = unittest.TextTestRunner(resultclass=ProbeResult).run(suite)
    if result.invalid_errors:
        print("Review these tests before retrying: " + ", ".join(result.invalid_errors)
              + ". The exception came from discovery, setup, an import, or outside the project. "
              "Check the public contract and distinguish expected exceptions from new defects.", file=sys.stderr)
    if result.skipped or result.expectedFailures or result.unexpectedSuccesses:
        print("The regression needs an executed pass or failure for every check.", file=sys.stderr)
        return 1
    if not result.testsRun or result.invalid_errors:
        return 1
    if result.failures or result.errors:
        return 3
    return 0 if result.wasSuccessful() else 1


def run_probe(root, source):
    """Execute a model-authored unittest separately from the patch and the held-out grader."""
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "test_behavior.py").write_text(source)
        result = subprocess.run(
            [sys.executable, "-B", "-X", f"pycache_prefix={folder}/bytecode",
             str(Path(__file__).resolve()), "--run-probe-suite", folder],
            cwd=root, capture_output=True, text=True, timeout=25,
        )
    return result.returncode, (result.stdout + result.stderr)[-3200:]


def run(root, prompt, log, limit, regression_first=False, review_candidate=False):
    model = os.environ.get("COURSE_MODEL", "qwen3.6-35b-a3b")
    url = (
        os.environ.get("COURSE_BASE_URL", "https://api.cs2680.com/v1").rstrip("/")
        + "/chat/completions"
    )
    headers = {"Content-Type": "application/json"}
    if key := os.environ.get("CS2680_API_KEY"):
        headers["Authorization"] = "Bearer " + key
    regression_first = regression_first or review_candidate
    specs = dict(SPECS)
    if not (root / "go.mod").is_file():
        del specs["go_check"]
    if regression_first:
        specs["probe"] = ("Register a standalone unittest.TestCase reproducing the described problem. Use assertions about public behavior.", ["content"])
    tools = [tool_schema(k, v) for k, v in specs.items()]
    probe = None
    consecutive_reads = 0
    messages = [
        {
            "role": "system",
            "content": "Fix the stated issue in this exercise checkout. Find the relevant implementation, read it, make the smallest correct change, then inspect the diff before calling done. When behavior depends on an edge case, create a small unittest that checks the complete before and after behavior specified by the user. Run it against your edit, fix concrete failures, then finish. After finding the right source, favor one small edit and a test over re-reading the same code.",
        },
        {"role": "user", "content": prompt},
    ]

    if "go_check" in specs:
        messages[0]["content"] += " Use go_check on the edited package to catch build errors, and resolve them before finishing."
    if review_candidate:
        messages[0]["content"] += (
            " An earlier model attempted this task. Independently check its candidate against the original public "
            "requirements before editing. Start by reviewing the current diff and the public interface. Use probe "
            "to compare the observable outputs to an independent oracle when the specification names one. "
            "On small inputs, check all outputs of several varied examples, including one-shot inputs and tie "
            "behavior when the public interface calls for it. Keep oracle and implementation independent. "
            "A green independent probe lets you retain a correct candidate. If it fails, repair the candidate "
            "and rerun the same check before finishing.")
    elif regression_first:
        messages[0]["content"] += (" Before editing, use probe to run a small unittest derived from the task. "
            "It must expose a failing assertion or an unexpected exception inside the project during a test. When choosing cases, vary the legal input values as well as the options, and exercise interactions between public methods on the same object. The harness reruns those tests when you call done.")

    def record(event, **fields):
        if log:
            log.write(
                json.dumps(
                    dict(
                        timestamp=datetime.now(timezone.utc).isoformat(),
                        event=event,
                        **fields,
                    )
                )
                + "\n"
            )
            log.flush()

    record("run_start", model_id=model, workdir=str(root))
    iteration = 0
    reason = "error"
    try:
        for iteration in range(1, limit + 1):
            # Keep tool-call pairs intact but drop old output once the prompt grows.
            if sum(len(str(m)) for m in messages) > 27000:
                for older in messages[2:-8]:
                    if older.get("role") == "tool" and len(older["content"]) > 350:
                        older["content"] = (
                            older["content"][:300]
                            + "\n[older result abbreviated; read again if needed]"
                        )
            if iteration in (6, 12, 18):
                messages.append(
                    {
                        "role": "user",
                        "content": "Review the original requirements and the source already located. Make the first concrete edit now if you have the required code. Use replace with the exact old source.",
                    }
                )
            available = tools
            if consecutive_reads >= 6:
                next_actions = {"probe"} if regression_first and probe is None else {"replace", "create"}
                available = [tool for tool in tools if tool["function"]["name"] in next_actions]
                messages.append({"role": "user", "content": "Use the evidence already gathered for one small, concrete change. Preserve the exact source text and indentation." if "probe" not in next_actions else "Use the observed API to write a small behavioral regression now."})
                if log:
                    print(f"Iteration {iteration}: focusing on {sorted(next_actions)}", file=sys.stderr)
                consecutive_reads = 0
            payload = dict(
                model=model,
                messages=messages,
                tools=available,
                tool_choice="required",
                temperature=0,
                max_tokens=3200,
            )
            if os.getenv("COURSE_BASE_URL"):
                payload["chat_template_kwargs"] = {
                    "enable_thinking": os.environ.get("COURSE_THINKING") == "1"
                }
            for attempt in range(3):
                try:
                    req = urllib.request.Request(
                        url, json.dumps(payload).encode(), headers
                    )
                    with urllib.request.urlopen(req, timeout=180) as resp:
                        response = json.load(resp)
                    break
                except (urllib.error.URLError, TimeoutError) as error:
                    if (
                        attempt == 2
                        or isinstance(error, urllib.error.HTTPError)
                        and error.code < 500
                        and error.code != 429
                    ):
                        raise
                    record(
                        "api_retry",
                        iteration=iteration,
                        error=str(error),
                        backoff_s=2**attempt,
                    )
                    time.sleep(2**attempt)
            usage = response["usage"]
            record(
                "api_request",
                iteration=iteration,
                **{
                    k: usage[k]
                    for k in ("prompt_tokens", "completion_tokens", "total_tokens")
                },
            )
            msg = response["choices"][0]["message"]
            history_message = deepcopy(msg)
            messages.append(history_message)
            calls = msg.get("tool_calls") or []
            if not calls:
                reason = "no_tool_calls"
                return
            done = False
            for index, call in enumerate(calls):
                fn = call["function"]
                name = fn["name"]
                consecutive_reads = consecutive_reads + 1 if name in {"files", "read", "search"} else 0
                raw = fn["arguments"]
                try:
                    args = json.loads(raw)
                except ValueError:
                    args = None
                if not isinstance(args, dict):
                    # Keep the original arguments in the trace while sending parseable history on the next request.
                    history_message["tool_calls"][index]["function"]["arguments"] = "{}"
                record(
                    "tool_call",
                    iteration=iteration,
                    tool_name=name,
                    arguments=args if args is not None else raw,
                )
                try:
                    if (
                        name not in specs
                        or not isinstance(args, dict)
                        or set(args) != set(specs[name][1])
                    ):
                        raise ValueError("Invalid tool or arguments.")
                    if name == "probe":
                        if probe is not None:
                            raise ValueError("The failing regression has already been registered.")
                        code, output = run_probe(root, args["content"])
                        if code != 3 and not (review_candidate and code == 0):
                            raise ValueError("Expected an assertion failure or a project exception reached by a test method. " + output)
                        probe = args["content"]
                        result = ("Reproduced the bug. Implement the fix. " if code else
                                  "The candidate passed your independent check. Review any remaining requirements. ") + output
                    elif regression_first and name in ("replace", "create", "done") and probe is None:
                        raise ValueError("Reproduce the issue with probe before editing the implementation.")
                    else:
                        if regression_first and name == "done":
                            code, output = run_probe(root, probe)
                            if code or "Ran 0 tests" in output:
                                raise ValueError("Your regression still fails. " + output)
                            if log:
                                print(f"Iteration {iteration}: regression probe passed", file=sys.stderr)
                        result = str(execute(root, name, args))[:4800]
                    failed = False
                    done = done or name == "done"
                except (
                    OSError,
                    ValueError,
                    KeyError,
                    TypeError,
                    subprocess.SubprocessError,
                ) as error:
                    result = str(error)[:4800]
                    failed = True
                record(
                    "tool_result",
                    iteration=iteration,
                    tool_name=name,
                    result=result,
                    is_error=failed,
                )
                messages.append(
                    dict(role="tool", tool_call_id=call["id"], content=result)
                )
            if done:
                reason = "done"
                return
        reason = "iteration_limit"
    finally:
        record("run_end", reason=reason, num_iterations=iteration)


def apply_review_candidate(root, patch):
    # Keep the course runner's unstaged-diff format, including newly created source files.
    list_untracked = ["git", "ls-files", "--others", "--exclude-standard", "-z"]
    before = set(subprocess.check_output(list_untracked, cwd=root).split(b"\0"))
    subprocess.run(["git", "apply", str(patch.resolve())], cwd=root, check=True)
    after = set(subprocess.check_output(list_untracked, cwd=root).split(b"\0"))
    created = sorted(after - before)
    if created:
        subprocess.run(["git", "--literal-pathspecs", "add", "-N", "--", *created], cwd=root, check=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--run-probe-suite":
        raise SystemExit(grade_probe_suite(Path(sys.argv[2]).resolve()))
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("-p", required=True)
    p.add_argument("workdir", type=Path)
    p.add_argument("--regression-first", action="store_true", help="Require a failing Python unittest before editing, then rerun it at completion. Use inside an isolated Python task container.")
    p.add_argument("--review-patch", type=Path, help="Apply this earlier model candidate to a fresh Python checkout and independently check its public behavior.")
    p.add_argument("--log", action="store_true")
    p.add_argument("--max-iterations", type=int, default=24)
    opts = p.parse_args()
    stream = None
    if opts.log:
        folder = Path("madsLoop_logs")
        folder.mkdir(exist_ok=True)
        stream = (folder / (uuid4().hex + ".jsonl")).open("x")
    try:
        root = opts.workdir.resolve(strict=True)
        if opts.review_patch and opts.review_patch.stat().st_size:
            apply_review_candidate(root, opts.review_patch)
        run(root, opts.p, stream, opts.max_iterations, opts.regression_first,
            review_candidate=bool(opts.review_patch))
    finally:
        if stream:
            stream.close()
