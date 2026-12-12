"""US spring nut availability, separate geometry and shared slot source."""
import unittest
from vendors.misumi.hnt.nut.src import hntu, nut
from runtime.fieldtemplate import load

class SpringNuts(unittest.TestCase):
    def test_all_codes_and_unique_reader(self):
        readers = [load(p) for p in (hntu.DATA.parent/'parametric').iterdir() if p.is_dir()]
        for typ, row in hntu.TYPES.items():
            for m in row['threads'].split('|'):
                code = typ+'-'+m
                p = nut.parse(code)
                self.assertEqual(p.m, int(m))
                self.assertEqual(sum(bool(r.match(code)) for r in readers), 1)
                self.assertEqual(p.design_name, 'shntu8-nut' if row['size']=='s8' else 'hntu-nut')
    def test_no_defaults_and_unsold(self):
        for code in list(hntu.TYPES)+['PACK-HNTU8-3','SHNTU8-3','HNTUV6-3','PACK-HNTUV8-8']:
            with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                nut.parse(code)
    def test_slot_source_and_clearance(self):
        from vendors.misumi.hnt.nut.src.series import series_values
        for key, r in hntu.SIZES.items():
            slot = hntu.series_values(key)
            self.assertEqual(slot, series_values(r['series_profile']))
            self.assertLess(float(r['neck']), slot['mouth'])
            self.assertLess(float(r['width']), slot['cavity'])
    def test_no_fillet_pairs(self):
        import json
        for name in ('hntu-nut','shntu8-nut'):
            commands=json.loads((hntu.DATA.parent/'parametric'/name/(name+'.recipe.json')).read_text())['commands']
            self.assertFalse(any(c['command']=='sketch.fillet' for c in commands))
