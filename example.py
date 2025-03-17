from localize import locate

readings = [(0, 0, 5.02), (6, 0, 5.04), (6, 8, 4.91), (0, 8, 5.02)]
(x, y), residuals = locate(readings)
print(f"position ({x:.3f}, {y:.3f})")
for i, e in enumerate(residuals, 1):
    print(f"beacon {i}  {e:+.3f}")
