"""Offline dimensional checks across every generator recipe."""
import json
import re
from pathlib import Path
import unittest

from runtime.recipe_units import check, dimension, Mismatch, Unknown

ROOT = Path(__file__).resolve().parents[1]


class RecipeUnits(unittest.TestCase):
    def test_products_and_ratios(self):
        params = {'a': 1, 'b': 1, 'ratio': 0}
        self.assertEqual(dimension('a*b', params), 2)
        self.assertEqual(dimension('(a/(1 mm))*b', params), 1)
        self.assertEqual(dimension('a*b/a', params), 1)
        self.assertEqual(dimension('ratio*b', params), 1)
        self.assertEqual(dimension('2', params), 1)
        with self.assertRaises(Mismatch):
            dimension('a+a*b', params)
        with self.assertRaises(Unknown):
            dimension('sqrt(a)', params)

    def test_default_unit_and_geometry_fields(self):
        commands = [
            {'command': 'parameters.add', 'params': {'name': 'a', 'expression': '2'}},
            {'command': 'parameters.add', 'params': {'name': 'b', 'expression': '3', 'unit': 'mm'}},
            {'command': 'parameters.add', 'params': {'name': 'ratio', 'expression': '2', 'unit': 'none'}},
            {'command': 'solid.box', 'params': {
                'corner': ['a*b', 0, 0], 'height': 'a*b', 'width': 'ratio*b',
                'length': 'a'}},
            {'command': 'feature.extrude', 'params': {'distance': 'a*b'}},
        ]
        errors, count, skipped = check(commands)
        self.assertEqual([e[1] for e in errors], ['corner[0]', 'height', 'distance'])
        self.assertEqual((count, skipped), (7, 0))

    def test_crg_coordinate_values_unchanged(self):
        from runtime.recipe_units import geometry_expressions
        def value(expression, env):
            if isinstance(expression, (int, float)):
                return expression
            source = re.sub(r'(?<=\d)\s+mm\b', '', expression)
            return eval(source, {'__builtins__': {}}, env)

        for path in (ROOT / 'vendors/hiwin/crg').rglob('*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            defaults = {}
            for command in commands:
                p = command['params']
                if command['command'] == 'parameters.add' and p.get('unit') != 'text':
                    defaults[p['name']] = value(p['expression'], defaults)
            rows = [None] + [c['params'] for c in commands if c['command'] == 'config.row']
            for row in rows:
                env = defaults.copy()
                if row:
                    for key, expression in row['values'].items():
                        if key.startswith('param:') and key[6:] in env:
                            env[key[6:]] = value(expression, env)
                for index, field, expression in geometry_expressions(commands):
                    before = (re.sub(r'\((tu[03])/\(1 mm\)\)\*blk_w',
                                     r'\1*blk_w', expression)
                              if isinstance(expression, str) else expression)
                    self.assertEqual(value(expression, env), value(before, env),
                                     (path.name, index, field, row and row['name']))

    def test_all_recipes(self):
        checked = skipped = recipes = 0
        for path in sorted((ROOT / 'vendors').rglob('*.recipe.json')):
            errors, count, unknown = check(json.loads(path.read_text())['commands'])
            checked += count
            skipped += unknown
            recipes += 1
            with self.subTest(recipe=str(path.relative_to(ROOT))):
                if path.parent.name == 'qh-guideway':
                    expected = {
                        (i, f'points[3][0]', expression)
                        for base in (66, 104, 142, 180)
                        for i, expression in (
                            (base, 'body_bot-(body_top-body_bot)/(block_h-flange_t-h1)'),
                            (base+1, '-(body_bot-(body_top-body_bot)/(block_h-flange_t-h1))'),
                        )
                    }
                    self.assertEqual({e[:3] for e in errors}, expected)
                else:
                    self.assertEqual(errors, [])
        print(f'Recipe units: {recipes} recipes, {checked} checked, {skipped} skipped')
