"""Reject missing or forward feature references before HG recipe insertion."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/hg/guideway/parametric'


def feature_problems(commands):
    created = set()
    errors = []
    for step, command in enumerate(commands, 1):
        kind, params = command['command'], command['params']
        references = list(params.get('targets', []))
        references.extend(params.get('features', []))
        if 'sketch' in params:
            references.append(params['sketch'])
        if kind == 'config.row':
            references.extend(key.removeprefix('suppress:')
                              for key in params['values'] if key.startswith('suppress:'))
        for name in references:
            if name not in created:
                errors.append(f'step {step} ({kind}): {name} was not created earlier')
        if kind.startswith(('solid.', 'sketch.create')) and 'name' in params:
            created.add(params['name'])
    return errors


class FeatureReferenceTests(unittest.TestCase):
    def test_all_hg_recipes_reference_earlier_features(self):
        recipes = sorted(ROOT.rglob('*.recipe.json'))
        self.assertTrue(recipes)
        for recipe in recipes:
            with self.subTest(recipe=recipe.name):
                self.assertEqual(feature_problems(json.loads(recipe.read_text())['commands']), [])

    def test_missing_forward_and_self_references_are_rejected(self):
        for kind, params in (
            ('solid.pattern.rectangular', {'name': 'Pattern', 'features': ['Hole']}),
            ('solid.pattern.rectangular', {'name': 'Pattern', 'features': ['Pattern']}),
            ('solid.cylinder', {'name': 'Hole', 'targets': ['Block']}),
            ('solid.hole', {'name': 'Hole', 'sketch': 'Profile'}),
            ('config.row', {'values': {'suppress:Hole': True}}),
            ('config.configure', {'features': ['Hole']}),
        ):
            with self.subTest(kind=kind, params=params):
                bad = [{'command': kind, 'params': params},
                       {'command': 'solid.box', 'params': {'name': 'Hole'}}]
                self.assertTrue(feature_problems(bad))

    def test_assembly_patterns_copy_final_results_of_four_bodies(self):
        from vendors.hiwin.hg.guideway.src.features import terminal_features
        for recipe in ROOT.rglob('*.recipe.json'):
            commands = json.loads(recipe.read_text())['commands']
            patterns = [c['params'] for c in commands
                        if c['command'] == 'solid.pattern.rectangular'
                        and c['params']['name'].endswith('_Blocks')]
            self.assertEqual(len(patterns), 4)
            for pattern in patterns:
                prefix = pattern['name'].removesuffix('Blocks')
                active = {c['params']['name']: c for c in commands
                          if c['command'].startswith('solid.')
                          and c['params'].get('name', '').startswith(prefix)}
                self.assertEqual(pattern['features'], terminal_features(active))
                self.assertEqual(len(pattern['features']), 4)
                steel = 'Relief4' if prefix.endswith('F_') else 'MountingHoles4'
                self.assertEqual(pattern['features'][0], prefix+'block0_'+steel)
                self.assertNotIn(prefix+'Block1', pattern['features'])
