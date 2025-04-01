"""Write the reproducible loop recording beside this file."""

import csv
import random
from math import cos, dist, pi, sin
from pathlib import Path

HERE = Path(__file__).parent
LAYOUT = {
    "A": (0, 0),
    "B": (0, 8),
    "C": (6, 9),
    "D": (12, 8),
    "E": (12, 0),
    "F": (5, 0),
}


def record():
    rng = random.Random(919)
    with (
        (HERE / "ranges.csv").open("w", newline="") as stream,
        (HERE / "reference.csv").open("w", newline="") as labels,
    ):
        readings = csv.writer(stream, lineterminator="\n")
        truth = csv.writer(labels, lineterminator="\n")
        readings.writerow(["tick", "beacon", "x", "y", "range", "sigma"])
        truth.writerow(["tick", "x", "y"])
        for tick in range(60):
            phase = tick * 2 * pi / 60
            xy = 6 + 4.4 * cos(phase), 4 + 2.7 * sin(phase) + 0.35 * sin(phase * 3)
            truth.writerow([tick, *[f"{v:.6f}" for v in xy]])
            for key, point in LAYOUT.items():
                if tick in (27, 28) and key not in "CD":
                    continue
                sigma = 0.06 if key in "CF" else 0.04
                bias = 0
                if 8 <= tick <= 17 and key == "B":
                    bias = 2.8
                if 40 <= tick <= 48 and key == "E":
                    bias = 3.5
                d = dist(xy, point) + bias + rng.gauss(0, sigma)
                readings.writerow([tick, key, *point, f"{d:.6f}", sigma])


if __name__ == "__main__":
    record()
