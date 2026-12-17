"""Source parity and feature placement for the unverified split recipe."""
import csv
import json
from pathlib import Path
import tomllib
import unittest

from vendors.misumi.scs.collar.src.catalog import split_samples, split_selection
from vendors.misumi.scs.collar.src.tables import tables

DESIGN = Path(__file__).resolve().parent.parent / 'vendors/misumi/scs/collar/parametric/scs-split'


class SplitDraft(unittest.TestCase):
    def test_every_size_and_availability_cell(self):
        commands = json.loads((DESIGN / 'scs-split.recipe.json').read_text())['commands']
        configs = {c['params']['name']: c['params']['values']
                   for c in commands if c['command'] == 'config.row'}
        manifest = tomllib.loads((DESIGN / 'generator.toml').read_text())
        self.assertEqual(set(configs), set(manifest['rows']))
        self.assertEqual(len(split_samples()), 161)
        for code in split_samples():
            row = split_selection(code)
            key = row['D'] + '-' + row['B']
            for param, column in {'bore_d': 'D', 'width': 'B', 'outer_d': 'D1',
                                  'slit_w': 'W', 'screw_x': 'X', 'counterbore_y': 'Y',
                                  'clearance_d': 'd', 'head_r': 'R'}.items():
                self.assertEqual(configs[key]['param:' + param], row[column])
            self.assertEqual(manifest['rows'][key]['source'], 'US334')
            self.assertEqual(manifest['rows'][key]['status'], 'needs_review')
            self.assertLessEqual(2 * float(row['R']), float(row['B']))
        for name, expected in tables('scs-split').items():
            with (DESIGN / 'tables' / name).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), expected)

    def test_two_screw_positions_before_separation(self):
        commands = json.loads((DESIGN / 'scs-split.recipe.json').read_text())['commands']
        features = {c['params'].get('name'): c['params'] for c in commands}
        for name in ('ClampClearance', 'ScrewHeadSeat'):
            self.assertEqual(features[name]['base'][1:], ['-screw_x', 'width/2'])
            self.assertEqual(features[name + 'Opposite']['base'][1:], ['screw_x', 'width/2'])
        cut = features['SeparateHalves']
        self.assertEqual(cut['length'], 'slit_w')
        self.assertEqual(cut['width'], 'outer_d+2')
        self.assertEqual(cut['corner'], ['-slit_w/2', '-outer_d/2-1', -1])
        names = [c['params'].get('name') for c in commands]
        self.assertLess(names.index('ScrewHeadSeatOpposite'), names.index('SeparateHalves'))
        self.assertFalse(any('fillet' in c['command'] for c in commands))
