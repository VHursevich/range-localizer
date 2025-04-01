# When one beacon lies

A cart follows a loop between six beacons. A wall adds 2.8 m to the range from B for ten ticks, then a different obstruction adds 3.5 m to E. A linear position fix cuts across the loop twice. The signed range errors give away which beacon changed.

![Two spikes in linear position error coincide with the biased range windows. Both methods have a gap when only two beacons report.](samples/loop.svg)

## Reproduce the plot

Python 3.10+ and the standard library are enough.

```sh
python3 survey.py samples/ranges.csv --reference samples/reference.csv \
    --residuals errors.csv --plot comparison.svg > positions.csv
python3 -m unittest -v
```

On this [synthetic recording](samples/generate.py) the linear solver has **0.9078 m** position RMSE. The robust solver has **0.0366 m** on the same 58 ticks. Both tracks omit ticks 27 and 28, when only two ranges are available. Reference coordinates are read after fitting. A test checks that removing the reference leaves positions byte-for-byte unchanged.

The simulator models independent range noise and two isolated bias windows. These numbers say little about correlated errors, clock drift or a different room. To change the experiment, edit the layout, noise or obstructions in the generator and run `python3 samples/generate.py`.

## Bring a recording

Use one row per measurement. Sort by nonnegative integer tick, group simultaneous measurements together and use metres throughout.

```csv
tick,beacon,x,y,range,sigma
0,NW,0,8,5.02,0.04
0,NE,6,8,5.04,0.04
0,SE,6,0,4.91,0.06
0,SW,0,0,5.02,0.06
```

Each beacon has a fixed position, a name of up to 16 letters, digits, hyphens or underscores starting with a letter, and a positive range standard deviation. Use at most 16 distinct beacons per tick. The optional reference is a separate `tick,x,y` file. Omit it to plot the major axis length instead of measured position error.

- The main CSV includes an explicit status for failed ticks. The program exits 1 if there are no fixes and 2 for invalid input.
- Residuals are predicted distance minus measured distance. A large negative residual suggests that the reported distance was too long.
- The major and minor lengths are reciprocal square roots of local information eigenvalues, in metres. The major direction is in degrees counterclockwise from positive x. These describe local sensitivity, with no calibrated coverage guarantee.

## How a fix is made

1. [The linear solver](localize.py) centers the beacon coordinates and subtracts the mean squared-range equation. Run `python3 example.py` for one fix and its signed residuals.
2. [The robust solver](robust.py) also solves every noncollinear triple. It ranks the starting points using the sum of `log(1 + (residual / (2.5 × sigma))²)` across **all** observations.
3. The four best seeds undergo damped Gauss–Newton refinement with Cauchy weights. Each accepted update must decrease the objective. Readings outside three standard deviations are flagged. At least three agreeing, noncollinear beacons must remain.

The objective is nonconvex. A wrong but consistent cluster can win. Every tick is solved independently, so a failed fix leaves a visible gap. Enumerating all triples and scoring each over all ranges costs O(n⁴), which is why the input size is bounded.
