"""Keep the real missing land failing and forward its recipe controls."""
import csv
import json
from pathlib import Path
import re
import unittest

from test_hiwin_rg_land import evaluate
from vendors.hiwin.rg.guideway.src.check import flange_underside

ROOT = Path(__file__).resolve().parents[1]
DESIGNS = ROOT/'vendors/hiwin/rg/guideway/parametric'


class InsertionLand(unittest.TestCase):
    def test_real_rgw25cc_wrong_land(self):
        faces = json.loads((ROOT/'tests/fixtures/rgw25cc_flange_faces.json').read_text())['faces']
        box = {'min': [-32.25, -35, 5.5], 'max': [32.25, 35, 36]}
        for side in (-1, 1):
            depth = flange_underside(box, faces, side, 23, 9.5)
            self.assertAlmostEqual(depth, 12.102564102564102)
            self.assertGreater(abs(depth-10), .005)
            self.assertIsNone(flange_underside(box, faces[:2], side, 23, 9.5))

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
                if not values['flange_in']:
                    continue
                for i, command in enumerate(recipe):
                    if (command['command'] == 'sketch.create'
                            and 'flange underside drawn slope' in command['params']['name']):
                        points = recipe[i+1]['params']['points']
                        for point in points[:2]:
                            self.assertAlmostEqual(evaluate(point[1], values),
                                values['block_height']-values['thread_depth'],
                                msg=str((path, row['key'])))
                self.assertEqual(values['side_step'], 0)
                self.assertEqual(values['underside_run'], values['flange_in'])
