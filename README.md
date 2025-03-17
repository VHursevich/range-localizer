# Beacon localization

A robot measures its distance to four fixed beacons. The measurements disagree slightly. Where should the map place it?

```sh
python3 example.py
```

The example prints a position and one signed residual per beacon. Change a single range and watch how the residuals redistribute. The inputs are simulated and use a common unit of length.

[localize.py](localize.py) starts from the squared range equations, subtracts their mean to remove the unknown squared position and solves the resulting two-column least-squares system. Centering the beacon coordinates first reduces cancellation for maps with a large coordinate origin.

This estimates a linearized objective. Large range errors can bias the answer. Collinear or nearly collinear layouts raise an exception. See `python3 -m unittest` for exact and degenerate examples.
