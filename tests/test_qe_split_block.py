"""Independent lengths and per-end failures for split QE blocks."""
import csv
import json
from pathlib import Path
import unittest
from vendors.hiwin.qe.guideway.src.block_recipe import accessories
from vendors.hiwin.qe.guideway.src.check import split_measurements, block_port_measurements, evaluate
from vendors.hiwin.qe.guideway.src.guideway import parse

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/qe/guideway'


def body(name, low, high, width=34):
    return dict(name=name, closed=True, bbox=dict(min=[-width/2, low, 4], max=[width/2, high, 24]))


class SplitBlock(unittest.TestCase):
    def test_all_sizes_and_protections_extend_equally(self):
        with (ROOT/'data/blocks.csv').open() as f:
            blocks = list(csv.DictReader(f))
        with (ROOT/'data/protection.csv').open() as f:
            protections = list(csv.DictReader(f))
        for row in blocks:
            for protection in protections:
                if (row['size'], row['key'][-2]) != (protection['size'], protection['load']):
                    continue
                l, l1 = float(protection['L']), float(row['L1'])
                self.assertGreater(l-l1, 0)
                steel = body('Block', -l1/2, l1/2)
                a, b = body('Block sealA', -l/2, -l/2+.5), body('Block sealB', l/2-.5, l/2)
                self.assertAlmostEqual(-l1/2-a['bbox']['min'][1], b['bbox']['max'][1]-l1/2)
                g = float(row['G'])
                nipple = body('Block nipple', -l/2-g, -l/2)
                measurement = {'bodies': [steel, a, b, nipple]}
                values = split_measurements(measurement, 'Block', l)
                self.assertAlmostEqual(values['L'], l)
                self.assertAlmostEqual(values['L1'], l1)
                self.assertAlmostEqual(values['G'], g)
                self.assertNotIn('L', split_measurements({'bodies': [steel]}, 'Block', l))
                # Either inward or outward drift at either end must fail.
                for seal, field in ((a, 'min'), (b, 'max')):
                    for error in (-1, 1):
                        seal['bbox']['min'][1] += error
                        seal['bbox']['max'][1] += error
                        self.assertGreater(abs(split_measurements(measurement, 'Block', l)['L']-l), .005)
                        seal['bbox']['min'][1] -= error
                        seal['bbox']['max'][1] -= error

    def test_body_without_caps_fails_length_and_moved_screw_only_k2(self):
        part = parse('QEH15CAZAC')
        measurement = {'bodies': [body('Block', -19.9, 19.9)]}
        values = split_measurements(measurement, 'Block', 56.8)
        self.assertIs(next(r[0] for r in evaluate(part, values).rows if r[1] == 'L'), False)
        def cylinder(axis, origin):
            return {'cylinder': dict(axis=axis, origin=origin, radius=.6)}
        faces = [cylinder([0,0,1], [0,y,24]) for y in (-23.15,23.15)]
        faces += [cylinder([1,0,0], [17,y,18]) for y in (-23.4,23.4)]
        faces += [cylinder([0,1,0], [0,0,18.5])]
        before = block_port_measurements(part, measurement, faces)
        faces[2]['cylinder']['origin'][1] -= 1
        after = block_port_measurements(part, measurement, faces)
        self.assertEqual({k for k in before if abs(before[k]-after[k]) > .005}, {'K2'})
        # K2 follows observed steel ends, never a catalog-derived datum.
        measurement['bodies'][0]['bbox']['min'][1] -= .25
        self.assertNotEqual(block_port_measurements(part, measurement, faces)['K2'], after['K2'])

    def test_every_recipe_reuses_shared_accessories(self):
        for path in (ROOT/'parametric').glob('*/*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            for c in commands:
                p = c['params']
                if c['command'] != 'solid.box' or not p.get('body_name', '').startswith('Block') or ' ' in p['body_name']:
                    continue
                center = p['corner'][1].removesuffix('-steel_length/2')[1:-1]
                for expected in accessories(p['body_name'], center):
                    self.assertIn(expected, commands)
