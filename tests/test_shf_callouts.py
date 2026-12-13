"""Manufacturing requirements stay visible without claiming CAD verifies them."""
import importlib.util
import unittest
from test_shf import GEN, holder


class ManufacturingCalloutTests(unittest.TestCase):
    def test_every_topology_declares_printed_manufacturing_gaps(self):
        spec = importlib.util.spec_from_file_location('shf_callout_check', GEN/'src/check.py')
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        for types, sizes in ((holder.TYPES, holder.SIZES),
                             (holder.WIDE_TYPES, holder.WIDE_SIZES),
                             (holder.DOWEL_TYPES, holder.DOWEL_SIZES)):
            for typ in types:
                for size, data in sizes.items():
                    part = holder.parse(f"{typ}{size}-{data['heights'].split('|')[0]}")
                    rows = checker.evaluate(part, {'bodies': []}, []).rows
                    by_name = {row[1]: row for row in rows}
                    expected = {
                        'shaft fit': 'H7; may become H8 after slit machining',
                        'shaft center height tolerance': '+/-0.02 mm',
                        'shaft parallelism to A': '0.02 mm',
                        'end face perpendicularity to A': '0.05/100 mm',
                        'surface roughness': '1.6 / 6.3 / 25',
                    }
                    if typ.endswith('K'):
                        expected['dowel fit'] = 'H7'
                    with self.subTest(code=part.code):
                        for name, value in expected.items():
                            row = by_name[name]
                            self.assertEqual(row[0], 'GAP')
                            self.assertEqual(row[2], value)
                            self.assertIn('S307', row[5])
                            self.assertIn('DECLARED GAP:', row[6])
                        # Manufacturing omissions must never hide failed geometry.
                        self.assertIs(by_name['one closed support'][0], False)
                        self.assertEqual('dowel fit' in by_name, typ.endswith('K'))
