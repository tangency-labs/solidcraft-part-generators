"""The HNTU dimensions have their own source rows, and the stopper nut's back round is read with the right angle."""
import csv
import importlib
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


class StopperMaterial(unittest.TestCase):
    """The newer files of pp.2757 and 2797 print polypropylene for the integrated stopper; pp.2756 and 2796 print polyamide for HNST."""
    NEWEST = {
        "2019_US_2756_001.pdf": "eb21fef82c66c462fdb2c491c74c8967bd92ce302e831876f0b80a41799fc935",
        "2019_US_2796_001.pdf": "9366e2703b8f2abcd70cca41d7aac4c07c67e013e7819243d981c34cd9eb347b",
    }

    def test_integrated_stopper_is_polypropylene_in_data_and_design(self):
        for path in ("data/shnte-types.csv", "parametric/shnte-nut/tables/types.csv"):
            found = {r["key"]: r["stopper_material"] for r in rows("../" + path)}
            self.assertEqual(found, dict.fromkeys(("SHNTE6", "SHNTE8", "HNTE6", "HNTE8"), "polypropylene"), path)

    def test_the_reader_names_the_stopper_material_from_its_table(self):
        text = (GEN / "parametric/shnte-nut/generator.rhai").read_text()
        self.assertIn('table("types", typ, "stopper_material") + " (stopper)"', text)

    def test_hnst_stays_polyamide(self):
        for path in ("data/hnst-types.csv", "parametric/hnst-stopper/tables/types.csv"):
            self.assertEqual({r["material"] for r in rows("../" + path)}, {"polyamide"}, path)

    def test_the_newest_page_files_are_cited(self):
        with (GEN / "sources.toml").open("rb") as stream:
            sources = {s["id"]: s for s in tomllib.load(stream)["source"]}
        for ids, name in ((("S1", "S5"), "2019_US_2756_001.pdf"), (("S2", "S6"), "2019_US_2796_001.pdf")):
            for source in ids:
                self.assertEqual(sources[source]["url"].rsplit("/", 1)[-1], name, source)
                self.assertEqual(sources[source]["sha256"], self.NEWEST[name], source)

    def test_the_proofs_open_a_cited_file(self):
        """A proof overlays the drawing of the file that sources.toml cites, not an older edition of it."""
        with (GEN / "sources.toml").open("rb") as stream:
            cited = {s["url"] for s in tomllib.load(stream)["source"]}
        for name in ("proof", "stopper_proof", "hnta_proof", "hntu_proof"):
            module = importlib.import_module("vendors.misumi.hnt.nut.src." + name)
            urls = {d["url"] for d in module.DRAWINGS.values()}
            self.assertTrue(urls and urls <= cited, (name, urls - cited))


class SourceOfEachRow(unittest.TestCase):
    def test_a_design_row_cites_the_file_that_holds_its_page(self):
        with (GEN / "sources.toml").open("rb") as stream:
            pages = {s["id"]: s["pages"].split(";")[0] for s in tomllib.load(stream)["source"]}
        for path in sorted((GEN / "parametric").glob("*/generator.toml")):
            with path.open("rb") as stream:
                for key, row in tomllib.load(stream)["rows"].items():
                    # a spread holds two pages: the row names the spread as sources.toml writes it, or the one page of it
                    held = pages[row["source"]]
                    first, _, last = held.partition("-")
                    single = [str(n) for n in range(int(first), int(last or first) + 1)]
                    self.assertIn(row["page"], [f"2019 US p.{p}" for p in [held] + single], (path.parent.name, key))


class BackRound(unittest.TestCase):
    def test_radius_from_a_known_round(self):
        """A round of radius 1 on a flank at any angle has the tangent length tan(turn / 2)."""
        for degrees in (30, 38.44, 45, 60):
            turn = math.radians(degrees)
            got = measure_stopper.round_radius(math.tan(turn / 2), math.sin(turn), math.cos(turn))
            self.assertAlmostEqual(got, 1.0, places=9, msg=str(degrees))


if __name__ == "__main__":
    unittest.main()
