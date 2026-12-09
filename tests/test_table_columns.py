"""SolidCraft refuses a design table of more than 64 columns ("generator package: table `sections`: more than 64 columns"), and
it does so when it reads the package, before any code is parsed. Every table written under a generator's parametric/*/tables/
must stay within that cap."""
import csv
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
MAX_COLUMNS = 64


class TableColumns(unittest.TestCase):
    def test_no_table_exceeds_the_cap(self):
        files = sorted(ROOT.glob("vendors/*/*/*/parametric/*/tables/*.csv"))
        self.assertTrue(files, "no generated tables found")
        for f in files:
            with self.subTest(table=str(f.relative_to(ROOT))):
                with open(f, newline="") as fh:
                    n = len(next(csv.reader(fh)))
                self.assertLessEqual(n, MAX_COLUMNS, f"{f.name} has {n} columns; SolidCraft allows {MAX_COLUMNS}")


if __name__ == "__main__":
    unittest.main()
