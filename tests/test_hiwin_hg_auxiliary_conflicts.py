"""Independent accessory datums must not be conflated across drawing views."""
import csv
import importlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/hg/guideway'
parse = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue').parse
checker = importlib.import_module('vendors.hiwin.hg.guideway.src.check')


class AuxiliaryDatumTests(unittest.TestCase):
    def test_each_size_measures_separate_port_datums(self):
        from runtime.check import Rows
        with (ROOT/'data/block-details.csv').open() as stream:
            for detail in csv.DictReader(stream):
                with self.subTest(code=detail['key']):
                    part = parse(detail['key'])
                    b = part.block
                    box = dict(min=[-b['L1']/2, -b['W']/2, b['H1']],
                               max=[b['L1']/2, b['W']/2, b['H']])
                    bodies, faces = {}, {}
                    for side in (-1, 1):
                        name = f'test_End{side} (appearance, approximate)'
                        x0, x1 = sorted((side*b['L1']/2, side*b['L']/2))
                        bodies[name] = dict(bbox=dict(
                            min=[x0, -b['W']/2, b['H1']],
                            max=[x1, b['W']/2, b['H']]))
                        faces[name] = [dict(cylinder=dict(radius=1, axis=axis, origin=origin))
                            for axis, origin in [([0, 0, 1], [side*(b['C']/2+float(detail['K1'])), 0, b['H']]),
                                                 ([0, 1, 0], [side*(b['L1']/2+float(detail['K2'])), 0, b['H']-float(detail['H3'])])]]
                    z = b['H']-float(detail['H2'])
                    bodies['test_Grease (appearance, approximate)'] = dict(bbox=dict(
                        min=[-b['L']/2-float(detail['G']), -1, z-1],
                        max=[-b['L']/2, 1, z+1]))
                    rows = Rows()
                    checker.auxiliary(rows, part, box, bodies, faces)
                    self.assertTrue(all(r[0] is True for r in rows.rows), rows.rows)
                    # A translation of a port must fail its datum measurement.
                    faces['test_End1 (appearance, approximate)'][0]['cylinder']['origin'][0] += 1
                    rows = Rows()
                    checker.auxiliary(rows, part, box, bodies, faces)
                    self.assertTrue(any(r[0] is False and 'K1' in r[1] for r in rows.rows))

    def test_missing_end_bodies_fail_explicitly(self):
        from runtime.check import Rows
        part = parse('HGH20CA')
        b = part.block
        box = dict(min=[-b['L1']/2, -b['W']/2, b['H1']],
                   max=[b['L1']/2, b['W']/2, b['H']])
        rows = Rows()
        checker.auxiliary(rows, part, box, {}, {})
        counts = [r for r in rows.rows if 'end envelope count' in r[1]]
        self.assertEqual(len(counts), 2)
        self.assertTrue(all(r[0] is False and r[3] == '0' for r in counts))

    def test_accessories_are_only_in_block_patterns(self):
        recipe = json.loads((ROOT/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())
        for command in recipe['commands']:
            if command['command'] == 'solid.pattern.rectangular':
                p = command['params']
                if p['name'].endswith('RailHolePitch'):
                    self.assertFalse(any('Port' in f or 'Grease' in f for f in p['features']))
        self.assertFalse((ROOT/'data/auxiliary-conflicts.csv').exists())
