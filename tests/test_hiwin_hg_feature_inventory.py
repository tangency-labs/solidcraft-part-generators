"""CI failure examples must retain every feature on every patterned block."""
import importlib
import json
import unittest

features = importlib.import_module('vendors.hiwin.hg.guideway.src.features')


class InventoryTests(unittest.TestCase):
    def test_ci_examples_include_all_blocks(self):
        for code, count in zip(features.EXAMPLES, (2, 2, 1)):
            with self.subTest(code=code):
                blocks = features.inventory(code)
                self.assertEqual([b['block'] for b in blocks], list(range(1, count+1)))
                self.assertTrue(all(len(b['features']) >= 14 for b in blocks))

    def test_missing_pattern_member_is_rejected(self):
        commands = json.loads(features.RECIPE.read_text())['commands']
        pattern = next(c['params'] for c in commands
                       if c['params'].get('name') == 'gsetRS_Blocks')
        pattern['features'].remove('gsetRS_block0_MountingHoles2')
        with self.assertRaisesRegex(ValueError, 'omits block features'):
            features.inventory(features.EXAMPLES[0], commands)

    def test_suppressed_seed_is_rejected(self):
        commands = json.loads(features.RECIPE.read_text())['commands']
        row = next(c['params'] for c in commands
                   if c['command'] == 'config.row' and c['params']['name'] == 'setRS')
        row['values']['suppress:gsetRS_block0_Channel'] = True
        with self.assertRaisesRegex(ValueError, 'Missing active block features'):
            features.inventory(features.EXAMPLES[0], commands)
