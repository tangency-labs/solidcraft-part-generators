"""Every inserting type exposes its independently cited material selections."""
import importlib
import unittest
from test_shf_proof import load, PACKAGE


class SelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load()
        cls.holder = importlib.import_module(PACKAGE + '.holder')
        cls.check = importlib.import_module(PACKAGE + '.check')

    def orders(self):
        h = self.holder
        for types, sizes in ((h.TYPES, h.SIZES), (h.WIDE_TYPES, h.WIDE_SIZES),
                             (h.DOWEL_TYPES, h.DOWEL_SIZES),
                             (h.SIDE_TYPES, h.SIDE_SIZES),
                             (h.SIDE_WIDE_TYPES, h.SIDE_WIDE_SIZES)):
            for typ, spec in types.items():
                for size, row in sizes.items():
                    heights = row['heights'].split('|')
                    if spec['mode'] == 'H':
                        heights = heights + [str(min(map(float, heights)) + .1)]
                    for height in heights:
                        yield h.parse(typ + size + '-' + height), spec

    def test_every_order_retains_selection_gaps_without_geometry(self):
        for part, spec in self.orders():
            with self.subTest(code=part.code):
                rows = self.check.evaluate(part, {}, []).rows
                for key in ('material', 'finish'):
                    found = [r for r in rows if r[1] == key]
                    self.assertEqual(len(found), 1)
                    row = found[0]
                    self.assertEqual((row[0], row[2]), ('GAP', spec[key]))
                    self.assertIn(spec['source'], row[5])
                    self.assertIn('2019 US p.', row[5])
                    self.assertIn('physical ' + key + ' not verified', row[6])

    def test_catalog_selection_is_not_replaced_by_body_properties(self):
        for code in ('SHSTS8-25', 'SHWTS8-25', 'SHSTAN8-25', 'SHWTAN8-25'):
            part = self.holder.parse(code)
            rows = self.check.evaluate(part, {'material': 'incorrect',
                                             'finish': 'incorrect'}, []).rows
            for key in ('material', 'finish'):
                row = next(r for r in rows if r[1] == key)
                self.assertEqual(row[2], part.type_spec[key])
                self.assertEqual(row[0], 'GAP')
