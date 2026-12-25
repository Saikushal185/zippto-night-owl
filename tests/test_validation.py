"""Guard the independent checks against omitted rows, swapped labels and rounding drift."""
import unittest
from analysis.validation import verify_results, jackknife


class ReleaseChecks(unittest.TestCase):
    def test_comparator(self):
        row = [("Night", 10, 1234.001)]
        verify_results(row, [("Night", 10, 1234.0010001)], "round-off")
        for invalid in [[], [("Day", 10, 1234.001)], [("Night", 11, 1234.001)],
                        [("Night", 10, 1234.011)], [("Night", 10, None)]]:
            with self.assertRaises(ValueError):
                verify_results(row, invalid, "altered result")

    def test_deleting_customers_preserves_zeroes(self):
        mean, variance = jackknife([(0,1),(1,1),(2,1)])
        self.assertAlmostEqual(mean,1)
        self.assertAlmostEqual(variance,1/3)
        # Delete one customer from [20/2, 40/1, 0/0]. Remaining AOVs are 40, 10 and 20.
        ratio, variance = jackknife([(20,2),(40,1),(0,0)])
        self.assertEqual(ratio,20)
        self.assertAlmostEqual(variance,2800/9)
