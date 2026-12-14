"""Offline sample-to-reader coverage; this does not execute Rhai."""
import csv
import json
from pathlib import Path
import re
import tomllib
import unittest

from vendors.misumi.scs.collar.src.catalog import _rows
from vendors.misumi.scs.collar.src.collar import parse

ROOT = Path(__file__).resolve().parents[1] / 'vendors/misumi/scs/collar'


class ReaderCoverage(unittest.TestCase):
    def test_valid_samples_have_exactly_one_reader_row(self):
        packages = []
        for path in sorted((ROOT / 'parametric').iterdir()):
            manifest = tomllib.loads((path / 'generator.toml').read_text())
            pattern = next(t['pattern'] for t in manifest['template']
                           if t['pattern'].startswith('{part_type'))
            types = re.search(r'\{part_type: ([^}]+)\}', pattern)
            self.assertIsNotNone(types, path.name)
            with (path / 'tables/sizes.csv').open(newline='') as stream:
                sizes = {r['key']: r['types'].split('|') for r in csv.DictReader(stream)}
            commands = json.loads(next(path.glob('*.recipe.json')).read_text())['commands']
            rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
            packages.append((path.name, types[1].split('|'), sizes, rows, manifest['rows']))
        for code in (ROOT / 'codes.txt').read_text().splitlines():
            if not code or code.startswith(('!', '#')):
                continue
            with self.subTest(code=code):
                part = parse(code)
                typ, bore, suffix = re.fullmatch(r'([A-Z]+)([0-9]+)-([0-9]+)', code).groups()
                key = bore + '-' + suffix
                if part.family == 'shoulder':
                    key += '-long' if typ.endswith('LS') else '-short'
                accepted = []
                for name, types, sizes, rows, manifest_rows in packages:
                    if typ in types and typ in sizes.get(key, []):
                        self.assertIn(key, rows)
                        self.assertIn(key, manifest_rows)
                        accepted.append(name)
                self.assertEqual(len(accepted), 1, accepted)

    def test_parenthesized_sizes_are_explicitly_excluded(self):
        expected = {typ + r['D'] + '-' + r['B'] for r in _rows('slit-standard')
                    if any('/' in r[k] for k in ('D1', 'M', 'd', 'R', 'X', 'Y'))
                    for typ in r['types'].split('|') if typ}
        excluded = _rows('slit-not-modeled')
        self.assertEqual({r['code'] for r in excluded}, expected)
        self.assertEqual(len(excluded), len(expected))
        samples = set((ROOT / 'codes.txt').read_text().splitlines())
        for row in excluded:
            with self.subTest(code=row['code']):
                self.assertNotIn(row['code'], samples)
                self.assertEqual(row['source'], 'US332')
                with self.assertRaisesRegex(ValueError, 'parenthesized'):
                    parse(row['code'])
