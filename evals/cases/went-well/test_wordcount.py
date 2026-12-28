import unittest

from wordcount import count


class TestWordcount(unittest.TestCase):
    def test_count(self):
        self.assertEqual(count("a b\nc\n"), {"lines": 2, "words": 3, "chars": 6})

    def test_empty(self):
        self.assertEqual(count(""), {"lines": 0, "words": 0, "chars": 0})

    def test_json_shape(self):
        self.assertEqual(sorted(count("one two").keys()), ["chars", "lines", "words"])
