"""A file-generation exercise for the Terminal-Bench cancel-async-tasks container."""
import os
from pathlib import Path
import time

from openai import OpenAI
from dispatcher import DispatcherShutdown
from .sandbox import Sandbox


class Agent:
    def __init__(self, dispatcher):
        self.dispatcher = dispatcher
        self.model = os.environ["CS2680_MODEL_STANDARD"]
        self.client = OpenAI(base_url=os.environ["CS2680_BASE_URL"], api_key=os.environ["CS2680_API_KEY"], max_retries=0)

    def run(self):
        try:
            while (task := self.dispatcher.next_task()) is not None:
                self.solve(task)
        except DispatcherShutdown:
            return

    def solve(self, task):
        key = task["task"]
        instruction = task["instruction"]
        if "/app/run.py" not in instruction or "async run_tasks" not in instruction:
            self.dispatcher.done(key, "outside_async_lab", 0)
            return
        budget = task.get("time_limit_s")
        deadline = time.monotonic() + (budget if budget is not None else 300)
        sandbox = Sandbox(task["sandbox_url"], task["workdir"])
        logger = self.dispatcher.logger(key)
        messages = [{"role": "system", "content": "Write the complete Python module for the following exercise. Return only the source code. Use Python 3.13 structured concurrency to preserve async cleanup when the top-level task is cancelled. Use a fixed number of workers on a shared iterator and a TaskGroup. Do not cancel any worker twice."},
                    {"role": "user", "content": instruction}]
        for turn in range(1, 4):
            remaining = deadline - time.monotonic()
            if remaining < 5:
                self.dispatcher.done(key, "time_limit", turn - 1)
                return
            options = {"extra_body": {"chat_template_kwargs": {"enable_thinking": False}}} if self.model == "course-local" else {}
            answer = self.client.chat.completions.create(model=self.model, temperature=0, max_tokens=3000,
                         messages=messages, timeout=min(150, remaining - 2), **options)
            usage = answer.usage
            logger.api_request(turn, usage.prompt_tokens, usage.completion_tokens, usage.total_tokens, self.model)
            source = (answer.choices[0].message.content or "").strip()
            if source.startswith("```") and source.endswith("```"):
                source = source.partition("\n")[2][:-3].rstrip()
            try:
                compile(source, "run.py", "exec")
                if not source:
                    raise ValueError("Empty module")
            except (SyntaxError, ValueError) as err:
                messages.extend([{"role": "assistant", "content": source},
                                 {"role": "user", "content": f"The Python compiler reported {err}. Return the corrected module."}])
                continue
            logger.tool_call(turn, "write_text", {"path": "/app/run.py", "content": source})
            sandbox.write_text("/app/run.py", source + "\n")
            logger.tool_result(turn, "write_text", "Wrote run.py", False)
            check = Path(__file__).with_name("check_cleanup.py").read_text()
            logger.tool_call(turn, "write_text", {"path": "/app/course_check.py", "content": check})
            sandbox.write_text("/app/course_check.py", check)
            logger.tool_result(turn, "write_text", "Wrote local behavioral check", False)
            logger.tool_call(turn, "check", {"command": "python /app/course_check.py"})
            report = sandbox.exec("python /app/course_check.py", timeout_s=8)
            failed = bool(report["exit_code"] or report["timed_out"])
            logger.tool_result(turn, "check", report["output"][:800], failed)
            if not failed:
                self.dispatcher.done(key, "done", turn)
                return
            messages.extend([{"role": "assistant", "content": source}, {"role": "user", "content":
                "A local cancellation check failed. A pending job should stay queued; active workers must finish asynchronous cleanup before returning. "
                + report["output"][-800:] + " Return the corrected module."}])
        self.dispatcher.done(key, "invalid_module", turn)
