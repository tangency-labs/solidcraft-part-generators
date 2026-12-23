"""Reject unknown and forward parameter references before CAD insertion."""
import json
from pathlib import Path
import re
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/hg/guideway/parametric'
# All expression-bearing fields of the commands used by the HG recipes.
FIELDS = {
    'parameters.add': ('expression',),
    'sketch.create': ('plane',),
    'sketch.point': ('point',),
    'sketch.line': ('points',),
    'solid.extrude': ('distance',),
    'solid.box': ('length', 'width', 'height', 'corner'),
    'solid.cylinder': ('diameter', 'height', 'base'),
    'solid.hole': ('diameter', 'depth', 'cb_diameter', 'cb_depth'),
    'solid.pattern.rectangular': ('dir1', 'count1', 'spacing1'),
    'sketch.finish': (), 'config.configure': (), 'config.row': (),
}


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)


def problems(commands):
    declared, errors = set(), []
    for index, command in enumerate(commands):
        op, params = command['command'], command['params']
        for field in FIELDS[op]:
            if op == 'parameters.add' and params.get('unit') == 'text':
                continue
            for expression in strings(params.get(field)):
                # Scientific notation is a number, not an identifier named e.
                expression = re.sub(r'\b\d+(?:\.\d*)?(?:[eE][+-]?\d+)?\b', '', expression)
                for name in re.findall(r'[A-Za-z_][A-Za-z_0-9]*', expression):
                    if name not in declared and name not in ('sqrt', 'if', 'ge'):
                        errors.append((index, field, name))
        if op == 'parameters.add':
            declared.add(params['name'])
    return errors


class ExpressionTests(unittest.TestCase):
    def test_all_hg_expressions_use_previously_declared_parameters(self):
        recipes = list(ROOT.rglob('*.recipe.json'))
        self.assertTrue(recipes)
        for path in recipes:
            with self.subTest(recipe=path.name):
                self.assertEqual(problems(json.loads(path.read_text())['commands']), [])

    def test_unknown_forward_and_self_references_fail(self):
        declare = {'command': 'parameters.add', 'params': {'name': 'depth', 'expression': '10'}}
        cylinder = {'command': 'solid.cylinder', 'params': {'height': 'depth+missing', 'base': [0, 0, 'later']}}
        self.assertEqual(problems([declare, cylinder]), [(1, 'height', 'missing'), (1, 'base', 'later')])
        self.assertEqual(problems([cylinder, declare])[0], (0, 'height', 'depth'))
        self.assertEqual(problems([{'command': 'parameters.add', 'params': {'name': 'depth', 'expression': 'depth'}}]),
                         [(0, 'expression', 'depth')])

    def test_missing_flange_declarations_reproduce_the_ci_failure(self):
        for path in ROOT.rglob('*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            missing = {'block0_tap_depth'}
            broken = [c for c in commands if not (
                c['command'] == 'parameters.add' and c['params']['name'] in missing)]
            errors = problems(broken)
            self.assertGreaterEqual(len(errors), 12)  # Four relief cylinders per topology.
            self.assertEqual({name for _, _, name in errors}, missing)

    def test_flange_relief_depths_are_exposed_to_the_reader(self):
        for path in ROOT.rglob('*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            declared = {c['params']['name'] for c in commands if c['command'] == 'parameters.add'}
            manifest = tomllib.loads(path.with_name('generator.toml').read_text())
            for topology in ('blockF', 'setRF', 'setTF'):
                name = 'block0_tap_depth'
                self.assertIn(name, declared)
                self.assertIn(name, manifest['parameters'])

    def test_every_reader_input_has_a_compatible_recipe_declaration(self):
        # A declaration can fix the default build while leaving code insertion
        # broken if the reader's input is absent or has a different unit.
        for path in ROOT.rglob('*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            declarations = [c['params'] for c in commands
                            if c['command'] == 'parameters.add']
            declared = {p['name']: p for p in declarations}
            self.assertEqual(len(declared), len(declarations), 'duplicate parameter')
            inputs = tomllib.loads(path.with_name('generator.toml').read_text())['parameters']
            for name, spec in inputs.items():
                if spec['type'] in ('choice', 'map'):
                    continue  # Template-only prefix; resolve reconstructs ordering_code.
                with self.subTest(recipe=path.name, parameter=name):
                    self.assertIn(name, declared)
                    unit = {'text': 'text', 'int': 'none'}.get(spec['type'], spec.get('unit'))
                    self.assertEqual(declared[name].get('unit'), unit)
