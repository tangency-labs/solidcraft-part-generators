"""Offline source parity for the two-hole draft; no geometry pass claimed."""
import csv
import json
from pathlib import Path
import tomllib
import unittest
from vendors.misumi.scs.collar.src.catalog import counterbored_samples, counterbored_selection
from vendors.misumi.scs.collar.src.tables import tables

DESIGN = Path(__file__).resolve().parent.parent / 'vendors/misumi/scs/collar/parametric/scs-counterbored'

class CounterboredDraft(unittest.TestCase):
    def test_all_two_hole_sizes(self):
        commands = json.loads((DESIGN / 'scs-counterbored.recipe.json').read_text())['commands']
        configs = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
        manifest = tomllib.loads((DESIGN / 'generator.toml').read_text())
        self.assertEqual(set(configs), set(manifest['rows']))
        self.assertEqual(manifest['template'][0]['pattern'], '{part_type: SCSG|PSCSG|SSCSG|SCSGT|PSCSGT|SSCSGT}{bore}-{width_code}')
        for code in counterbored_samples():
            row = counterbored_selection(code)
            if row['type'].endswith('GT'):
                continue
            key = row['D'] + '-' + row['B']
            for param, col in {'bore_d':'D', 'width':'B', 'outer_d':'D1', 'slit_w':'W', 'screw_x':'X', 'counterbore_y':'Y', 'clearance_d':'d', 'head_r':'R', 'mount_pitch':'P', 'mount_d':'d1', 'mount_head_d':'d2', 'mount_depth':'t'}.items():
                self.assertEqual(configs[key]['param:' + param], row[col])
            self.assertEqual(configs[key]['param:slit_end'], row['Z'].split(':')[0])
            self.assertEqual(manifest['rows'][key]['source'], 'US337')
            self.assertLessEqual(float(row['t']), float(row['B']))
            self.assertLessEqual(2 * float(row['R']), float(row['B']))
        for name, expected in tables('scs-counterbored').items():
            with (DESIGN / 'tables' / name).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), expected)

    def test_mounting_features(self):
        commands = json.loads((DESIGN / 'scs-counterbored.recipe.json').read_text())['commands']
        features = {c['params'].get('name'):c['params'] for c in commands}
        for side, x in [('Left', '-mount_pitch/2'), ('Right', 'mount_pitch/2')]:
            for suffix, diameter, height in [('Through','mount_d','width+2'), ('Seat','mount_head_d','mount_depth+1')]:
                p = features['Mount' + side + suffix]
                self.assertEqual(p['base'], [x, 0, -1])
                self.assertEqual(p['axis'], 'Z')
                self.assertEqual(p['operation'], 'cut')
                self.assertEqual(p['diameter'], diameter)
                self.assertEqual(p['height'], height)
        self.assertFalse(any('fillet' in c['command'] for c in commands))
