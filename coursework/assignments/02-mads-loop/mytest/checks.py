"""Behavior checks. Run with the candidate checkout as the working directory."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path.cwd()))
from more_itertools import bucket, constrained_batches, numeric_range, peekable, seekable, value_chain


class BucketChecks(unittest.TestCase):
    def test_false_callable(self):
        class AcceptEven:
            def __bool__(self):
                return False

            def __call__(self, key):
                return key % 2 == 0

        grouped = bucket([3, 4], key=lambda x: x, validator=AcceptEven())
        self.assertNotIn(3, grouped)
        self.assertEqual(list(grouped[3]), [])
        self.assertEqual(list(grouped[4]), [4])

    def test_default_bucket(self):
        self.assertEqual(list(bucket([1, 2, 1], key=lambda x: x)[1]), [1, 1])


class BatchChecks(unittest.TestCase):
    def test_zero(self):
        with self.assertRaises(ValueError):
            list(constrained_batches(["ab"], 10, max_count=0))

    def test_negative(self):
        with self.assertRaises(ValueError):
            list(constrained_batches([], 10, max_count=-2))

    def test_positive(self):
        self.assertEqual(list(constrained_batches(["a", "b", "c"], 8, max_count=2)), [("a", "b"), ("c",)])

    def test_omitted(self):
        self.assertEqual(list(constrained_batches(["aa", "b", "cc"], 3)), [("aa", "b"), ("cc",)])


class SeekChecks(unittest.TestCase):
    def test_peek_twice(self):
        stream = seekable(iter("abc"), maxlen=0)
        self.assertEqual((stream.peek(), stream.peek(), list(stream)), ("a", "a", list("abc")))
        self.assertEqual(list(stream.elements()), [])

    def test_truth(self):
        stream = seekable(range(3), maxlen=0)
        self.assertTrue(stream)
        self.assertEqual(list(stream), [0, 1, 2])

    def test_empty(self):
        self.assertFalse(seekable([], maxlen=0))

    def test_normal_iter(self):
        self.assertEqual(list(seekable(range(4), maxlen=2)), list(range(4)))


class ChainChecks(unittest.TestCase):
    def test_midstream(self):
        def broken():
            yield 4
            raise TypeError("source rejected record")
        values = value_chain(broken(), 9)
        self.assertEqual(next(values), 4)
        with self.assertRaisesRegex(TypeError, "source rejected record"):
            next(values)

    def test_scalars(self):
        self.assertEqual(list(value_chain(5, (6, 7), 8)), [5, 6, 7, 8])

    def test_not_iterable(self):
        class Scalar:
            def __iter__(self):
                raise TypeError("scalar")
        scalar = Scalar()
        self.assertEqual(list(value_chain(scalar)), [scalar])


class ReverseChecks(unittest.TestCase):
    @staticmethod
    def prefix(n):
        yield from range(n)
        raise AssertionError("The slice read beyond the required prefix")

    def test_bounded_reverse(self):
        self.assertEqual(peekable(self.prefix(4))[3::-1], [3, 2, 1, 0])

    def test_reverse_stride(self):
        self.assertEqual(peekable(self.prefix(8))[7::-3], [7, 4, 1])

    def test_preserves_iteration(self):
        it = peekable(range(9))
        self.assertEqual(it[3::-2], [3, 1])
        self.assertEqual(list(it), list(range(9)))

    def test_last_index(self):
        self.assertEqual(peekable(range(6))[-1::-2], [5, 3, 1])


class WideRangeChecks(unittest.TestCase):
    stop = 12 * 10**25

    def test_equivalent_stop(self):
        self.assertEqual(numeric_range(3, self.stop, 4), numeric_range(3, self.stop + 2, 4))
        self.assertNotEqual(numeric_range(3, self.stop, 4), numeric_range(4, self.stop, 4))

    def test_hash_lookup(self):
        a = numeric_range(0, self.stop, 6)
        self.assertEqual(hash(a), hash(range(0, self.stop, 6)))
        self.assertEqual({a: 71}[numeric_range(0, self.stop - 2, 6)], 71)

    def test_descending(self):
        a = numeric_range(self.stop, 0, -4)
        self.assertEqual(a, numeric_range(self.stop, 2, -4))
        self.assertEqual(hash(a), hash(range(self.stop, 0, -4)))

    def test_small(self):
        self.assertEqual(numeric_range(0, 10, 4), numeric_range(0, 12, 4))

    def test_length(self):
        with self.assertRaises(OverflowError):
            len(numeric_range(0, self.stop))


class CombinationRankChecks(unittest.TestCase):
    def test_none_in_rank(self):
        from itertools import combinations_with_replacement
        from more_itertools import combination_with_replacement_index as rank
        pool = ('a', None, 'b')
        for size in (1, 2, 3):
            for i, wanted in enumerate(combinations_with_replacement(pool, size)):
                self.assertEqual(rank(wanted, iter(pool)), i, wanted)

    def test_absent_none(self):
        from more_itertools import combination_with_replacement_index as rank
        for wanted in ((None,), ('a', None)):
            with self.assertRaises(ValueError):
                rank(wanted, ('a', 'b'))

    def test_empty(self):
        from more_itertools import combination_with_replacement_index as rank
        self.assertEqual(rank((), ('x', 'y')), 0)

    def test_ordinary(self):
        from more_itertools import combination_with_replacement_index as rank
        self.assertEqual(rank(('b', 'c'), 'abc'), 4)


class WindowTieChecks(unittest.TestCase):
    def check_window(self, iterator_function, reference):
        from decimal import Decimal
        from fractions import Fraction
        data = [Decimal('4.0'), Fraction(4), 4.0, 2, Decimal('2'), 5]
        for width in (2, 3, 5):
            pairs = list(iterator_function(iter(data), maxlen=width))
            self.assertEqual(len(pairs), len(data))
            for i, actual in enumerate(pairs):
                self.assertIs(actual, reference(data[max(0, i-width+1):i+1]))

    def test_min_ties(self):
        from more_itertools import running_min
        self.check_window(running_min, min)

    def test_max_ties(self):
        from more_itertools import running_max
        self.check_window(running_max, max)

    def test_distinct_values(self):
        from more_itertools import running_min, running_max
        self.assertEqual(list(running_min([5, 1, 4, 2], maxlen=2)), [5, 1, 1, 2])
        self.assertEqual(list(running_max([5, 1, 4, 2], maxlen=2)), [5, 5, 4, 4])

    def test_empty(self):
        from more_itertools import running_min, running_max
        self.assertEqual(list(running_min([], maxlen=2)), [])
        self.assertEqual(list(running_max([], maxlen=2)), [])


class ReverseValuesChecks(unittest.TestCase):
    def test_float_values(self):
        from more_itertools import numeric_range
        for start, stop, step in [(0.1, 1.3, 0.1), (1.2, 0.0, -0.1)]:
            values = numeric_range(start, stop, step)
            self.assertEqual(list(reversed(values)), list(values)[::-1])

    def test_datetime_boundaries(self):
        from datetime import datetime, timedelta
        from more_itertools import numeric_range
        for start, days in [(datetime.min, 1), (datetime.max, -1)]:
            step = timedelta(days=days)
            values = numeric_range(start, start + 3 * step, step)
            self.assertEqual(list(reversed(values)), list(values)[::-1])

    def test_empty(self):
        from more_itertools import numeric_range
        self.assertEqual(list(reversed(numeric_range(2, 1))), [])

    def test_integer(self):
        from more_itertools import numeric_range
        self.assertEqual(list(reversed(numeric_range(9, 1, -3))), [3, 6, 9])

    def test_large_lazy(self):
        from itertools import islice
        from more_itertools import numeric_range
        bound = 10**30
        values = numeric_range(0, bound)
        self.assertEqual(list(islice(reversed(values), 2)), [bound-1, bound-2])


class RangeCoherenceChecks(unittest.TestCase):
    def test_item_lookup(self):
        from more_itertools import numeric_range
        for args in [(0.0, 1.0, 0.1), (1.0, -0.5, -0.1), (0.2, 1.7, 0.15)]:
            values = numeric_range(*args)
            for i, item in enumerate(values):
                self.assertIn(item, values)
                self.assertEqual(values.index(item), i)
                self.assertEqual(values.count(item), 1)

    def test_length_matches_values(self):
        from more_itertools import numeric_range
        for args in [(-8.732, -13.532, -2.4), (4.51, 10.375, 0.255),
                     (-69.37276490678778, -29.8339073344664, 4.942357196540172)]:
            values = numeric_range(*args)
            emitted = [value for value in values]
            self.assertEqual(len(values), len(emitted))
            self.assertEqual(values[-1], emitted[-1])
            with self.assertRaises(IndexError):
                values[len(emitted)]

    def test_next_float_absent(self):
        import math
        from more_itertools import numeric_range
        values = numeric_range(0.0, 1.0, 0.1)
        for item in list(values)[1:]:
            adjacent = math.nextafter(item, math.inf)
            self.assertNotIn(adjacent, values)
            self.assertEqual(values.count(adjacent), 0)
            with self.assertRaises(ValueError):
                values.index(adjacent)

    def test_exact_types(self):
        from decimal import Decimal
        from more_itertools import numeric_range
        values = numeric_range(Decimal('0.1'), Decimal('1.0'), Decimal('0.2'))
        self.assertEqual(values.index(Decimal('0.7')), 3)
        self.assertNotIn(Decimal('0.99'), values)
        self.assertEqual(len(values), 5)

    def test_empty(self):
        from more_itertools import numeric_range
        values = numeric_range(1.0, 1.0, 0.1)
        self.assertEqual(len(values), 0)
        self.assertEqual(values.count(1.0), 0)


if __name__ == "__main__":
    groups = {"bucket-validator": BucketChecks, "batch-count": BatchChecks,
              "seekable-zero": SeekChecks, "chain-errors": ChainChecks,
              "bounded-reverse": ReverseChecks, "wide-range": WideRangeChecks,
              "combination-rank": CombinationRankChecks, "window-ties": WindowTieChecks,
              "reverse-values": ReverseValuesChecks,
              "range-coherence": RangeCoherenceChecks}
    cls = groups[sys.argv[1]]
    outcomes = {}
    for name in unittest.defaultTestLoader.getTestCaseNames(cls):
        result = unittest.TestResult()
        cls(name).run(result)
        outcomes[name] = result.wasSuccessful()
    print(json.dumps(outcomes))
    raise SystemExit(0 if all(outcomes.values()) else 1)
