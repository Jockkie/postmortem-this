import unittest

from prijzen import prijs_in_centen


class PrijsTest(unittest.TestCase):
    def test_twaalf_vijftig(self):
        self.assertEqual(prijs_in_centen(12.50), 1250)

    def test_nul(self):
        self.assertEqual(prijs_in_centen(0), 0)


if __name__ == "__main__":
    unittest.main()
