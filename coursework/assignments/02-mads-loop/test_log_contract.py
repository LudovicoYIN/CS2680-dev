"""Exercise the A2 log contract with scripted model replies and real local tool execution."""
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from audit_log import audit
from madsLoop import run


class LogContractTests(unittest.TestCase):
    def test_retry_focus_and_regression_finish(self):
        source = "def double(value):\n    return value\n" + "# " + "x" * 5000 + "\n"
        probe = ("import unittest\nfrom numbers_demo import double\n"
                 "class Check(unittest.TestCase):\n    def test_two(self):\n        self.assertEqual(double(2), 4)\n")
        steps = [("read", {"path": "numbers_demo.py", "start": 1})] * 6 + [
            ("probe", {"content": probe}),
            ("replace", {"path": "numbers_demo.py", "old": "return value", "new": "return value * 2"}),
            ("done", {"summary": "Regression passed."}),
        ]
        payloads = []

        def respond(request, timeout):
            payloads.append(json.loads(request.data))
            if len(payloads) == 1:
                raise HTTPError(request.full_url, 503, "temporary", {}, None)
            index = len(payloads) - 2
            name, arguments = steps[index]
            call = {"id": str(index), "type": "function",
                    "function": {"name": name, "arguments": json.dumps(arguments)}}
            reply = {"choices": [{"message": {"role": "assistant", "tool_calls": [call]}}],
                     "usage": {"prompt_tokens": 23, "completion_tokens": 7, "total_tokens": 30}}
            return io.BytesIO(json.dumps(reply).encode())

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / "numbers_demo.py").write_text(source)
            subprocess.run(["git", "init", "-q", root], check=True)
            subprocess.run(["git", "-C", root, "add", "numbers_demo.py"], check=True)
            path = root / "run.jsonl"
            with path.open("w") as log, patch("urllib.request.urlopen", respond), patch("time.sleep"), patch("sys.stderr", new_callable=io.StringIO) as debug:
                run(root, "Fix double.", log, limit=len(steps), regression_first=True)
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            self.assertTrue(audit(path)["valid"])
            self.assertIn("focusing", debug.getvalue())
            self.assertIn("regression probe passed", debug.getvalue())
            self.assertEqual(rows[-1]["reason"], "done")
            self.assertEqual(rows[-1]["num_iterations"], len(steps))
            results = [row["result"] for row in rows if row["event"] == "tool_result"]
            self.assertEqual(len(results[0]), 4800)
            self.assertEqual(payloads[2]["messages"][-1]["content"], results[0])
            self.assertEqual(sum(row["event"] == "api_retry" for row in rows), 1)
            self.assertFalse(any(row.get("is_error") for row in rows))


if __name__ == "__main__":
    unittest.main()
