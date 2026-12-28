import unittest

from durations import parse_durations


class TestDurations(unittest.TestCase):
    def test_total(self):
        self.assertEqual(parse_durations("1h30m\n45m\n"), 8100)

    def test_seconds(self):
        self.assertEqual(parse_durations("2m\n"), 120)
