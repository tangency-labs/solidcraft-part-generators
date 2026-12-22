"""Offline sample-to-reader coverage; this does not execute Rhai."""
import csv
import json
from pathlib import Path
import re
import tomllib
import unittest

from vendors.misumi.scs.collar.src.catalog import (_rows, slit_samples, split_samples,
    counterbored_samples, through_samples, shoulder_samples)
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
        for code in (slit_samples() + split_samples() + counterbored_samples() +
                     [c for c in through_samples() if re.match('[A-Z]+', c)[0].endswith('M')] +
                     shoulder_samples()):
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

    def test_sample_limits_refusals_and_type_extremes(self):
        valid, refused = [], []
        for line in (ROOT / 'codes.txt').read_text().splitlines():
            code, _, reason = line.partition('#')
            code = code.strip()
            if not code:
                continue
            if code.startswith('!'):
                refused.append(code)
                self.assertTrue(reason.strip())
                with self.assertRaises(ValueError) as error:
                    parse(code[1:])
                self.assertEqual(str(error.exception), reason.strip())
            else:
                valid.append(code)
        self.assertLessEqual(len(valid), 219)      # 200 of the cover and every through mounting row
        self.assertLessEqual(len(refused), 60)
        self.assertEqual(len(valid), len(set(valid)))
        printed = (slit_samples() + split_samples() + counterbored_samples() +
                   [c for c in through_samples() if re.match('[A-Z]+', c)[0].endswith('M')] +
                   shoulder_samples())
        def widths(codes):
            result = {}
            for code in codes:
                part = parse(code)
                typ = re.match('[A-Z]+', code)[0]
                result.setdefault(typ, set()).add(float(part.spec.get('width', part.spec['B'])))
            return result
        all_widths, sampled = widths(printed), widths(valid)
        self.assertEqual(set(all_widths), set(sampled))
        for typ, values in all_widths.items():
            self.assertIn(min(values), sampled[typ])
            self.assertIn(max(values), sampled[typ])

    def test_discovery_prefixes_are_modeled_or_explicitly_refused_types(self):
        from runtime.fieldtemplate import Template, prefixes
        for path in (ROOT / 'parametric').glob('*/generator.toml'):
            manifest = tomllib.loads(path.read_text())
            with (path.parent / 'tables/sizes.csv').open(newline='') as stream:
                modeled = {typ for row in csv.DictReader(stream)
                           for typ in row['types'].split('|')}
            claimed = set()
            for item in manifest['template']:
                template = Template.parse(item['pattern'], parameters=manifest['parameters'])
                self.assertTrue(prefixes(template))
                claimed.update(prefixes(template))
            self.assertEqual(claimed, modeled)

    def test_tapped_mounting_refusals_name_m1(self):
        for typ in ('SCSW', 'PSCSW', 'SSCSW'):
            with self.assertRaisesRegex(ValueError, 'M1 tapped mounting threads'):
                parse(typ + '6-8')
