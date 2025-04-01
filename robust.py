"""Small-sample robust multilateration in the original range domain."""

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import combinations
from math import atan2, degrees, hypot, isfinite, log1p, sqrt

from localize import locate

SCALE = 2.5


@dataclass(frozen=True)
class Reading:
    name: str
    x: float
    y: float
    distance: float
    sigma: float

    def validate(self):
        if not all(map(isfinite, (*self.triple(), self.sigma))) or not (
            max(abs(self.x), abs(self.y)) <= 1e9
            and 0 <= self.distance <= 1e6
            and 1e-6 <= self.sigma <= 1e6
        ):
            raise ValueError("invalid or out-of-bounds reading")

    def residual(self, at):
        return hypot(at[0] - self.x, at[1] - self.y) - self.distance

    def triple(self):
        return self.x, self.y, self.distance


@dataclass(frozen=True)
class Estimate:
    xy: tuple[float, float]
    baseline: tuple[float, float]
    # Axes of the local inverse information matrix, expressed as lengths.
    major: float
    minor: float
    angle: float
    residuals: dict[str, float]
    suspects: tuple[str, ...]


def loss(readings, at):
    return sum(log1p((r.residual(at) / (r.sigma * SCALE)) ** 2) for r in readings)


def normal_system(readings, at):
    """Assemble J'WJ and -J'Wr. W accounts for both precision and Cauchy loss."""
    xx = xy = yy = bx = by = 0.0
    for r in readings:
        dx, dy = at[0] - r.x, at[1] - r.y
        d = hypot(dx, dy)
        if d == 0:
            continue  # Range gradient undefined at the beacon.
        u, v = dx / d, dy / d
        residual = d - r.distance
        weight = 1 / (r.sigma**2 + (residual / SCALE) ** 2)
        xx += weight * u * u
        xy += weight * u * v
        yy += weight * v * v
        bx -= weight * u * residual
        by -= weight * v * residual
    return xx, xy, yy, bx, by


def refine(readings, start):
    at = start
    cost = loss(readings, at)
    # Back off on high curvature, remove damping again after accepted steps.
    damping = 1e-4
    for _ in range(60):
        xx, xy, yy, bx, by = normal_system(readings, at)
        ridge = (xx + yy) * damping
        a, b = xx + ridge, yy + ridge
        det = a * b - xy * xy
        if det <= 0:
            break
        dx, dy = (b * bx - xy * by) / det, (a * by - xy * bx) / det
        proposed = at[0] + dx, at[1] + dy
        candidate = loss(readings, proposed)
        if candidate < cost:
            at = proposed
            damping = max(1e-10, damping / 4)
            if cost - candidate <= 1e-12 * (1 + cost):
                break
            cost = candidate
        else:
            damping *= 8
            if damping > 1e10:
                break
    return at


def ellipse(readings, at):
    xx, xy, yy, _, _ = normal_system(readings, at)
    largest = (xx + yy + hypot(xx - yy, 2 * xy)) / 2
    if largest == 0:
        raise ValueError("no local range gradients")
    smallest = (xx * yy - xy * xy) / largest
    if smallest < largest * 1e-10:
        raise ValueError("poor geometry at solution")
    # Direction of the smallest information eigenvalue, modulo 180 degrees.
    angle = (90 + degrees(atan2(2 * xy, xx - yy)) / 2) % 180
    return 1 / sqrt(smallest), 1 / sqrt(largest), angle


def fit(rows: Iterable[Reading]) -> Estimate:
    readings = sorted(rows, key=lambda r: r.name)
    if not 3 <= len(readings) <= 16:
        raise ValueError("need 3 to 16 beacons")
    if len({r.name for r in readings}) < len(readings):
        raise ValueError("repeated beacon")
    for r in readings:
        r.validate()

    baseline, _ = locate(r.triple() for r in readings)
    # The loss is non-convex. Triples offer inexpensive seeds even if one
    # large bias has dragged the full linear estimate across the room.
    seeds = {baseline}
    for group in combinations(readings, 3):
        try:
            seed, _ = locate(r.triple() for r in group)
            seeds.add(seed)
        except ValueError:
            continue  # Some subsets may be collinear.
    ranked = sorted(seeds, key=lambda p: (loss(readings, p), p))
    candidates = [refine(readings, p) for p in ranked[:4]]
    best = min(candidates, key=lambda p: loss(readings, p))
    residuals = {r.name: r.residual(best) for r in readings}
    kept = [r for r in readings if abs(residuals[r.name]) <= 3 * r.sigma]
    suspects = tuple(r.name for r in readings if r not in kept)
    if len(kept) < 3:
        raise ValueError("fewer than three agreeing ranges")
    # A rejected measurement must not be the only way to disambiguate a line.
    locate(r.triple() for r in kept)
    return Estimate(best, baseline, *ellipse(kept, best), residuals, suspects)
