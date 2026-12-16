"""Cached reads refresh after edits and never share mutable input tables."""
from pathlib import Path
import tempfile
import unittest
from runtime.filecache import read_toml
from runtime.table import read_csv
from runtime.fieldtemplate import load


class CachedFiles(unittest.TestCase):
    def test_tables_and_manifests_are_independent_and_refresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, text, read, expected in (
                ('a.csv', 'key,value\na,1\n', read_csv, [{'key': 'a', 'value': '1'}]),
                ('a.toml', 'values = [1]\n', read_toml, {'values': [1]}),
            ):
                path = root / name
                path.write_text(text)
                first = read(path)
                first.clear()
                self.assertEqual(read(path), expected)
                path.write_text(text.replace('1', '2'))
                self.assertNotEqual(read(path), expected)

    def test_templates_refresh_after_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'generator.toml'
            text = '[[template]]\npattern = "A{x: int 1..9}"\n'
            path.write_text(text)
            self.assertIsNotNone(load(tmp).match('A1'))
            path.write_text(text.replace('A', 'B'))
            self.assertIsNone(load(tmp).match('A1'))
            self.assertIsNotNone(load(tmp).match('B1'))
