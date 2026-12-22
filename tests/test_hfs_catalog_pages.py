"""The HFS extrusion's shared values and not-sold rows cite the page and the feature that the catalog prints."""
import csv
import tomllib
import unittest
from pathlib import Path

GEN = Path(__file__).resolve().parents[1] / "vendors/misumi/hfs/extrusion"


def rows(name):
    with (GEN / "data" / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


class CatalogPages(unittest.TestCase):
    def setUp(self):
        self.common = {r["name"]: r for r in rows("series-common.csv")}
        with (GEN / "sources.toml").open("rb") as stream:
            doc = tomllib.load(stream)
        self.sources = {s["id"]: s for s in doc["source"]}
        self.dims = {str(r["id"]): r for r in doc["dimension"]}

    def test_sizes_not_sold_cite_the_page_that_lists_the_size(self):
        """2019 US: 3030 on p.2723, 3060 on p.2725, 3090 and 30120 on p.2728, 606030 on p.2730."""
        page = {"3030": ("S38", 2723), "3060": ("S39", 2725), "3090": ("S41", 2728), "30120": ("S41", 2728), "606030": ("S42", 2730)}
        seen = set()
        for r in rows("not_sold.csv"):
            if not r["type"].startswith("EFS"):
                continue
            sid, p = page[r["size"]]
            self.assertEqual(r["source"], sid, r["key"])
            self.assertIn(f"p.{p} ", r["page"], r["key"])
            self.assertIn(str(p), self.sources[sid]["pages"], r["key"])
            seen.add(r["size"])
        self.assertEqual(seen, set(page))

    def test_measured_values_are_not_called_printed(self):
        """The 1.5 on p.530 is the rib between two slots, and the R0.3 on p.756 is the inside corner of the L."""
        self.assertEqual(self.common["web"]["status"], "measured")
        self.assertEqual(self.dims["3005"]["status"], "measured")
        self.assertEqual((self.common["tip_r"]["source"], self.common["tip_r"]["status"]), ("S1", "measured"))
        self.assertEqual(self.dims["13"]["source"], ["S1"])

    def test_printed_walls_are_labelled(self):
        """p.633 prints 3, p.635 and p.637 print 2.5, p.636 prints 5; p.576 and p.577 print the web 2."""
        for name, value in (("narrow_skin8", 3.0), ("wide_skin8", 2.5), ("central_skin8", 5.0), ("web6", 2.0)):
            self.assertEqual((float(self.common[name]["value"]), self.common[name]["status"]), (value, "labelled"), name)

    def test_hfsr5_2020_tapping_is_known(self):
        """2014 p.757 prints M4 Depth 12 for the HFSR5 2020."""
        for key in ("6106", "6110"):
            self.assertRegex((self.dims[key]["value"] + self.dims[key]["note"]).lower(), "m4,? depth 12")


if __name__ == "__main__":
    unittest.main()
