"""Catalog cap placement and separate top/side feature regressions."""
import csv
import json
from qe_recipe import commands as recipe_commands
from pathlib import Path
import unittest
from vendors.hiwin.qe.guideway.src.check import block_port_measurements
from vendors.hiwin.qe.guideway.src.guideway import parse

ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/qe/guideway'


class CapPorts(unittest.TestCase):
    def test_all_rows_fit_caps_and_each_block_has_eight_pockets(self):
        for path in (ROOT/'parametric').glob('*/*.recipe.json'):
            commands = recipe_commands(path.read_text())
            blocks = sum(c['command'] in ('solid.box', 'solid.extrude') and
                         c['params'].get('body_name', '').startswith('Block') and ' ' not in c['params']['body_name']
                         for c in commands)
            ports = [c['params'] for c in commands if c['command'] == 'solid.cylinder'
                     and any(n in c['params']['name'] for n in ('TopPort', 'SideScrew', 'EndPort'))]
            self.assertEqual(len(ports), blocks*8)
            for p in ports:
                if 'TopPort' in p['name']:
                    self.assertEqual(p['axis'], 'Z')
                    self.assertIn('top_offset', p['base'][1])
                    self.assertNotIn('side_offset', str(p))
                if 'SideScrew' in p['name']:
                    self.assertEqual(p['axis'], 'X')
                    self.assertIn('steel_length/2+side_offset', p['base'][1])
            for c in commands:
                if c['command'] != 'config.row':
                    continue
                v = {k[6:]: float(x) for k, x in c['params']['values'].items()
                     if k.startswith('param:')}
                for y in (v['mount_length']/2+v['top_offset'],
                          v['steel_length']/2+v['side_offset']):
                    self.assertGreater(y-.6, v['steel_length']/2)
                    self.assertLess(y+.6, v['block_length']/2)
                for h in ('side_height', 'end_height'):
                    self.assertGreater(v['assembly_height']-v[h]-.6, v['rail_height'])

    def test_independent_axes_and_worst_end(self):
        part = parse('QEH15CAZAC')
        measurement = dict(bodies=[dict(closed=True, bbox=dict(
            min=[-17, -19.9, 4], max=[17, 19.9, 24]))])
        def face(axis, xyz):
            return dict(cylinder=dict(axis=axis, origin=xyz, radius=.6))
        faces = [face([0, 0, 1], [0, y, 24]) for y in (-23.15, 23.15)]
        faces += [face([1, 0, 0], [17, y, 18]) for y in (-23.4, 23.4)]
        faces += [face([0, 1, 0], [0, 29.8, 18.5])]
        actual = block_port_measurements(part, measurement, faces)
        for k,v in dict(K1=10.15, K2=3.5, H2=5.5, H3=6).items():
            self.assertAlmostEqual(actual[k], v)
        faces[0]['cylinder']['origin'][1] -= 1
        self.assertAlmostEqual(block_port_measurements(part, measurement, faces)['K1'], 11.15)
        self.assertNotIn('K1', block_port_measurements(part, measurement, faces[1:]))
