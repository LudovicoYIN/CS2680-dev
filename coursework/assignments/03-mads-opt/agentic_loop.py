"""Copy this module and repository_solver.py into the A3 starter src directory."""
import os
from pathlib import Path
import time

from openai import OpenAI
from dispatcher import DispatcherShutdown
from .repository_solver import solve_repository
from .sandbox import Sandbox


class Agent:
    def __init__(self, dispatcher):
        self.dispatcher = dispatcher
        self.model = os.environ["CS2680_MODEL_STANDARD"]
        self.client = OpenAI(base_url=os.environ["CS2680_BASE_URL"], api_key=os.environ["CS2680_API_KEY"], max_retries=1)

    def run(self):
        try:
            while (task := self.dispatcher.next_task()) is not None:
                self.solve(task)
        except DispatcherShutdown:
            return

    def solve(self, task):
        key = task["task"]
        sandbox = Sandbox(task["sandbox_url"], task["workdir"])
        instruction = "\n".join(str(task.get(k, "")) for k in ("problem_statement", "requirements", "interface"))
        logger = self.dispatcher.logger(key)
        budget = task.get("time_limit_s")
        deadline = time.monotonic() + budget if budget is not None else None
        turns, reason = solve_repository(self.client, self.model, sandbox, instruction, logger, deadline)
        if self.dispatcher.extract_patch(key):
            previous_patch = Path(self.dispatcher.patch_path(key)).read_text()
            verdict = self.dispatcher.evaluate(key)
            if verdict["tests_failed"] and (deadline is None or time.monotonic() < deadline - 10):
                self.dispatcher.continue_task(key)
                excerpt = previous_patch[:4800]
                if len(excerpt) < len(previous_patch):
                    excerpt += "\n[diff excerpt ends here; inspect the remaining changes in the workspace]"
                followup = (instruction + f"\nThe previous patch failed {verdict['tests_failed']} of "
                            f"{verdict['tests_total']} checks. Retain behavior already fixed. Trace the "
                            "production entry point against the original requirements, including paths "
                            "not covered by existing tests. Review this previous attempt:\n" + excerpt)
                turns, reason = solve_repository(self.client, self.model, sandbox, followup, logger, deadline,
                                                 limit=18, start_turn=turns)
                if self.dispatcher.extract_patch(key):
                    retry = self.dispatcher.evaluate(key)
                    worse = retry["tests_failed"] > verdict["tests_failed"]
                else:
                    worse = True
                if worse:
                    # The dispatcher records the latest evaluation. Restore and re-grade the better patch.
                    self.dispatcher.continue_task(key)
                    self.dispatcher.submit_patch(key, previous_patch)
                    self.dispatcher.evaluate(key)
        self.dispatcher.done(key, reason, turns)
