"""CI failure examples must retain every feature on every patterned block."""
import importlib
import json
import unittest

features = importlib.import_module('vendors.hiwin.hg.guideway.src.features')


class InventoryTests(unittest.TestCase):
    def test_every_accepted_sample_block(self):
        commands = json.loads(features.RECIPE.read_text())['commands']
        codes = features.RECIPE.parents[2] / 'codes.txt'
        covered = set()
        # Samples lack a bottom-mounted flange assembly; cover that topology too.
        lines = codes.read_text().splitlines() + ['HGW25CA2T1000ZAC']
        for line in lines:
            code = line.split('#', 1)[0].strip()
            if not code or code.startswith('!'):
                continue
            part = features.parse(code)
            if part.kind == 'rail':
                continue
            with self.subTest(code=code):
                blocks = features.inventory(code, commands)
                self.assertEqual(len(blocks), part.n_blocks)
                covered.add(blocks[0]['topology'])
        self.assertEqual(covered, {'blockS', 'blockF', 'setRS', 'setRF', 'setTS', 'setTF'})

    def test_hole_targeting_another_active_body_is_rejected(self):
        commands = json.loads(features.RECIPE.read_text())['commands']
        hole = next(c['params'] for c in commands
                    if c['params'].get('name') == 'gsetRS_block0_MountingHoles1')
        hole['targets'] = ['gsetRS_block0_End1 (appearance, approximate)']
        with self.assertRaisesRegex(ValueError, 'must cut the steel block'):
            features.inventory(features.EXAMPLES[0], commands)

    def test_suppressed_body_is_rejected(self):
        commands = json.loads(features.RECIPE.read_text())['commands']
        row = next(c['params'] for c in commands
                   if c['command'] == 'config.row' and c['params']['name'] == 'setRS')
        row['values']['suppress:gsetRS_Block1'] = True
        with self.assertRaisesRegex(ValueError, 'Missing active block body'):
            features.inventory(features.EXAMPLES[0], commands)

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
        pattern['features'].remove('gsetRS_block0_MountingHoles4')
        with self.assertRaisesRegex(ValueError, 'final body features only'):
            features.inventory(features.EXAMPLES[0], commands)

    def test_suppressed_seed_is_rejected(self):
        commands = json.loads(features.RECIPE.read_text())['commands']
        row = next(c['params'] for c in commands
                   if c['command'] == 'config.row' and c['params']['name'] == 'setRS')
        row['values']['suppress:gsetRS_block0_Channel'] = True
        with self.assertRaisesRegex(ValueError, 'Missing active block features'):
            features.inventory(features.EXAMPLES[0], commands)

    def test_intermediate_bare_body_is_rejected(self):
        commands = json.loads(features.RECIPE.read_text())['commands']
        pattern = next(c['params'] for c in commands
                       if c['params'].get('name') == 'gsetRS_Blocks')
        pattern['features'].insert(0, 'gsetRS_Block1')
        with self.assertRaisesRegex(ValueError, 'final body features only'):
            features.inventory(features.EXAMPLES[0], commands)

    def test_channel_cutting_an_end_body_is_rejected(self):
        commands = json.loads(features.RECIPE.read_text())['commands']
        channel = next(c['params'] for c in commands
                       if c['params'].get('name') == 'gsetRS_block0_Channel')
        channel['targets'] = ['gsetRS_block0_End1 (appearance, approximate)']
        with self.assertRaisesRegex(ValueError, 'Cut precedes|must cut its own'):
            features.inventory(features.EXAMPLES[0], commands)

    def test_pattern_before_final_cuts_is_rejected(self):
        commands = json.loads(features.RECIPE.read_text())['commands']
        index = next(i for i, c in enumerate(commands)
                     if c['params'].get('name') == 'gsetRS_Blocks')
        pattern = commands.pop(index)
        index = next(i for i, c in enumerate(commands)
                     if c['params'].get('name') == 'gsetRS_block0_MountingHoles4')
        commands.insert(index, pattern)
        with self.assertRaisesRegex(ValueError, 'precedes completed'):
            features.inventory(features.EXAMPLES[0], commands)

    def test_every_pattern_source_has_a_complete_body_history(self):
        for code in features.EXAMPLES:
            for block in features.inventory(code):
                histories = block['body_histories']
                self.assertEqual(len(histories), 4)
                self.assertEqual([history[-1] for history in histories.values()],
                                 block['pattern_sources'])
                steel = next(h for body, h in histories.items() if body.endswith('_Block1'))
                self.assertEqual(sum('MountingHoles' in name for name in steel), 4)
                self.assertTrue(any(name.endswith('_Channel') for name in steel))
