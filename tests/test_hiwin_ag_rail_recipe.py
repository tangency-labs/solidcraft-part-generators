"""Rail recipe capacity and construction safety, without a native build."""
import json
from pathlib import Path
import unittest

BASE = Path(__file__).resolve().parents[1] / 'vendors/hiwin/ag/guideway'


class RailRecipeTests(unittest.TestCase):
    def test_seed_cuts_intersect_distinct_material_before_suppression(self):
        commands = json.loads((BASE / 'parametric/ag-guideway/ag-guideway.recipe.json').read_text())['commands']
        params = {c['params']['name']: c['params']['expression']
                  for c in commands if c['command'] == 'parameters.add'}
        for axis in ('x', 'y'):
            centers = [float(params[f'{axis}_hole_{i}']) for i in range(20)]
            radius = float(params['rail_counterbore']) / 2
            self.assertEqual(len(set(centers)), 20)
            self.assertTrue(all(radius < x < float(params[axis+'_length'])-radius
                                for x in centers))
            self.assertTrue(all(b-a > 2*radius for a, b in zip(centers, centers[1:])))
        self.assertLessEqual(len(params), 64)

    def test_capacity_covers_every_allowed_standard_length(self):
        from vendors.hiwin.ag.guideway.src.catalogue import read
        for row in read('lengths.csv'):
            pitch, end = int(row['pitch']), int(row['end'])
            for length in range(100, int(row['maximum'])+1):
                if (length-2*end) % pitch:
                    continue
                centers = [end+i*pitch for i in range(20) if 2*end+i*pitch <= length]
                self.assertTrue(centers)
                self.assertEqual(length-centers[-1], end)
                self.assertEqual(len(centers), (length-2*end)//pitch+1)
