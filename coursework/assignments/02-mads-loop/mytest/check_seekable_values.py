"""Additional public-API checks for the zero-capacity exercise. Run in a disposable case checkout."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path.cwd()))
from more_itertools import seekable


class ValueChecks(unittest.TestCase):
    def test_none_is_a_valid_item(self):
        stream = seekable([None, "next"], maxlen=0)
        self.assertIsNone(stream.peek())
        self.assertIsNone(stream.peek())
        self.assertEqual(list(stream), [None, "next"])

    def test_lookahead_after_seek(self):
        stream = seekable("abc", maxlen=2)
        self.assertEqual([next(stream), next(stream)], ["a", "b"])
        stream.seek(0)
        self.assertEqual(stream.peek(), "a")
        self.assertEqual(list(stream), ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
