"""The HNTU dimensions have their own source rows, and the stopper nut's back round is read with the right angle."""
import csv
import math
import tomllib
import unittest
from pathlib import Path

from vendors.misumi.hnt.nut.src import measure_stopper

GEN = Path(__file__).resolve().parents[1] / "vendors/misumi/hnt/nut"


def rows(name):
    with (GEN / "data" / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


class SpringNutRows(unittest.TestCase):
    def setUp(self):
        with (GEN / "sources.toml").open("rb") as stream:
            self.doc = tomllib.load(stream)
        self.dims = {r["item"]: r for r in self.doc["dimension"]}

    def test_no_dimension_hides_under_another_key(self):
        self.assertNotIn("dimensions", self.doc)

    def test_every_spring_nut_value_has_a_row(self):
        for r in rows("hntu-sizes.csv"):
            name = {"6": "HNTU6", "8": "HNTU8", "s8": "SHNTU8"}[r["key"]]
            for col in ("length", "width", "neck", "thickness", "shoulder", "hole_x"):
                item = self.dims.get(f"{name} {col}") or self.dims[f"HNTU8 {col}"]
                self.assertEqual(float(r[col]), float(item["value"]), (name, col))
                self.assertEqual(item["source"], [r["source"]])
        for r in rows("hntu-outline.csv"):
            item = self.dims[f"HNTU{r['size']} {r['name']}"]
            self.assertEqual((float(r["value"]), r["status"], [r["source"]]), (float(item["value"]), item["status"], item["source"]))


class BackRound(unittest.TestCase):
    def test_radius_from_a_known_round(self):
        """A round of radius 1 on a flank at any angle has the tangent length tan(turn / 2)."""
        for degrees in (30, 38.44, 45, 60):
            turn = math.radians(degrees)
            got = measure_stopper.round_radius(math.tan(turn / 2), math.sin(turn), math.cos(turn))
            self.assertAlmostEqual(got, 1.0, places=9, msg=str(degrees))


if __name__ == "__main__":
    unittest.main()
