"""Offline checks of measured EGH corners and profile selection."""
import csv
import json
from pathlib import Path
import unittest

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
        rows = {c['params']['name']: c['params']['values'] for c in commands
                if c['command'] == 'config.row'}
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
