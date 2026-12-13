"""Check HG package constraints without running the CAD host."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/hg/guideway'


class HostLimitTests(unittest.TestCase):
    def test_package_files_are_under_200_kib(self):
        for path in ROOT.rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                self.assertLess(path.stat().st_size, 200 * 1024, str(path.relative_to(ROOT)))

    def test_inserted_designs_have_at_most_64_parameters(self):
        recipes = list((ROOT / 'parametric').rglob('*.recipe.json'))
        self.assertTrue(recipes)
        for path in recipes:
            commands = json.loads(path.read_text())['commands']
            parameters = [c['params']['name'] for c in commands
                          if c['command'] == 'parameters.add']
            self.assertLessEqual(len(parameters), 64, path.name)
            self.assertEqual(len(parameters), len(set(parameters)))
            rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
            names = {c['params'].get('name') for c in commands
                     if not c['command'].startswith('config.')}
            for command in commands:
                op, args = command['command'], command['params']
                if op == 'config.activate':
                    self.assertIn(args['name'], rows)
                if op == 'config.column':
                    self.assertIn(args['target'], names)
