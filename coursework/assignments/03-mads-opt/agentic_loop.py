"""Copy this module and repository_solver.py into the A3 starter src directory."""
import os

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
        turns, reason = solve_repository(self.client, self.model, sandbox, instruction, self.dispatcher.logger(key))
        if self.dispatcher.extract_patch(key):
            self.dispatcher.evaluate(key)
        self.dispatcher.done(key, reason, turns)
