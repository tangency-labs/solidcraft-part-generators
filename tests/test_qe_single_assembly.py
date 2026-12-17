"""Single-block assembly topology and independent body-count checks."""
import json
from pathlib import Path
import unittest

from vendors.hiwin.qe.guideway.src.check import assembly_measurements
from vendors.hiwin.qe.guideway.src.guideway import parse

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/qe/guideway'


class SingleAssembly(unittest.TestCase):
    def test_recipe_centers_single_body_and_has_no_second_block(self):
        path = ROOT / 'parametric/qe-single-assembly/qe-single-assembly.recipe.json'
        commands = json.loads(path.read_text())['commands']
        bodies = [c['params']['body_name'] for c in commands
                  if c['command'] in ('solid.box', 'solid.extrude') and 'body_name' in c['params'] and ' ' not in c['params']['body_name'] and ' ' not in c['params']['body_name']]
        self.assertEqual(bodies, ['Block1', 'Rail'])
        self.assertNotIn('Block2', path.read_text())
        self.assertNotIn('rail_length/4', path.read_text())

    def test_measurement_requires_exact_ordered_count(self):
        def body(name, lo, hi):
            return dict(name=name, closed=True, bbox=dict(min=lo, max=hi))
        rail = body('Rail', [-7.5, -500, 0], [7.5, 500, 12.5])
        block = body('Block1', [-17, -29.8, 4], [17, 29.8, 24])
        part = parse('QEH15CA1R1000ZAP')
        for bodies in ([rail, block], [block, rail]):
            actual = assembly_measurements(part, dict(bodies=bodies))
            self.assertEqual(actual['W'], 34)
            self.assertEqual(actual['H'], 24)
            self.assertEqual(actual['rail_length'], 1000)
        self.assertEqual(assembly_measurements(part, dict(bodies=[rail])), {})
        self.assertEqual(assembly_measurements(part, dict(bodies=[rail, block, block])), {})
        self.assertEqual(assembly_measurements(parse('QEH15CA2R1000ZAP'),
                                              dict(bodies=[rail, block])), {})
