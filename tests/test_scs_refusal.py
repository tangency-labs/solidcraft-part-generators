"""Economy namespace reaches its explicit refusal before US size parsing."""
import csv
from pathlib import Path
import tomllib
import unittest

from runtime.fieldtemplate import Template
from vendors.misumi.scs.collar.src.migration import MIGRATION, refusal

DESIGN = Path(__file__).resolve().parent.parent / 'vendors/misumi/scs/collar/parametric/scs-slit'


class EconomyRouting(unittest.TestCase):
    def test_all_migration_codes_reach_refusal_template(self):
        manifest = tomllib.loads((DESIGN / 'generator.toml').read_text())
        template = Template.parse(manifest['template'][0]['pattern'],
                                  parameters=manifest['parameters'])
        with (DESIGN / 'tables/migration.csv').open(newline='') as stream:
            equivalents = {r['key']: r['standard_code'] for r in csv.DictReader(stream)}
        for code, row in MIGRATION.items():
            with self.subTest(code=code):
                fields = template.match(code)
                self.assertIsNotNone(fields)
                self.assertEqual(fields['market'] + '-' + fields['economy_code'], code)
                self.assertEqual(equivalents[code], row['standard_code'] or 'NONE')
                self.assertIn('not sold on MISUMI US (2019 US catalogue)', refusal(code))
                if row['standard_code']:
                    self.assertIn('US standard code: ' + equivalents[code], refusal(code))
        self.assertIsNone(template.match('SCSAW6-8'))
        self.assertIsNotNone(template.match('E-UNKNOWN123'))
