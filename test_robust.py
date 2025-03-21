import random
import unittest
from math import cos, dist, hypot, pi, radians, sin

from robust import Reading, ellipse, fit, normal_system


def room(at, bias=0, origin=0):
    beacons = [(0, 0), (0, 7), (4, 9), (10, 7), (10, 0), (6, 0)]
    return [
        Reading(
            str(i),
            x + origin,
            y + origin,
            dist(at, (x, y)) + (bias if i == 0 else 0),
            0.05,
        )
        for i, (x, y) in enumerate(beacons)
    ]


class RobustTests(unittest.TestCase):
    def test_isolated_blunders(self):
        rng = random.Random(310)
        for _ in range(100):
            point = (rng.uniform(1, 9), rng.uniform(1, 6))
            rows = room(point, rng.uniform(2, 8))
            rng.shuffle(rows)
            out = fit(rows)
            self.assertLess(dist(out.xy, point), 0.025)
            self.assertEqual(out.suspects, ("0",))
            self.assertLess(dist(out.xy, point), dist(out.baseline, point))

    def test_restoring_a_large_origin(self):
        for point in [(0, 0), (3.1, 2.1), (8.2, 6)]:
            out = fit(room(point, origin=1e7))
            self.assertLess(dist(out.xy, tuple(q + 1e7 for q in point)), 1e-7)

    def test_missing_support(self):
        with self.assertRaisesRegex(ValueError, "agreeing"):
            fit(
                [
                    Reading(str(i), x, y, 1, 0.05)
                    for i, (x, y) in enumerate([(0, 0), (10, 0), (5, 5)])
                ]
            )
        rows = room((5, 5))
        with self.assertRaisesRegex(ValueError, "repeated"):
            fit(rows + [rows[0]])
        with self.assertRaisesRegex(ValueError, "invalid"):
            fit(rows + [Reading("a", 0, 1, 1, 0)])

    def test_local_ellipse(self):
        for point in [(2, 3), (6, 1), (4, 7)]:
            readings = room(point)
            major, minor, deg = ellipse(readings, point)
            xx, xy, yy, _, _ = normal_system(readings, point)
            self.assertGreaterEqual(major, minor)
            for radius, theta in [
                (major, radians(deg)),
                (minor, radians(deg) + pi / 2),
            ]:
                x, y = radius * cos(theta), radius * sin(theta)
                self.assertAlmostEqual(xx * x * x + 2 * xy * x * y + yy * y * y, 1)

    def test_weight_changes_position(self):
        readings = room((5, 5), 0.12)
        tight = fit(readings)
        readings[0] = Reading("0", 0, 0, hypot(5, 5) + 0.12, 0.5)
        loose = fit(readings)
        self.assertLess(dist(loose.xy, (5, 5)), dist(tight.xy, (5, 5)) / 20)
