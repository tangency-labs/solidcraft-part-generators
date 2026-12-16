"""SolidCraft reads a recipe top to bottom: an expression may only use parameters defined above it."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


def early_uses(commands):
    names = {c['params']['name'] for c in commands if c['command'] == 'parameters.add'}
    known, early = set(), []
    for index, command in enumerate(commands):
        if command['command'] == 'parameters.add':
            params = command['params']
            if params.get('unit') != 'text':
                words = set(re.findall(r'[A-Za-z_]\w*', str(params.get('expression', ''))))
                early += [(index, params['name'], w) for w in sorted(words & names - known)]
            known.add(params['name'])
    return early


class ParameterOrder(unittest.TestCase):
    def test_parameters_are_defined_before_use(self):
        recipes = sorted(ROOT.glob('vendors/*/*/*/parametric/**/*.recipe.json'))
        self.assertTrue(recipes)
        for path in recipes:
            with self.subTest(recipe=path.name):
                self.assertEqual(early_uses(json.loads(path.read_text())['commands']), [])

    def test_early_use_is_found(self):
        add = lambda name, expression: {'command': 'parameters.add', 'params': {
            'name': name, 'expression': expression, 'unit': 'mm'}}
        self.assertEqual(early_uses([add('a', 'b*2'), add('b', '1')]), [(0, 'a', 'b')])
        self.assertEqual(early_uses([add('b', '1'), add('a', 'b*2')]), [])
