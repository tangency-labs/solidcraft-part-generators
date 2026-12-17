"""Evaluate clearance expressions independently for every printed rail size."""
import json
import math
import re
from pathlib import Path
import unittest
from vendors.hiwin.qe.guideway.src.proof import BLOCKS, measured_rail_points

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/qe/guideway'


class Channel(unittest.TestCase):
    def test_selectors_are_plain_numbers(self):
        # SolidCraft refused the old interpolation weights: rail_width is a
        # length, so their product came out in length^4.
        for path in (ROOT/'parametric').glob('*/*.recipe.json'):
            for c in json.loads(path.read_text())['commands']:
                p = c['params']
                if c['command'] == 'parameters.add' and re.fullmatch(r'cw\d+', p['name']):
                    float(p['expression'])

    def test_every_size_clearance_roof_and_mounting_separation(self):
        for path in (ROOT/'parametric').glob('*/*.recipe.json'):
            self.assertLess(path.stat().st_size, 190000)
            commands = json.loads(path.read_text())['commands']
            for model, row in BLOCKS.items():
                values = dict(rail_width=float(row['WR']), rail_height=float(row['HR']), sqrt=math.sqrt)
                # The size selectors come from the base configuration row of
                # this rail width, as SolidCraft applies them.
                base = next(c['params']['values'] for c in commands if c['command'] == 'config.row'
                            and float(c['params']['values'].get('param:rail_width', 'nan')) == float(row['WR']))
                for k in range(5):
                    values[f'cw{k}'] = float(base[f'param:cw{k}'])
                self.assertEqual(sum(values[f'cw{k}'] for k in range(5)), 1)
                sketch = next(c['params']['points'] for c in commands if c['command']=='sketch.line' and 'cw0' in c['params']['points'][0][0])
                # Offsets carry (1 mm); values here are plain millimeters.
                sketch = [[e.replace('(1 mm)', '1') for e in point] for point in sketch]
                points = [(-eval(x, {'__builtins__': {}}, values),eval(z, {'__builtins__': {}}, values)) for x,z in sketch]
                rail = measured_rail_points(model)
                for i, (a,b) in enumerate(zip(rail,rail[1:]+rail[:1])):
                    x,z = points[i]; dx,dz=b[0]-a[0],b[1]-a[1]
                    distance = ((x-a[0])*(-dz)+(z-a[1])*dx)/math.hypot(dx,dz)
                    self.assertAlmostEqual(distance,-.3,delta=.001)
                self.assertAlmostEqual(max(z for x,z in points),float(row['HR'])+.3,delta=.001)
                self.assertGreater(float(row['H'])-float(row['H1'])-float(row['HR'])-.3,0)
                # Conservative horizontal bound protects both blind and through bores.
                self.assertGreater(float(row['B'])/2-float(row['hole_d'])/2,max(abs(x) for x,z in points))
