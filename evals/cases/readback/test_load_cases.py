import unittest

from load_cases import load


class TestLoadCases(unittest.TestCase):
    def test_load(self):
        self.assertEqual(load(), [{"id": 1}, {"id": 2}])
