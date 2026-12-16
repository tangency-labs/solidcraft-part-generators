"""Offline exterior and through-bore arithmetic for every configured size."""
import csv
import json
from pathlib import Path
import unittest
from qe_recipe import commands

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/qe/guideway'


class Exterior(unittest.TestCase):
    def test_profiles_and_through_bores(self):
        with (ROOT/'data/blocks.csv').open() as source:
            records = {r['key']: r for r in csv.DictReader(source)}
        for path in (ROOT/'parametric').glob('*/*.recipe.json'):
            self.assertLess(path.stat().st_size, 190000)
            cs = commands(path.read_text())
            profiles = [c for c in cs if c['command'] == 'sketch.create'
                        and c['params'].get('name', '').endswith(' exterior')]
            self.assertTrue(profiles)
            for c in cs:
                if c['command'] != 'config.row':
                    continue
                q = c['params']; row = records[q['name'].split(':')[0]]
                v = q['values']
                h, h1 = float(row['H']), float(row['H1'])
                self.assertEqual(float(v['param:block_width']), float(row['W']))
                self.assertEqual(float(v['param:assembly_height']), h)
                self.assertEqual(float(v['param:bottom_height']), h1)
                if row['key'].startswith('QEH'):
                    # QEH has no flange: the placeholder cut depth must not
                    # narrow its caps or steel into the clearance channel.
                    self.assertAlmostEqual(float(v['param:flange_under']), h-h1)
                    self.assertGreater(float(row['W'])/2-.2-2.5/32*(h-h1),
                                       float(row['WR'])/2+.3)

                if row['hole_depth'] == 'NONE':
                    # A continuous cylinder spans the entire original blank,
                    # hence also every remaining steel face after profiling.
                    self.assertLessEqual(h-float(v['param:mount_depth']), h1+.000001)
                    for bore in cs:
                        p = bore['params']
                        if bore['command'] == 'solid.cylinder' and 'Mount' in p.get('name', ''):
                            self.assertEqual(p['height'], 'mount_depth')
                            self.assertEqual(p['base'][2], 'assembly_height-mount_depth')
                else:
                    self.assertEqual(float(v['param:mount_depth']), float(row['hole_depth']))

    def test_measured_corner_and_flank_proportions(self):
        with (ROOT/'data/profile.csv').open() as source:
            points = list(csv.DictReader(source))
        cap = [r for r in points if r['outline'].startswith('QEW30CA-cap-')]
        # The full cap is about 60 wide inside the printed 90 mm flange.
        self.assertAlmostEqual(max(float(r['u']) for r in cap)
                               - min(float(r['u']) for r in cap), 60, delta=.7)
        flank = [r for r in points if r['outline'] == 'QEW30CA-steel-flank-l']
        dx = float(flank[1]['u'])-float(flank[2]['u'])
        dz = float(flank[1]['w'])-float(flank[2]['w'])
        self.assertAlmostEqual(dx/dz, 4.75/17.726, delta=.001)
        for path in (ROOT/'parametric').glob('*/*.recipe.json'):
            cs = json.loads(path.read_text())['commands']
            params = {c['params']['name']: c['params']['expression']
                      for c in cs if c['command'] == 'parameters.add'}
            self.assertEqual(params['cap_width'],
                             '(block_width-30/22*(assembly_height-bottom_height-flange_under))')
            self.assertEqual(params['exterior_corner'],
                             '3/32*(assembly_height-bottom_height)')
            self.assertEqual(params['exterior_inset'],
                             '(assembly_height-bottom_height-flange_under)*12.7/22')
