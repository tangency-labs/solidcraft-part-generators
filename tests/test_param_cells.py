"""SolidCraft refuses a generator package whose table has a cell over 512 characters."""
import csv
import glob
import os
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


if __name__ == "__main__":
    unittest.main()
