"""General A5 file-task agent. The dispatcher grades each sandbox after done()."""
import os
import time

from dispatcher import DispatcherShutdown
from openai import OpenAI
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
                limit = task.get("time_limit_s")
                deadline = time.monotonic() + limit if limit is not None else None
                key = task["task"]
                sandbox = Sandbox(task["sandbox_url"], task["workdir"])
                turns, reason = solve_repository(self.client, self.model, sandbox,
                    task["instruction"], self.dispatcher.logger(key), deadline=deadline,
                    allow_python=True, file_task=True)
                self.dispatcher.done(key, reason, turns)
        except DispatcherShutdown:
            return
