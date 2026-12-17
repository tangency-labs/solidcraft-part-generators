"""Offline recipe coverage; host execution remains a CI check."""
import csv
import json
from pathlib import Path
import unittest
import tomllib

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/qe/guideway'


class RecipeDispatch(unittest.TestCase):
    def test_block_manifest_covers_recipe_rows(self):
        folder = ROOT/'parametric/qe-guideway'
        manifest = tomllib.loads((folder/'generator.toml').read_text())
        commands = json.loads((folder/'qe-guideway.recipe.json').read_text())['commands']
        rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
        self.assertEqual(set(manifest['rows']), rows)
        self.assertEqual(len(rows), 120)
        self.assertTrue(all(r['status'] == 'needs_review' for r in manifest['rows'].values()))

    def test_rail_capacity_and_counterbore_fit(self):
        folder = ROOT/'parametric/qe-single-assembly'
        commands = json.loads((folder/'qe-single-assembly.recipe.json').read_text())['commands']
        cylinders = [c['params'] for c in commands if c['command'] == 'solid.cylinder'
                     and c['params']['name'].startswith(('Bore', 'Counterbore'))]
        self.assertEqual(len(cylinders), 2)
        self.assertTrue(any(c["command"] == "solid.pattern.rectangular" for c in commands))
        with (ROOT/'data/blocks.csv').open() as stream:
            data = list(csv.DictReader(stream))
        for row in data:
            pitch, end = float(row['P']), float(row['E'])
            width, depth = float(row['WR']), float(row['HR'])
            self.assertLess(float(row['D']), width)
            self.assertLess(float(row['d']), float(row['D']))
            self.assertLess(float(row['h']), depth)
            for length in (100, 1000, 4000):
                intervals = int((length-2*end)/pitch)
                self.assertLessEqual(intervals+1, 67)
                margin = (length-intervals*pitch)/2
                self.assertGreaterEqual(margin, end)
                self.assertLess(margin, end+pitch/2+1e-8)
                self.assertGreater(margin, float(row['D'])/2)

    def test_no_fillets_to_overrun_edges(self):
        for recipe in (ROOT/'parametric').glob('*/*.recipe.json'):
            commands = json.loads(recipe.read_text())['commands']
            self.assertFalse(any('fillet' in c['command'] for c in commands))

    def test_two_block_assembly_has_separate_bodies_and_complete_rows(self):
        folder = ROOT/'parametric/qe-assembly'
        commands = json.loads((folder/'qe-assembly.recipe.json').read_text())['commands']
        bodies = [c['params']['body_name'] for c in commands
                  if c['command'] in ('solid.box', 'solid.extrude') and 'body_name' in c['params'] and ' ' not in c['params']['body_name']]
        self.assertEqual(bodies, ['Block1', 'Block2', 'Rail'])
        manifest = tomllib.loads((folder/'generator.toml').read_text())
        rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
        self.assertEqual(set(manifest['rows']), rows)
        self.assertEqual(len(rows), 120)
        self.assertLess((folder/'qe-assembly.recipe.json').stat().st_size, 200*1024)

    def test_assembly_envelopes_keep_worst_block_and_reject_missing_bodies(self):
        from vendors.hiwin.qe.guideway.src.guideway import parse
        from vendors.hiwin.qe.guideway.src.check import assembly_measurements
        part = parse('QEH15CA2R1000ZAP')
        def body(lo, hi):
            return {'closed': True, 'bbox': {'min': lo, 'max': hi}}
        rail = body([-7.5, -500, 0], [7.5, 500, 12.5])
        first = body([-17, -279.8, 4], [17, -220.2, 24])
        second = body([-17.5, 220.2, 4], [17.5, 279.8, 24])
        measurement = {'bodies': [second, rail, first]}
        actual = assembly_measurements(part, measurement)
        self.assertEqual(actual['WR'], 15)
        self.assertEqual(actual['rail_length'], 1000)
        self.assertEqual(actual['W'], 35)
        self.assertEqual(assembly_measurements(part, {'bodies': [rail, first]}), {})
        second['closed'] = False
        self.assertEqual(assembly_measurements(part, measurement), {})


class AssemblyCutIsolation(unittest.TestCase):
    def test_rail_is_created_after_every_block_clearance(self):
        # A clearance removes the same volume occupied by the rail. Build the
        # blocks first so an unscoped cut cannot damage an existing rail.
        for path in (ROOT/'parametric').glob('*assembly/*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            rail = next(i for i, c in enumerate(commands)
                        if c['params'].get('body_name') == 'Rail')
            clearances = [i for i, c in enumerate(commands)
                          if 'Rail clearance' in c['params'].get('name', '')]
            self.assertTrue(clearances, path)
            self.assertTrue(all(i < rail for i in clearances), path)
            cuts = [c for c in commands[rail+1:]
                    if c['params'].get('operation') == 'cut']
            self.assertEqual(len(cuts), 2, path)
            self.assertTrue(all(c['params']['name'].startswith(
                ('Bore', 'Counterbore')) for c in cuts), path)
