"""Keep the full-length land of version 0.1.1 failing and forward the recipe controls."""
import csv
import json
from pathlib import Path
import re
import unittest

from test_hiwin_rg_land import evaluate
from vendors.hiwin.rg.guideway.src.check import flange_depth, pocket_roof_depth

ROOT = Path(__file__).resolve().parents[1]
DESIGNS = ROOT/'vendors/hiwin/rg/guideway/parametric'


class InsertionLand(unittest.TestCase):
    def test_real_rgw25cc_land_is_no_pocket(self):
        faces = json.loads((ROOT/'tests/fixtures/rgw25cc_flange_faces.json').read_text())['faces']
        box = {'min': [-32.25, -35, 5.5], 'max': [32.25, 35, 36]}
        for side in (-1, 1):
            self.assertIsNone(flange_depth(box, faces, side))
            for x in (-22.5, 22.5):
                bore = dict(origin=[x, side*28.5, 36], axis=[0, 0, 1], radius=4)
                self.assertIsNone(pocket_roof_depth(box, faces, bore))
                roof = dict(plane_normal=[0, 0, -1], centroid=[x, side*30, 26])
                self.assertAlmostEqual(pocket_roof_depth(box, [roof], bore), 10)
                self.assertIsNone(pocket_roof_depth(box, [roof, roof], bore))

    def test_inserted_parameters_match_configuration_land(self):
        for path in DESIGNS.glob('*/generator.rhai'):
            recipe = json.loads(path.with_name(path.parent.name+'.recipe.json').read_text())['commands']
            defaults = {}
            for c in recipe:
                if c['command'] == 'parameters.add':
                    p = c['params']
                    defaults[p['name']] = evaluate(p['expression'], defaults)
            if 'flange_in' not in defaults:
                continue
            reader = path.read_text()
            loop = re.search(r'for name in \[(.*?)\] \{\s*let value = table\("dimensions",key,name\);', reader, re.S)
            self.assertIsNotNone(loop, path)
            forwarded = re.findall(r'"([a-z_0-9]+)"', loop[1])
            with (path.parent/'tables/dimensions.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(set(forwarded), set(rows[0])-{'key'}, path)
            for row in rows:
                values = dict(defaults)
                values.update({k: float(row[k]) for k in forwarded})
                h, h1, t1 = (values[k] for k in ('block_height', 'block_bottom', 'thread_depth'))
                if not values['flange_in']:
                    self.assertEqual((values['underside_pad'], values['pocket_roof']), (1, h1-1))
                    continue
                self.assertEqual(values['underside_pad'], 0)
                self.assertAlmostEqual(values['flange_in'], values['block_width']/8)
                self.assertAlmostEqual(values['pocket_roof'], h-t1, msg=str((path, row['key'])))
                # The slope meets the full width at H1 + W/8: no flat land beside it.
                for i, command in enumerate(recipe):
                    if (command['command'] == 'sketch.create'
                            and 'flange underside drawn slope' in command['params']['name']):
                        points = [[evaluate(q, values) for q in point] for point in recipe[i+1]['params']['points']]
                        (y0, z0), _, (y1, z1) = points
                        self.assertAlmostEqual(abs(y1-y0), z1-z0)
                        self.assertAlmostEqual(z0+values['block_width']/2-abs(y0), h1+values['flange_in'])
