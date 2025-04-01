"""Turn a sorted range log into per-tick positions and residual diagnostics."""

import argparse
import csv
import math
import re
import sys
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path

from robust import Estimate, Reading, fit


@dataclass(frozen=True)
class Fix:
    tick: int
    measurements: list[Reading]
    estimate: Estimate | None
    status: str


def rows(path, header):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != header.split(","):
            raise ValueError(f"{path.name} requires {header}")
        count = 0
        for row in reader:
            if len(row) != len(header.split(",")) or not re.fullmatch(
                r"[0-9]{1,12}", row[0]
            ):
                raise ValueError(
                    f"{path.name} line {reader.line_num} has a bad tick or column count"
                )
            count += 1
            yield int(row[0]), row[1:]
        if not count:
            raise ValueError(f"{path.name} contains no data")


def observations(path):
    known = {}
    previous = -1
    for tick, group in groupby(
        rows(path, "tick,beacon,x,y,range,sigma"), key=lambda row: row[0]
    ):
        if tick <= previous:
            raise ValueError("ticks must be sorted")
        previous = tick
        seen = set()
        readings = []
        for _, (name, *values) in group:
            if not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,15}", name) or name in seen:
                raise ValueError(
                    f"tick {tick} has an invalid or repeated beacon identifier"
                )
            seen.add(name)
            r = Reading(name, *map(float, values))
            if known.setdefault(name, (r.x, r.y)) != (r.x, r.y):
                raise ValueError(f"tick {tick} moves beacon {name}")
            r.validate()
            readings.append(r)
        if len(readings) > 16:
            raise ValueError("at most 16 readings per tick")
        try:
            yield Fix(tick, readings, fit(readings), "ok")
        except ValueError as err:
            yield Fix(tick, readings, None, str(err))


def load_reference(path):
    truth = {}
    for tick, (x, y) in rows(path, "tick,x,y"):
        point = float(x), float(y)
        if tick in truth or not all(math.isfinite(v) and abs(v) <= 1e9 for v in point):
            raise ValueError(f"bad reference at tick {tick}")
        truth[tick] = point
    return truth


def report(fixes, truth):
    valid = [f for f in fixes if f.estimate]
    print(f"{len(valid)}/{len(fixes)} ticks localized", file=sys.stderr)
    pairs = [(f.estimate, truth[f.tick]) for f in valid if f.tick in truth]
    if truth and not pairs:
        raise ValueError("no localized tick has a matching reference")
    if pairs:
        for method in ("baseline", "xy"):
            errors = [math.dist(getattr(f, method), p) for f, p in pairs]
            rmse = math.sqrt(sum(e * e for e in errors) / len(errors))
            name = "linear" if method == "baseline" else "robust"
            print(
                f"{name} RMSE {rmse:.4f} m over {len(errors)} matched ticks",
                file=sys.stderr,
            )


def positions(fixes, stream):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["tick", "status", "x", "y", "major", "minor", "deg", "suspects"])
    for f in fixes:
        est = f.estimate
        if not est:
            writer.writerow([f.tick, f.status, *([""] * 6)])
            continue
        coords = (*est.xy, est.major, est.minor, est.angle)
        writer.writerow(
            [f.tick, "ok", *[f"{v:.6f}" for v in coords], " ".join(est.suspects)]
        )


def residuals(fixes, stream):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["tick", "beacon", "residual_m", "residual_sigma", "suspect"])
    for f in fixes:
        if f.estimate:
            for r in f.measurements:
                diff = f.estimate.residuals[r.name]
                writer.writerow(
                    [
                        f.tick,
                        r.name,
                        f"{diff:.6f}",
                        f"{diff / r.sigma:.4f}",
                        int(r.name in f.estimate.suspects),
                    ]
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--reference", type=Path, help="independent tick,x,y labels")
    parser.add_argument(
        "--residuals", type=Path, help="write signed range errors as CSV"
    )
    parser.add_argument("--plot", type=Path, help="write trajectory comparison as SVG")
    args = parser.parse_args()
    try:
        paths = [
            p.resolve()
            for p in (args.log, args.reference, args.residuals, args.plot)
            if p
        ]
        if len(set(paths)) != len(paths):
            raise ValueError("use distinct input and output files")
        fixes = list(observations(args.log))
        truth = load_reference(args.reference) if args.reference else {}
        report(fixes, truth)
        if args.plot:
            from plot import render

            args.plot.write_text(render(fixes, truth), encoding="utf8")
        if args.residuals:
            with args.residuals.open("w", encoding="utf8", newline="") as stream:
                residuals(fixes, stream)
        positions(fixes, sys.stdout)
        return 0 if any(f.estimate for f in fixes) else 1
    except (OSError, ValueError, csv.Error) as err:
        parser.error(str(err))


if __name__ == "__main__":
    sys.exit(main())
