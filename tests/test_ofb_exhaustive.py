"""Exhaustive native reader mirror against independent printed ordering data."""
import csv
from pathlib import Path
import re
import tomllib
import unittest

from runtime import registry
from runtime.fieldtemplate import Template, prefixes


class ExhaustiveOrdering(unittest.TestCase):
    def test_lengths_settled_against_the_rendered_pages(self):
        from runtime.fieldtemplate import Refusal
        # p.442 prints 80 and 100 for size 100; 120 is that row's outer diameter.
        registry.find('MPBZ100-100').parse('MPBZ100-100')
        with self.assertRaises((Refusal, ValueError)):
            registry.find('MPBZ100-100').parse('MPBZ100-120')
        # The p.450 availability grid prints a dot for each of these.
        for code in ('SHTNZ8-25', 'SHTNZ25-60', 'SHTNZ30-70'):
            with self.subTest(code=code):
                registry.find('SHTNZ16-25').parse(code)

    def test_all_printed_codes_against_native_reader_tables(self):
        generator = registry.find('SHBZ10-12')
        ordering = generator.module('ordering')
        root = Path(__file__).resolve().parents[1] / 'vendors/misumi/ofb/oil-free-bushing'
        owners = {}
        designs = []
        for folder in sorted((root / 'parametric').iterdir()):
            data = tomllib.loads((folder / 'generator.toml').read_text())
            template = Template.parse(data['template'][0]['pattern'],
                choices={k: v['values'] for k, v in data['parameters'].items() if v['type'] == 'choice'},
                parameters=data['parameters'])
            self.assertTrue(prefixes(template))
            with (folder / 'tables/sizes.csv').open(newline='') as stream:
                rows = list(csv.DictReader(stream))
                designs.append((template, {row["key"]: row for row in rows}))
                for row in rows:
                    for length in row['lengths'].split('|'):
                        code = row['key'] + '-' + length
                        fields = template.match(code)
                        self.assertIsNotNone(fields, code)
                        self.assertEqual(fields['part_type'] + fields['size_code'], row['key'])
                        self.assertEqual(str(fields['length']), length)
                        self.assertNotIn(code, owners, code)
                        owners[code] = folder.name
                        self.assertEqual(ordering.catalogue(code)['length_mm'], length)
        self.assertEqual(len(owners), 779)
        self.assertEqual(set(owners), set(ordering.samples()))
        for code in ordering.samples():
            with self.subTest(code=code):
                routes = []
                for template, rows in designs:
                    fields = template.match(code)
                    if fields is None:
                        continue
                    row = rows.get(fields['part_type'] + fields['size_code'])
                    if row and str(fields['length']) in row['lengths'].split('|'):
                        routes.append(row)
                self.assertEqual(len(routes), 1)
                self.assertEqual(registry.find(code).id, generator.id)

    def test_registration_claims_only_modeled_types(self):
        generator = registry.find('SHBZ10-12')
        data = tomllib.loads((generator.dir / 'generator.toml').read_text())
        pattern = re.compile(data['declares']['matches'][0]['pattern'], re.I)
        types = set(data['inputs']['type']['choices'])
        self.assertEqual(types, set(generator.module('ordering').READERS))
        for kind in types:
            self.assertIsNotNone(pattern.fullmatch(kind + '10-20'))
        for kind in ('MPBR', 'MDZB', 'MFMSC', 'MPSZ', 'MUFA', 'E-SHBZ', 'C-MUBZ'):
            self.assertIsNone(pattern.fullmatch(kind + '10-20'))
        guarantees = ' '.join(data['guarantee']['not_guaranteed'])
        self.assertNotIn('require independent validation', guarantees)
        self.assertNotIn('remain outstanding', guarantees)
        self.assertIn('No mass or density is assumed.', guarantees)

    def test_ci_samples_cover_all_configurations_and_type_length_extremes(self):
        generator = registry.find('SHBZ10-12')
        all_codes = generator.module('ordering').samples()
        codes = [row.code for row in generator.codes() if row.valid]
        self.assertLessEqual(len(codes), 200)
        self.assertLessEqual(sum(not row.valid for row in generator.codes()), 60)
        self.assertEqual({c.rsplit('-', 1)[0] for c in codes},
                         {c.rsplit('-', 1)[0] for c in all_codes})
        for kind in generator.module('ordering').READERS:
            lengths = lambda values: [int(c.rsplit('-', 1)[1]) for c in values
                                      if re.match('[A-Z]+', c)[0] == kind]
            self.assertEqual((min(lengths(codes)), max(lengths(codes))),
                             (min(lengths(all_codes)), max(lengths(all_codes))))
