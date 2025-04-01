"""Draw the estimates and their error over time without plotting dependencies."""

from math import dist
from xml.etree import ElementTree as ET


def render(fixes, truth):
    svg = ET.Element(
        "svg",
        xmlns="http://www.w3.org/2000/svg",
        viewBox="0 0 920 520",
        width="920",
        height="520",
    )
    ET.SubElement(
        svg, "title"
    ).text = "Beacon localization survey, equal scales in metres"
    frame = ET.SubElement(
        svg,
        "g",
        {"font-family": "system-ui, sans-serif", "font-size": "14", "fill": "#292824"},
    )

    def tag(kind, **kwargs):
        return ET.SubElement(
            frame, kind, {k.replace("_", "-"): str(v) for k, v in kwargs.items()}
        )

    def text(x, y, label, **kwargs):
        tag("text", x=x, y=y, **kwargs).text = label

    tag("rect", width=920, height=520, fill="#fffefa")
    anchors = {m.name: (m.x, m.y) for f in fixes for m in f.measurements}
    series = [
        (
            "Linear",
            "#bf4a1f",
            [f.estimate.baseline if f.estimate else None for f in fixes],
        ),
        ("Robust", "#135f97", [f.estimate.xy if f.estimate else None for f in fixes]),
    ]
    if truth:
        series.insert(0, ("Reference", "#242b22", [truth.get(f.tick) for f in fixes]))
    points = [p for _, _, trace in series for p in trace if p] + list(anchors.values())
    x, y = zip(*points)
    cx, cy = (min(x) + max(x)) / 2, (min(y) + max(y)) / 2
    unit = min(480 / max(max(x) - min(x), 0.01), 340 / max(max(y) - min(y), 0.01))

    def xy(p):
        return round(290 + (p[0] - cx) * unit, 2), round(260 - (p[1] - cy) * unit, 2)

    def path(values, ink, project, **kwargs):
        d = []
        prev = None
        for fix, v in zip(fixes, values):
            if v is None:
                prev = None
                continue
            x, y = project(v)
            d.append(("L" if prev == fix.tick - 1 else "M") + f"{x},{y}")
            prev = fix.tick
            tag("circle", cx=x, cy=y, r=1.8, fill=ink)
        if d:
            tag(
                "path", d=" ".join(d), stroke=ink, stroke_width=2, fill="none", **kwargs
            )

    text(32, 40, "Estimated path", font_size=21, font_weight="bold")
    for idx, (name, ink, trace) in enumerate(series):
        text(238 + idx * 116, 40, name, fill=ink, font_weight="bold")
        path(trace, ink, xy, stroke_dasharray="4 4" if name == "Reference" else "none")
    for name, p in anchors.items():
        x, y = xy(p)
        tag("rect", x=x - 4, y=y - 4, width=8, height=8, fill="#292824")
        text(x, y - 11, name, text_anchor="middle", font_size=12)
    text(32, 488, f"Scale bar {480 / unit:.2f} m")
    tag("path", d="M50 455v5h480v-5", fill="none", stroke="#292824")

    start, end = fixes[0].tick, fixes[-1].tick

    def horizontal(t):
        return round(620 + 255 * (t - start) / max(end - start, 1), 2)

    text(
        600,
        40,
        "Position error (m)" if truth else "Major axis (m)",
        font_size=20,
        font_weight="bold",
    )
    curves = []
    if truth:
        for _, ink, trace in series[1:]:
            curves.append(
                (
                    ink,
                    [
                        (f.tick, dist(p, truth[f.tick]))
                        if p and f.tick in truth
                        else None
                        for f, p in zip(fixes, trace)
                    ],
                )
            )
    else:
        curves.append(
            (
                series[-1][1],
                [(f.tick, f.estimate.major) if f.estimate else None for f in fixes],
            )
        )
    peak = max([p[1] for _, trace in curves for p in trace if p] + [0.01])
    for y, k in [(245, 0), (166, 0.5), (87, 1)]:
        text(615, y + 5, f"{peak * k:.3g}", text_anchor="end", font_size=12)
        tag("path", d=f"M620 {y}h255", stroke="#dcd8ce")
    for ink, trace in curves:
        path(
            trace, ink, lambda p: (horizontal(p[0]), round(245 - 158 * p[1] / peak, 2))
        )

    text(600, 308, "Suspect ranges", font_size=20, font_weight="bold")
    bad = sorted({b for f in fixes if f.estimate for b in f.estimate.suspects})
    # Limit the legend for logs where anchors change frequently.
    labels = bad[:4] + (["others"] if len(bad) > 4 else []) + ["no fix"]
    for i, name in enumerate(labels):
        y = 338 + i * 21
        text(613, y + 4, name, text_anchor="end", font_size=11)
        tag("path", d=f"M620 {y}h255", stroke="#dcd8ce")
        for f in fixes:
            if f.estimate:
                names = {b if b in bad[:4] else "others" for b in f.estimate.suspects}
            else:
                names = {"no fix"}
            if name in names:
                tag("circle", cx=horizontal(f.tick), cy=y, r=2.2, fill="#292824")
    for y in [269, 480]:
        text(620, y, str(start))
        text(744, y, "tick", text_anchor="middle")
        if start != end:
            text(875, y, str(end), text_anchor="end")
    ET.indent(svg)
    return ET.tostring(svg, encoding="unicode") + "\n"
