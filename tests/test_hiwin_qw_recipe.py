"""Offline rail recipe invariants; insertion is validated separately in CI."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/qw/guideway'


class RailRecipeTests(unittest.TestCase):
    def test_every_hole_count_has_both_coaxial_rows(self):
        commands = json.loads((ROOT / 'parametric/qw-guideway/qw-guideway.recipe.json').read_text())['commands']
        bores = {c['params']['name']: c['params'] for c in commands
                 if c['command'] == 'solid.cylinder'}
        self.assertEqual(len(bores), 400)
        rows = [c['params'] for c in commands if c['command'] == 'config.row']
        self.assertEqual([r['name'] for r in rows], [str(n) for n in range(2, 101)])
        for row in rows:
            count = int(row['name'])
            active = [name for name in bores if not row['values']['suppress:'+name]]
            self.assertEqual(len(active), 4*count)
            for i in range(1, 101):
                for side in ('Left', 'Right'):
                    through = 'Through'+side+str(i)
                    counter = 'Counterbore'+side+str(i)
                    self.assertEqual(bores[through]['base'][:2], bores[counter]['base'][:2])
                    self.assertEqual(row['values']['suppress:'+through], i > count)
                    self.assertEqual(row['values']['suppress:'+counter], i > count)

    def test_no_unjustified_rounds(self):
        commands = json.loads((ROOT / 'parametric/qw-guideway/qw-guideway.recipe.json').read_text())['commands']
        self.assertFalse(any('fillet' in c['command'] for c in commands))


class BlockRecipeTests(unittest.TestCase):
    def test_all_printed_envelopes_leave_connected_roof(self):
        import csv
        design = ROOT / 'parametric/qw-block'
        commands = json.loads((design / 'qw-block.recipe.json').read_text())['commands']
        configurations = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
        with (design / 'tables/blocks.csv').open() as stream:
            blocks = list(csv.DictReader(stream))
        with (design / 'tables/rails.csv').open() as stream:
            rails = {r['key']: r for r in csv.DictReader(stream)}
        self.assertEqual(configurations, {r['key'] for r in blocks})
        self.assertEqual(len(configurations), 8)
        for block in blocks:
            rail = rails[block['key'][3:5]]
            self.assertGreater(float(block['assembly_height']), float(rail['rail_height']))
            self.assertGreater(float(rail['rail_height']), float(block['block_base']))
            self.assertGreater(float(block['block_width']), float(rail['rail_width']))
        boxes = [c['params'] for c in commands if c['command'] == 'solid.box']
        self.assertEqual(boxes[0]['corner'][2], 'block_base')
        self.assertEqual(boxes[0]['height'], 'assembly_height-block_base')
        self.assertEqual(boxes[1]['height'], 'rail_height-block_base')
        self.assertEqual(boxes[1]['operation'], 'cut')
        self.assertFalse(any('fillet' in c['command'] for c in commands))
