"""Offline checks of measured EGH corners and profile selection."""
import csv
import json
from pathlib import Path
import unittest

from tests import shape_revision as rev

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/eg/guideway'


class EgCorners(unittest.TestCase):
    def test_all_sizes_clear_mounting_bores(self):
        def rows(name):
            with (ROOT / 'data' / name).open() as stream:
                return {r['size']: r for r in csv.DictReader(stream)}
        blocks = rows('egh.csv')
        corners = rows('egh_corners.csv')
        self.assertEqual(set(corners), set(blocks))
        for size, row in blocks.items():
            with self.subTest(size=size):
                corner = corners[size]
                run, drop = float(corner['run']), float(corner['drop'])
                # Both top mounting rows must remain wholly inside the flat top.
                margin = (float(row['W']) - float(row['B']) - float(row['M'][1:])) / 2
                self.assertGreater(margin, run + float(corner['run_uncertainty']))
                self.assertGreater(float(row['H']) - float(row['H1']), drop)
                self.assertGreater(run, 0)
                self.assertGreater(drop, 0)
                self.assertEqual(corner['source'], 'S15')
                self.assertEqual(corner['page'], 'p.57 front section')

    def test_alternate_profiles_are_mutually_exclusive(self):
        path = ROOT / 'parametric/eg-guideway/eg-guideway.recipe.json'
        commands = json.loads(path.read_text())['commands']
        rows = {}
        for command in commands:
            if command['command'] == 'config.row':
                params = command['params']
                values = dict(rows.get(params.get('from'), {}))
                values.update(params['values'])
                rows[params['name']] = values
        for name, values in rows.items():
            with self.subTest(configuration=name):
                for index in (1, 2):
                    box = values[f'suppress:block{index}SteelEnvelope']
                    profile = values[f'suppress:block{index}CornerSteel']
                    self.assertTrue(box or profile)
                    if name.endswith('_H'):
                        self.assertTrue(box)
                        original = rows[name[:-2]]
                        self.assertEqual(profile, original[f'suppress:block{index}SteelEnvelope'])
                    else:
                        self.assertTrue(profile)
        reader = (path.parent / 'generator.rhai').read_text()
        self.assertIn('if series == "EGH" {\n        base += "_H";', reader)

    def test_bottom_corners_preserve_channel_and_side_wall(self):
        def rows(name):
            with (ROOT / 'data' / name).open() as stream:
                return {r['size']: r for r in csv.DictReader(stream)}
        bottom = rows('egh_bottom_corners.csv')
        top = rows('egh_corners.csv')
        blocks = rows('egh.csv')
        rails = rows('rails.csv')
        self.assertEqual(set(bottom), set(blocks))
        for size, row in blocks.items():
            with self.subTest(size=size):
                corner = bottom[size]
                run = float(corner['run']) + float(corner['run_uncertainty'])
                rise = float(corner['drop']) + float(corner['drop_uncertainty'])
                self.assertGreater((float(row['W'])-float(rails[size]['WR']))/2, run)
                self.assertGreater(float(row['H'])-float(row['H1']),
                                   rise+float(top[size]['drop'])+float(top[size]['drop_uncertainty']))
                self.assertEqual((corner['source'], corner['status']), ('S15', 'measured'))
        commands = json.loads((ROOT / 'parametric/eg-guideway/eg-guideway.recipe.json').read_text())['commands']
        profiles = [c['params']['points'] for c in rev.at(commands, 1)
                    if c['command'] == 'sketch.line' and 'bottom_corner_run' in str(c)]
        self.assertEqual(len(profiles), 2)
        for points in profiles:
            self.assertEqual(len(points), 16)
            self.assertIn(['block_w/2-block_w*0.4028/64.4233', 'block_bottom+bottom_corner_drop'], points)
            self.assertIn(['-block_w/2+block_w*0.4028/64.4233', 'block_bottom+bottom_corner_drop'], points)
