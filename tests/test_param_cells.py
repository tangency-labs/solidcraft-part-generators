"""Limits SolidCraft puts on a generator package: no table cell over 512 characters, and every row status one it knows."""
import csv
import glob
import os
import tomllib
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ParamCells(unittest.TestCase):
    def test_no_table_cell_is_over_512_characters(self):
        long = []
        for f in glob.glob(os.path.join(ROOT, "vendors", "**", "parametric", "*", "tables", "*.csv"), recursive=True):
            with open(f, newline="", encoding="utf-8") as fh:
                for i, row in enumerate(csv.reader(fh)):
                    long += [(os.path.relpath(f, ROOT), i, j, len(c)) for j, c in enumerate(row) if len(c) > 512]
        self.assertEqual(long, [])

    def test_every_design_row_status_is_one_solidcraft_accepts(self):
        bad = []
        for f in glob.glob(os.path.join(ROOT, "vendors", "**", "parametric", "*", "generator.toml"), recursive=True):
            with open(f, "rb") as fh:
                rows = tomllib.load(fh).get("rows", {})
            bad += [(os.path.relpath(f, ROOT), k, v.get("status")) for k, v in rows.items()
                    if v.get("status") not in ("verified", "needs_review", "not_modelled")]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
