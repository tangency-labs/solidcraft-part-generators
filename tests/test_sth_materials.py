"""Catalog manufacturing requirements must never become geometry passes."""
import importlib
import unittest

SUPPORT = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.support')
CHECK = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.check')


class MaterialRequirements(unittest.TestCase):
    def test_every_type_and_size_reports_material_and_finish_gaps(self):
        families = (SUPPORT.AVAILABILITY, SUPPORT.THICK_AVAILABILITY,
                    SUPPORT.SQUARE_AVAILABILITY, SUPPORT.THICK_SQUARE_AVAILABILITY)
        for availability in families:
            for typ, sizes in availability.items():
                for size in sizes:
                    for suffix in ('', '-MB'):
                        if typ in (SUPPORT.THICK_TYPES | SUPPORT.THICK_SQUARE_TYPES) and size in ('10', '12', '13'):
                            continue
                        part = SUPPORT.parse(typ+size+suffix)
                        with self.subTest(code=part.code):
                            rows = {r[1]: r for r in CHECK.evaluate(part, {}, []).rows}
                            page = '296' if part.thick else '294'
                            material = ('304 stainless steel' if typ.startswith('SSTH') else
                                        '6061 aluminum alloy' if typ.startswith(('ATH', 'BTH')) else
                                        '5056 aluminum alloy' if typ.endswith(('NA', 'ND')) else
                                        '1018 carbon steel or equivalent')
                            surface = ('NONE' if typ.startswith('SSTH') else
                                       'Clear anodize' if typ.startswith('ATH') or typ.endswith('NA') else
                                       'Black anodize' if typ.startswith('BTH') or typ.endswith('ND') else
                                       'Black oxide' if 'B' in typ else
                                       'Electroless nickel plating')
                            for key, expected in (('material', material), ('surface', surface)):
                                row = rows['support '+key]
                                self.assertEqual(row[0], 'GAP')
                                self.assertEqual(row[2], expected)
                                self.assertEqual(row[3], '-')
                                self.assertEqual(row[5], 'S'+page+' p.'+page)
                                self.assertIn('DECLARED GAP', row[6])
                            if suffix:
                                black = surface in ('Black oxide', 'Black anodize')
                                for key, expected in (
                                        ('material', '4137 Alloy Steel' if black else 'Stainless Steel'),
                                        ('surface', 'Black Oxide' if black else 'Unspecified')):
                                    row = rows['MB supplied screw '+key]
                                    self.assertEqual(row[0], 'GAP')
                                    self.assertEqual(row[2], expected)
                                    self.assertEqual(row[5], 'S297 p.297' if part.thick else 'S295 p.295')
                            else:
                                self.assertNotIn('MB supplied screw material', rows)
