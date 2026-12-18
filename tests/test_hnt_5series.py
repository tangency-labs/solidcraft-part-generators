"""The 5 series (slot 6, 2020 extrusion) of HNTT and HNTA, and proof that the 6 and 8 series did not move."""
import importlib
import json
import unittest

from runtime.table import read_csv

n = importlib.import_module('vendors.misumi.hnt.nut.src.nut')
a = importlib.import_module('vendors.misumi.hnt.nut.src.hnta')
c = importlib.import_module('vendors.misumi.hnt.nut.src.check')
ac = importlib.import_module('vendors.misumi.hnt.nut.src.hnta_check')

PARAMETRIC = n.DATA.parent/'parametric'
KEYS = ('length', 'width', 'neck', 'thickness', 'shoulder')


class FiveSeries(unittest.TestCase):
    def test_pinned_printed_values(self):
        # HNTT: 2019 US p.2710 drawing (10, 10, 5.8, T 4.1, E 3.3). HNTA: p.2714 drawing (15, 8, 5.8, 3.2, 2.5).
        self.assertEqual([n.SIZES['5'][k] for k in KEYS], ['10', '10', '5.8', '4.1', '3.3'])
        self.assertEqual([a.SIZES['5'][k] for k in KEYS], ['15', '8', '5.8', '3.2', '2.5'])
        for table in (n.SIZES, a.SIZES):
            self.assertEqual(table['5']['threads'], '3|4|5')
            self.assertEqual(table['5']['series_profile'], '2020')

    def test_sold_threads(self):
        for code, size, m in [('HNTT5-3', '5', 3), ('HNTT5-4', '5', 4), ('PACK-HNTT5-5', '5', 5), ('HNTT5', '5', 5),
                              ('HNTTSS5-5', '5', 5), ('HNTTZ5-5', '5', 5)]:
            p = n.parse(code)
            self.assertEqual((p.size, p.m), (size, m))
        for code, m in [('HNTA5-3', 3), ('HNTA5-5', 5), ('PACK-HNTA5-4', 4), ('HNTAV5-5', 5), ('HNTASS5-5', 5),
                        ('HNTASN5-3', 3), ('PACK-HNTASN5-5', 5)]:
            self.assertEqual(n.parse(code).m, m)
        for code in ['HNTT5-6', 'HNTT5-2', 'PACK-HNTT5', 'HNTTSS5-3', 'HNTTZ5-4', 'HNTA5', 'HNTA5-6', 'HNTAV5-3',
                     'HNTASS5-4', 'PACK-HNTASN5']:
            with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                n.parse(code)
        for code in ['HNTTSN5-5', 'HNTTV5-5', 'HNTAJ5-5', 'HNTT7-7']:
            with self.assertRaises(ValueError):
                n.parse(code)

    def test_existing_codes_unchanged(self):
        """Pinned parse results and printed rows of the codes that were valid before the 5 series was added."""
        pinned = [('HNTT6-3', 'HNTT6', '6', 3), ('HNTT6', 'HNTT6', '6', 6), ('PACK-HNTT8-8', 'PACK-HNTT8', '8', 8),
                  ('HNTT8-4', 'HNTT8', '8', 4), ('HNTTSS6-6', 'HNTTSS6', '6', 6), ('HNTTZ8-8', 'HNTTZ8', '8', 8),
                  ('HNTA6-3', 'HNTA6', '6', 3), ('HNTA8-8', 'HNTA8', '8', 8), ('PACK-HNTA6-5', 'PACK-HNTA6', '6', 5),
                  ('HNTAV6-6', 'HNTAV6', '6', 6), ('HNTASN6-4', 'HNTASN6', '6', 4), ('PACK-HNTASN6-6', 'PACK-HNTASN6', '6', 6)]
        for code, typ, size, m in pinned:
            p = n.parse(code)
            self.assertEqual((p.code, p.part_type, p.size, p.m), (code, typ, size, m))
        self.assertEqual([n.SIZES['6'][k] for k in KEYS + ('series_profile', 'threads')],
                         ['14', '15', '7.8', '6.3', '5.5', '3030', '3|4|5|6'])
        self.assertEqual([n.SIZES['8'][k] for k in KEYS + ('series_profile', 'threads')],
                         ['17', '17', '9.8', '9', '6', '84040', '4|5|6|8'])
        self.assertEqual([a.SIZES['6'][k] for k in KEYS], ['17', '11.5', '7.8', '6.3', '5.5'])
        self.assertEqual([a.SIZES['8'][k] for k in KEYS], ['20', '14.5', '9.8', '6.5', '4.5'])
        outline = {r['key']: float(r['value']) for r in n.read(n.DATA/'outline.csv')}
        self.assertEqual(outline['6-bottom_half'], 4.350133)
        self.assertEqual(outline['8-crest_round'], 1.700163)
        outline = {r['key']: float(r['value']) for r in a.read(a.DATA/'hnta-outline.csv')}
        self.assertEqual(outline['6-crest_round'], 1.739185)
        self.assertEqual(outline['8-tip_round'], 0.19)

    def test_wrong_value_fails(self):
        """A measured 5-series dimension off by more than 0.005 mm must fail its row."""
        def rows_for(check, code, bbox_width, neck):
            p = n.parse(code)
            hi = [float(p.spec['length']), bbox_width / 2, float(p.spec['thickness'])]
            body = {'closed': True, 'bbox': {'min': [0, -bbox_width / 2, 0], 'max': hi}, 'volume_mm3': 1.0}
            shoulder = float(p.spec['shoulder'])
            result = check.evaluate(p, {'bodies': [body]}, [], [neck, shoulder])
            return {r[1]: r[0] for r in result.rows}
        for check, code, width, neck in [(c, 'HNTT5-5', 10, 5.8), (ac, 'HNTA5-5', 8, 5.8)]:
            good = rows_for(check, code, width, neck)
            self.assertTrue(good['width'] and good['neck'] and good['thickness'] and good['length'])
            bad = rows_for(check, code, width + .1, neck + .1)
            self.assertFalse(bad['width'])
            self.assertFalse(bad['neck'])

    def test_recipe_rows_equal_data(self):
        for design, module, table in [('hnt-nut', n, 'sizes.csv'), ('hnta-nut', a, 'hnta-sizes.csv')]:
            recipe = json.loads(next((PARAMETRIC/design).glob('*.recipe.json')).read_text())
            rows = {x['params']['name']: x['params']['values'] for x in recipe['commands']
                    if x['command'] == 'config.row'}
            self.assertEqual(sorted(rows), ['5', '6', '8'])
            outline = {r['name']: r['value'] for r in module.read(module.DATA/('outline.csv' if design == 'hnt-nut' else 'hnta-outline.csv'))
                       if r['size'] == '5'}
            row = module.SIZES['5']
            for k in KEYS:
                self.assertEqual(float(rows['5']['param:'+k]), float(row[k]), k)
            for k, v in outline.items():
                self.assertEqual(float(rows['5']['param:'+k]), float(v), k)
            self.assertEqual(rows['5']['param:thread_d'], '5')
            # The design's own tables carry the same rows as data/.
            design_sizes = {r['key']: r for r in read_csv(PARAMETRIC/design/'tables/sizes.csv')}
            self.assertEqual(design_sizes['5']['series_profile'], '2020')
            self.assertEqual({k: design_sizes['5'][k] for k in KEYS}, {k: row[k] for k in KEYS})

    def test_slot_clearance_and_derived_tip_fit(self):
        for module in (n, a):
            shared = module.series_values('5')
            self.assertEqual((shared['mouth'], shared['cavity'], shared['depth']), (6.0, 12.0, 6.0))
            spec = module.SIZES['5']
            self.assertLess(float(spec['neck']), shared['mouth'])
            self.assertLess(float(spec['width']), shared['cavity'])
            self.assertLessEqual(float(spec['thickness']), shared['depth'])


if __name__ == '__main__':
    unittest.main()
