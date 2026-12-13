"""Check native template routing without executing SolidCraft or importing PDF tools."""
import csv
from pathlib import Path
import tomllib
import unittest

from runtime.fieldtemplate import Template

ROOT = Path(__file__).resolve().parents[1] / 'vendors/misumi/ofb/oil-free-bushing'


class ReaderTemplates(unittest.TestCase):
    def designs(self):
        for folder in sorted((ROOT / 'parametric').iterdir()):
            metadata = tomllib.loads((folder / 'generator.toml').read_text())
            template = Template.parse(metadata['template'][0]['pattern'],
                                      choices={k: v['values'] for k, v in metadata['parameters'].items()
                                               if v['type'] == 'choice'},
                                      parameters=metadata['parameters'])
            with (folder / 'tables/sizes.csv').open(newline='') as stream:
                rows = {row['key']: row for row in csv.DictReader(stream)}
            yield folder, template, rows

    def test_every_economy_sample_reaches_availability_guard(self):
        with (ROOT / 'data/refusals.csv').open(newline='') as stream:
            codes = [row['code'] for row in csv.DictReader(stream)]
        for folder, template, _ in self.designs():
            script = (folder / 'generator.rhai').read_text()
            self.assertLess(script.index('not sold on MISUMI US (2019 US catalogue)'),
                            script.index('table("sizes"'))
            for code in codes:
                with self.subTest(design=folder.name, code=code):
                    fields = template.match(code)
                    self.assertIsNotNone(fields)
                    self.assertTrue(fields['part_type'].startswith(('E-', 'C-')))
                    self.assertEqual(fields['part_type'] + fields['size_code'] + '-' +
                                     str(fields['length']), code)

    def test_all_build_codes_have_exactly_one_table_owner(self):
        designs = list(self.designs())
        for line in (ROOT / 'codes.txt').read_text().splitlines():
            code = line.strip()
            if not code or code.startswith(('#', '!')):
                continue
            owners = []
            for folder, template, rows in designs:
                fields = template.match(code)
                if fields is None:
                    continue
                key = fields['part_type'] + fields['size_code']
                row = rows.get(key)
                if row and str(fields['length']) in row['lengths'].split('|'):
                    owners.append(folder.name)
            with self.subTest(code=code):
                self.assertEqual(len(owners), 1, owners)

    def test_known_unsupported_types_reach_explicit_refusal(self):
        types = ('MPBR', 'MPBRU', 'MPBP', 'MPBPU', 'MPFZ', 'MPFZU',
                 'MPIZ', 'MPITZ', 'MPCZ', 'MPCTZ', 'MPWZ', 'MPWTZ',
                 'SHTZ', 'SHTNZ', 'MPNT', 'MPNTW', 'MPGZ', 'MPSZ', 'MPKZ', 'MPTP', 'MPTNP', 'MPTSZ', 'MPTNZ',
                 'MDZB', 'MDZF', 'MDZW', 'BFLB', 'MDRA', 'MDRAW')
        for folder, template, _ in self.designs():
            for kind in types:
                with self.subTest(design=folder.name, kind=kind):
                    fields = template.match(kind + '10-20')
                    self.assertIsNotNone(fields)
                    self.assertEqual(fields['part_type'], kind)
            script = (folder / 'generator.rhai').read_text()
            self.assertLess(script.index('valid type, not modeled'),
                            script.index('table("sizes"'))
