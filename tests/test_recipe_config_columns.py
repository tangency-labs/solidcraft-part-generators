"""Every config.row in every recipe sets only configured columns.

SolidCraft refuses a row that names a parameter config.configure did not
list ("`param:x` is not a column"). That only shows up in a real build, so
check it here for every recipe in the repository.
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class RecipeConfigColumns(unittest.TestCase):
    def test_rows_use_configured_columns(self):
        recipes = sorted(ROOT.glob('vendors/*/*/*/parametric/*/*.recipe.json'))
        self.assertTrue(recipes)
        for path in recipes:
            commands = json.loads(path.read_text())['commands']
            columns = set()
            for command in commands:
                if command['command'] == 'config.configure':
                    columns.update(command['params'].get('params', []))
                elif command['command'] == 'config.column':
                    columns.add(command['params'].get('name'))
            for index, command in enumerate(commands):
                if command['command'] != 'config.row':
                    continue
                for key in command['params'].get('values', {}):
                    if not key.startswith('param:'):
                        continue
                    with self.subTest(recipe=str(path.relative_to(ROOT)), step=index, column=key):
                        self.assertIn(key[len('param:'):], columns)


if __name__ == '__main__':
    unittest.main()
