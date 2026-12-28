import unittest

from utils import price_label, slugify


class UtilsTest(unittest.TestCase):
    def test_price_label(self):
        self.assertEqual(price_label("12,50"), "\u20ac 12,50")

    def test_slugify(self):
        self.assertEqual(slugify("Hello World"), "hello-world")


if __name__ == "__main__":
    unittest.main()
