"""Three- and four-block recipe coverage without host execution."""
import json
from qe_recipe import commands as recipe_commands
from pathlib import Path
import unittest
import tomllib

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/qe/guideway'


class MultiAssembly(unittest.TestCase):
    def test_bodies_features_and_configuration_targets(self):
        for count in (3, 4):
            folder = ROOT/'parametric'/f'qe-{count}-assembly'
            from vendors.hiwin.qe.guideway.src.tables import tables
            self.assertEqual(set(tables(folder.name)), {'blocks.csv', 'protection.csv', 'side_step.csv'})
            commands = recipe_commands((folder/f'{folder.name}.recipe.json').read_text())
            boxes = [c['params'] for c in commands if c['command'] in ('solid.box', 'solid.extrude')
                     and 'body_name' in c['params'] and ' ' not in c['params']['body_name']]
            self.assertEqual([p['body_name'] for p in boxes],
                             [f'Block{i}' for i in range(1, count+1)]+['Rail'])
            features = {c['params']['name'] for c in commands
                        if c['command'] == 'solid.cylinder'}
            rows = [c['params'] for c in commands if c['command'] == 'config.row']
            manifest = tomllib.loads((folder/'generator.toml').read_text())
            self.assertEqual(set(manifest['rows']), {r['name'] for r in rows})
            for row in rows:
                targets = {k.removeprefix('suppress:') for k in row['values']
                           if k.startswith('suppress:')}
                self.assertEqual(targets, {f'Block{i}_Mount{j}'
                                          for i in range(1,count+1) for j in (13,33)})
                self.assertTrue(targets <= features)
                length = float(row['values']['param:block_length'])
                variables = dict(block_length=length, steel_length=float(row['values']['param:steel_length']), rail_length=4000)
                origins = {c['params']['name'].removesuffix(' exterior'): c['params']['plane']['origin'][1]
                           for c in commands if c['command'] == 'sketch.create'
                           and c['params']['name'].endswith(' exterior')}
                starts = [eval(origins[p['body_name']], {'__builtins__': {}}, variables)
                          for p in boxes if p['body_name'] != 'Rail']
                self.assertAlmostEqual(starts[0]+float(row['values']['param:steel_length'])/2,
                                       -2000+2000/count)
                self.assertGreaterEqual(starts[0], -2000)
                self.assertLessEqual(starts[-1]+length, 2000)
                for a,b in zip(starts, starts[1:]):
                    self.assertAlmostEqual(b-a, 4000/count)
                    self.assertGreater(b-a, length)

    def test_readers_dispatch_only_their_count_and_refuse_overlap(self):
        for count in (3,4):
            reader = (ROOT/'parametric'/f'qe-{count}-assembly/generator.rhai').read_text()
            self.assertIn(f'parsed.count != "{count}"', reader)
            self.assertIn(f'envelope > length_mm.to_float()/{count}.0', reader)
            self.assertIn('each block is centered in an equal length of the rail', reader)
