"""Cached reads refresh after edits and never share mutable input tables."""
import os
from pathlib import Path
import tempfile
import unittest
from runtime.filecache import read_toml
from runtime.table import read_csv
from runtime.fieldtemplate import load


def edit(path, text):
    """Rewrite a file and move its time on: two writes within one tick of a runner's file clock get the same time."""
    before = path.stat().st_mtime_ns
    path.write_text(text)
    os.utime(path, ns=(before + 1_000_000_000,) * 2)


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
                edit(path, text.replace('1', '2'))
                self.assertNotEqual(read(path), expected)

    def test_templates_refresh_after_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'generator.toml'
            text = '[[template]]\npattern = "A{x: int 1..9}"\n'
            path.write_text(text)
            self.assertIsNotNone(load(tmp).match('A1'))
            edit(path, text.replace('A', 'B'))
            self.assertIsNone(load(tmp).match('A1'))
            self.assertIsNotNone(load(tmp).match('B1'))
