from localize import locate
from math import hypot
import unittest


class Beacons(unittest.TestCase):
    def test_translated(self):
        for off in [0, 10000000]:
            p, errors = locate(
                [
                    (off + x, off + y, hypot(x - 2, y - 3))
                    for x, y in [(0, 0), (8, 1), (3, 7), (4, 2)]
                ]
            )
            self.assertAlmostEqual(p[0], off + 2)
            self.assertAlmostEqual(p[1], off + 3)
            self.assertLess(max(map(abs, errors)), 1e-7)

    def test_line(self):
        self.assertRaises(ValueError, locate, [(0, 1, 1), (0, 2, 1), (0, 3, 1)])
