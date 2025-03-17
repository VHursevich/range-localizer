from math import fsum, hypot, isfinite


def locate(readings):
    rows = list(readings)
    if len(rows) < 3 or any(
        not all(map(isfinite, (x, y, r))) or r < 0 for x, y, r in rows
    ):
        raise ValueError("need three or more valid ranges")
    n = len(rows)
    mx = fsum(x for x, _, _ in rows) / n
    my = fsum(y for _, y, _ in rows) / n
    centered = [(x - mx, y - my, r) for x, y, r in rows]
    terms = [(x * x + y * y - r * r) / 2 for x, y, r in centered]
    mean = fsum(terms) / n
    xx = fsum(x * x for x, _, _ in centered)
    yy = fsum(y * y for _, y, _ in centered)
    xy = fsum(x * y for x, y, _ in centered)
    xb = fsum(x * (v - mean) for (x, y, r), v in zip(centered, terms))
    yb = fsum(y * (v - mean) for (x, y, r), v in zip(centered, terms))
    det = xx * yy - xy * xy
    if det <= 1e-12 * (xx + yy) ** 2:
        raise ValueError("degenerate beacon layout")
    x = mx + (xb * yy - yb * xy) / det
    y = my + (yb * xx - xb * xy) / det
    return (x, y), [hypot(x - a, y - b) - r for a, b, r in rows]
