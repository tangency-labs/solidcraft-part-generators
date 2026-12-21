"""Evaluate primitive sizes with defaults and inherited configuration rows."""
import math
from pathlib import Path
import unittest

from qe_recipe import commands

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/qe/guideway/parametric'


def evaluate(expression, values):
    return float(eval(str(expression).replace('^', '**'),
                      {'__builtins__': {}}, dict(values, sqrt=math.sqrt)))


def parameters(recipe, overrides):
    expressions = {c['params']['name']: c['params']['expression']
                   for c in recipe if c['command'] == 'parameters.add'
                   and c['params'].get('unit') != 'text'}
    expressions.update({k.removeprefix('param:'): v for k, v in overrides.items()
                        if k.startswith('param:') and k != 'param:code'})
    values = {}
    while expressions:
        pending = len(expressions)
        for name, expression in list(expressions.items()):
            try:
                values[name] = evaluate(expression, values)
            except NameError:
                continue
            del expressions[name]
        if len(expressions) == pending:
            raise AssertionError(f'Unresolved parameters: {expressions}')
    return values


class PositiveSizes(unittest.TestCase):
    def test_all_primitives_defaults_and_every_row(self):
        paths = sorted(ROOT.glob('*/*.recipe.json'))
        self.assertEqual(len(paths), 5)
        for path in paths:
            self.assertLess(path.stat().st_size, 190000, path.name)
            text = path.read_text()
            self.assertNotIn('^', text, path.name)
            self.assertNotIn('**', text, path.name)
            recipe = commands(text)
            cases = [('defaults', {})] + [
                (c['params']['name'], c['params']['values']) for c in recipe
                if c['command'] == 'config.row']
            for row, overrides in cases:
                values = parameters(recipe, overrides)
                for step, command in enumerate(recipe, 1):
                    fields = {'solid.box': ('length', 'width', 'height'),
                              'solid.extrude': ('distance',)}.get(command['command'], ())
                    for field in fields:
                        with self.subTest(recipe=path.stem, row=row, step=step, field=field):
                            size = evaluate(command['params'][field], values)
                            self.assertTrue(math.isfinite(size))
                            self.assertGreater(size, 0)
