"""Status and origin of the appearance diameters in the HIWIN QW section table.

Source: HIWIN Linear Guideway G99TE24-2410, printed pp.129-130. The angled
grease fitting and the side ports are simplified, and sizes 21, 27 and 35 share
end views, so only some diameters are measured on the drawing of their own size.
"""
import csv
import pathlib
import tomllib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / 'vendors/hiwin/qw/guideway'

EXPECTED = {
    'side_d': dict.fromkeys(('QWH17CA', 'QWH21CA', 'QWH27CA', 'QWH35CA',
                             'QWW17CC', 'QWW21CC', 'QWW27CC', 'QWW35CC'), 'approximate'),
    'nipple_d': {'QWH17CA': 'measured', 'QWW17CC': 'measured',
                 **dict.fromkeys(('QWH21CA', 'QWH27CA', 'QWH35CA',
                                  'QWW21CC', 'QWW27CC', 'QWW35CC'), 'approximate')},
    'drill_d': {'QWH17CA': 'measured', 'QWH21CA': 'measured', 'QWH27CA': 'measured',
                'QWH35CA': 'derived', 'QWW17CC': 'measured', 'QWW21CC': 'derived',
                'QWW27CC': 'derived', 'QWW35CC': 'measured'},
}


class SectionStatus(unittest.TestCase):
    def test_table_and_sources_state_how_each_diameter_was_found(self):
        with open(ROOT / 'data/sections.csv', newline='', encoding='utf-8') as handle:
            table = {(r['key'], r['name']): r for r in csv.DictReader(handle)}
        with open(ROOT / 'sources.toml', 'rb') as handle:
            rows = {r['item']: r for r in tomllib.load(handle)['dimension']}
        for name, models in EXPECTED.items():
            for model, status in models.items():
                with self.subTest(model=model, name=name):
                    self.assertEqual(table[model, name]['status'], status)
                    row = rows['%s block %s' % (model, name)]
                    self.assertEqual(row['status'], status)
                    self.assertEqual(float(row['value']), float(table[model, name]['value']))


if __name__ == '__main__':
    unittest.main()
