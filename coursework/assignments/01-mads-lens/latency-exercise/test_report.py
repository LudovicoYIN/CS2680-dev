import json
from pathlib import Path
import unittest

from report import median_seconds


class MedianTests(unittest.TestCase):
    def test_odd(self):
        self.assertEqual(median_seconds([7, 3, 1]), 3)

    def test_even(self):
        self.assertEqual(median_seconds([2, 4, 16, 8]), 6)

    def test_empty(self):
        with self.assertRaises(ValueError):
            median_seconds([])

    def test_3090_cached_requests(self):
        samples = json.loads(Path(__file__).with_name("timings.json").read_text())
        self.assertEqual(round(median_seconds(samples["cache_on"]), 3), 0.491)
