"""SolidCraft reads only plain table names in a generator package: letters, digits and underscores."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TableNames(unittest.TestCase):
    def test_every_table_has_a_plain_name(self):
        tables = sorted(ROOT.glob('vendors/*/*/*/parametric/*/tables/*.csv'))
        self.assertTrue(tables)
        self.assertEqual([str(t.relative_to(ROOT)) for t in tables if not re.fullmatch(r'[A-Za-z0-9_]+', t.stem)], [])
