import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from survey import observations


class SurveyTests(unittest.TestCase):
    def test_comparison(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            args = [
                sys.executable,
                "survey.py",
                "samples/ranges.csv",
                "--plot",
                out / "map.svg",
                "--residuals",
                out / "errors.csv",
            ]
            first = subprocess.run(args, capture_output=True, text=True, check=True)
            ET.parse(out / "map.svg")
            second = subprocess.run(
                args + ["--reference", "samples/reference.csv"],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(first.stdout, second.stdout)
            self.assertIn("linear RMSE 0.9078", second.stderr)
            self.assertIn("robust RMSE 0.0366", second.stderr)
            self.assertEqual(
                (out / "map.svg").read_text(), Path("samples/loop.svg").read_text()
            )
            rows = list(csv.DictReader(first.stdout.splitlines()))
            self.assertEqual([r["tick"] for r in rows if not r["x"]], ["27", "28"])
            with (out / "errors.csv").open() as stream:
                flagged = [
                    (int(r["tick"]), r["beacon"])
                    for r in csv.DictReader(stream)
                    if r["suspect"] == "1"
                ]
            self.assertEqual(
                flagged,
                [(i, "B") for i in range(8, 18)] + [(i, "E") for i in range(40, 49)],
            )

    def test_bad_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "log.csv"
            for extra in [
                "1,B,0,1,1,1",
                "2,A,0,1,1,1",
                "2,B,0,1,nan,1",
                "3,A,2,2,1,1",
                "3,-x,0,1,1,1",
            ]:
                with self.subTest(extra=extra):
                    path.write_text(
                        "tick,beacon,x,y,range,sigma\n2,A,0,1,1,1\n" + extra + "\n"
                    )
                    with self.assertRaises(ValueError):
                        list(observations(path))

    def test_without_enough_measurements(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "log.csv"
            path.write_text("tick,beacon,x,y,range,sigma\n2,A,0,1,1,1\n")
            run = subprocess.run(
                [sys.executable, "survey.py", path],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(run.returncode, 1)
            self.assertIn("0/1 ticks localized", run.stderr)
            self.assertIn("need 3 to 16 beacons", run.stdout)
