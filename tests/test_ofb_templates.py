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

    def test_outer_end_radius_only_where_the_page_prints_one(self):
        # p.443 prints R0.2-0.3 for MPBZU; the SHFZ (p.449) and MPGZ (p.446) drawings print no outer end radius.
        with (ROOT / 'data/end-profile-values.csv').open(newline='') as stream:
            values = {row['key']: row['end_outer_r'] for row in csv.DictReader(stream)}
        for key, value in values.items():
            with self.subTest(key=key):
                if key.startswith(('SHFZ', 'MPGZ')):
                    self.assertEqual(value, '')
                else:
                    self.assertEqual(value, '0.25' if key.startswith('MPBZU') else '0')

    def test_choices_cover_only_design_table_types(self):
        import re
        for folder, template, rows in self.designs():
            metadata = tomllib.loads((folder / 'generator.toml').read_text())
            types = metadata['parameters']['part_type']['values']
            with self.subTest(design=folder.name):
                self.assertEqual(set(types),
                                 {re.match('[A-Z]+', key)[0] for key in rows})
                self.assertEqual(len(types), len(set(types)))
                script = (folder / 'generator.rhai').read_text()
                for obsolete in ('unmodeled', 'not sold on MISUMI US',
                                 'valid type, not modeled', 'E-', 'C-'):
                    self.assertNotIn(obsolete, script)

    def test_economy_codes_match_no_template(self):
        with (ROOT / 'data/refusals.csv').open(newline='') as stream:
            codes = [row['code'] for row in csv.DictReader(stream)]
        for folder, template, _ in self.designs():
            for code in codes:
                with self.subTest(design=folder.name, code=code):
                    self.assertIsNone(template.match(code))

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

    def test_all_refused_codes_have_no_table_owner(self):
        designs = list(self.designs())
        for line in (ROOT / 'codes.txt').read_text().splitlines():
            if not line.startswith('!'):
                continue
            code = line[1:].split('#', 1)[0].strip()
            owners = []
            for folder, template, rows in designs:
                fields = template.match(code)
                if fields is None:
                    continue
                row = rows.get(fields['part_type'] + fields['size_code'])
                if row and str(fields['length']) in row['lengths'].split('|'):
                    owners.append(folder.name)
            with self.subTest(code=code):
                self.assertEqual(owners, [])
