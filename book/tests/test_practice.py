"""Verify the learner workflow using only files shipped in the offline edition."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile


class OfflinePracticeTests(unittest.TestCase):
    def test_course_from_fresh_archive(self):
        book = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            archive = root / "book.zip"
            subprocess.run([sys.executable, str(book / "package.py"), str(archive)], check=True)
            with ZipFile(archive) as package:
                package.extractall(root)

            def cli(*args, expected_status=0):
                result = subprocess.run(
                    [sys.executable, "book/practice/run.py", *args],
                    cwd=root,
                    check=False,
                    capture_output=True,
                    encoding="utf-8",
                    env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                )
                self.assertEqual(result.returncode, expected_status, result.stdout + result.stderr)
                return result.stdout

            self.assertIn("0/24", cli("report"))
            for chapter in range(1, 25):
                with self.subTest(chapter=chapter):
                    number = f"{chapter:02}"
                    self.assertTrue(cli("hint", number).startswith(f"{chapter}."))
                    cli("start", number)
                    cli("check", number, expected_status=1)
                    source = root / f"my-course/ch{number}.py"
                    note = source.with_suffix(".md")
                    solution = cli("example", number)
                    source.write_text(solution, encoding="utf-8")
                    note.write_text(f"我的第 {chapter} 章结论", encoding="utf-8")
                    cli("start", number)
                    self.assertEqual(source.read_text(encoding="utf-8"), solution)
                    cli("check", number)

            self.assertIn("24/24", cli("report"))
            report = (root / "my-course/作品集.md").read_text(encoding="utf-8")
            self.assertIn("我的第 1 章结论", report)
            self.assertIn("我的第 24 章结论", report)
            # Recreate the tool tree and both rehearsal frames with the learner's own ch03.py.
            trace = "coursework/assignments/01-mads-lens/results/nested-live-turn1.jsonl"
            observe = [sys.executable, "book/chapter-01/workshop/observe.py", "--reference",
                       "--tree", "my-course/ch03.py", "--log", trace]
            for line, expected in [
                (3, ["Agent · 尚无回执", "Read · 尚无回执"]),
                (4, ["Agent · 尚无回执", "Read · 完成"]),
                (6, ["Agent · 完成", "Read · 完成"]),
            ]:
                out = root / f"my-course/line-{line}.html"
                subprocess.run([*observe, "--through", str(line), "--output", str(out)],
                               cwd=root, capture_output=True, check=True)
                html = out.read_text(encoding="utf-8")
                for phrase in [*expected, "节选 · 整轮状态未知", '<div class="children">']:
                    self.assertIn(phrase, html)
                self.assertEqual("JADE-2525F1" in html, line >= 4)
                self.assertEqual("[Subagent hand-back]" in html, line >= 6)
            # One accidentally hard-coded answer passes baseline but fails the changed condition.
            (root / "my-course/ch08.py").write_text(
                "def build(data):\n    return False\n", encoding="utf-8"
            )
            self.assertIn("23/24", cli("report"))
            failure = cli("check", "08", expected_status=1)
            self.assertIn("待修改", failure)
            self.assertIn(cli("hint", "08").strip(), failure)


if __name__ == "__main__":
    unittest.main()
