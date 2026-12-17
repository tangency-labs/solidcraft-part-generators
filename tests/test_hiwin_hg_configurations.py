"""Keep HG configuration tables small and each topology isolated."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/hg/guideway/parametric'
PREFIXES = {'HGR20R1000': 'c3_', 'HGR25T640': 'c4_',
            **{name: 'g'+name+'_' for name in
               ('blockS', 'blockF', 'setRS', 'setRF', 'setTS', 'setTF')}}


class ConfigurationTests(unittest.TestCase):
    def test_every_hg_recipe_has_bounded_columns_and_isolated_rows(self):
        recipes = list(ROOT.rglob('*.recipe.json'))
        self.assertTrue(recipes)
        for path in recipes:
            commands = json.loads(path.read_text())['commands']
            configurations = [c['params'] for c in commands
                              if c['command'] == 'config.configure']
            self.assertEqual(len(configurations), 1)
            config = configurations[0]
            # Stay within the largest configuration table that ships in this
            # repository (341 columns, misumi.hfs.extrusion); the former
            # 646-column table failed before insertion.
            self.assertLessEqual(len(config['params'])+len(config['features']), 341)
            self.assertEqual(config['params'], [])
            features = set(config['features'])
            rows = [c['params'] for c in commands if c['command'] == 'config.row']
            self.assertEqual({r['name'] for r in rows}, set(PREFIXES))
            for row in rows:
                values = row['values']
                self.assertEqual(set(values), {'suppress:'+f for f in features})
                for feature in features:
                    self.assertEqual(values['suppress:'+feature],
                                     not feature.startswith(PREFIXES[row['name']]),
                                     (row['name'], feature))

    def test_no_obsolete_sample_geometry_or_dangling_suppression(self):
        for path in ROOT.rglob('*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            names = {c['params'].get('name') for c in commands
                     if not c['command'].startswith('config.')}
            for c in commands:
                if c['command'] == 'config.configure':
                    self.assertTrue(set(c['params']['features']) <= names)
            text = json.dumps(commands)
            self.assertNotRegex(text, r'\bc(?:[01256789]|1[0-9])_')
