"""Flange steps: printed T, T1 and T2 per block, their features and their independent rows."""
import importlib
import json
from math import dist
from pathlib import Path
import unittest

from runtime.check import Rows
from runtime.table import read_csv

HG = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue')
CHECK = importlib.import_module('vendors.hiwin.hg.guideway.src.check')
ROOT = Path(__file__).resolve().parents[1]/'vendors/hiwin/hg/guideway'
BLOCKS = [r['key'] for r in read_csv(HG.DATA/'block-details.csv')]


def fixture(part, dt=0, dt1=0):
    """Full-length edges at the two sides of the block, as the cuts leave them."""
    b = part.block
    detail = next(r for r in read_csv(HG.DATA/'block-details.csv')
                  if r['key'] == part.series+part.size+part.load+part.mount)
    half, step = b['W']/2, HG.profile(part.series[2], b)['side_step']
    box = dict(min=[-b['L1']/2, -half, b['H1']], max=[b['L1']/2, half, b['H']])
    z_t = b['H']-float(detail['T'])-dt
    points = [(-half+step, z_t), (half-step, z_t), (-half, b['H']), (half, b['H'])]
    if part.series == 'HGW':
        z_t1 = b['H']-float(detail['T1'])-dt1
        points += [(-half+step, z_t1), (HG.profile('W', b)['body_width']/2, z_t1)]
    else:
        points += [(-half+step, b['H1']), (half, b['H1'])]
    edges = [dict(start=[box['min'][0], y, z], end=[box['max'][0], y, z],
                  mid=[0, y, z], length=b['L1']) for y, z in points]
    return box, edges


class FlangeTests(unittest.TestCase):
    def measure(self, part, box, edges):
        rows = Rows()
        CHECK.side_steps(rows, edges, part, box)
        return rows.rows

    def test_every_block_measures_T_and_flange_T1(self):
        for key in BLOCKS:
            part = HG.parse(key)
            with self.subTest(code=key):
                rows = self.measure(part, *fixture(part))
                self.assertEqual([r[1] for r in rows],
                                 ['block T side -1', 'block T side 1', 'block T1'] if part.series == 'HGW'
                                 else ['block T side -1', 'block T side 1'])
                self.assertTrue(all(r[0] is True for r in rows))
                self.assertTrue(any(r[0] is False for r in self.measure(part, *fixture(part, dt=.5))))
                if part.series == 'HGW':
                    self.assertTrue(any(r[0] is False for r in self.measure(part, *fixture(part, dt1=.5))))
                self.assertTrue(all(r[0] is False for r in self.measure(part, None, [])))

    def test_missing_opposite_recess_fails_independent_T_row(self):
        for key in BLOCKS:
            part = HG.parse(key)
            box, edges = fixture(part)
            middle = (box['min'][1]+box['max'][1])/2
            half = (box['max'][1]-box['min'][1])/2
            edges = [edge for edge in edges
                     if not .9*half < edge['start'][1]-middle < half-.005]
            with self.subTest(code=key):
                rows = self.measure(part, box, edges)
                self.assertTrue(rows[0][0])
                self.assertFalse(rows[1][0])

    def test_opposite_cut_mirrors_existing_recess_and_configuration(self):
        commands = json.loads((ROOT/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())['commands']
        by_name = {c['params'].get('name'): c['params'] for c in commands
                   if c['command'].startswith('solid.')}
        for name, original in by_name.items():
            if not name.endswith('_SideStep'):
                continue
            opposite = by_name[name+'Opposite']
            with self.subTest(feature=name):
                for field in ('length', 'width', 'height', 'targets', 'operation'):
                    self.assertEqual(original[field], opposite[field])
                self.assertEqual(opposite['corner'][1], 'block0_width/2-block0_side_step')
                for c in commands:
                    if c['command'] == 'config.row':
                        values = c['params']['values']
                        self.assertEqual(values['suppress:'+name], values['suppress:'+name+'Opposite'])

    def test_curved_and_short_step_boundaries_fail(self):
        for key in BLOCKS:
            part = HG.parse(key)
            for damage in ('midpoint', 'length', 'span'):
                with self.subTest(code=key, damage=damage):
                    box, edges = fixture(part)
                    for edge in edges:
                        if damage == 'midpoint':
                            edge['mid'][2] += .1
                        elif damage == 'length':
                            edge['length'] += .1
                        else:
                            edge['end'][0] -= .1
                            edge['mid'] = [(a+b)/2 for a, b in zip(edge['start'], edge['end'])]
                            edge['length'] = dist(edge['start'], edge['end'])
                    self.assertTrue(all(r[0] is False for r in self.measure(part, box, edges)))

    def test_mounting_depths_follow_the_printed_column(self):
        for row in read_csv(HG.DATA/'block-details.csv'):
            part = HG.parse(row['key'])
            if part.series != 'HGW':
                continue
            with self.subTest(code=row['key']):
                printed = row['T1'] if part.mount == 'A' else row['T2']
                self.assertEqual(part.block['M_depth'], float(printed))

    def test_cuts_fit_every_block(self):
        for key in BLOCKS:
            part = HG.parse(key)
            b, look = part.block, HG.profile(part.series[2], part.block)
            with self.subTest(code=key):
                self.assertTrue(0 < look['side_step'] < b['B1'])
                if part.series != 'HGW':
                    continue
                half, body = b['W']/2, look['body_width']/2
                relief, hole = look['relief_d']/2, b.get('hole_d', b['thread_size'])/2
                # T (side face) and T2 (boss) are separate faces: T exceeds T2 by 0.1 to 2 mm from size 45 up.
                self.assertLess(b['T'], b['T1'])
                self.assertLessEqual(b['M_depth'], b['T1'])
                self.assertLess(b['T1'], b['H']-b['H1'])
                self.assertLess(part.rail['WR']/2, body)
                self.assertLess(part.rail['WR']/2, look['end_width']/2)
                self.assertGreater(relief, hole)
                self.assertLess(b['B']/2+relief, half-look['side_step'])
                # The relief cuts into the body, so the cut is never empty.
                self.assertLess(b['B']/2-relief, body)
                self.assertGreater(b['B']/2-relief, part.rail['WR']/2)

    def test_flange_features_exist_in_every_flange_topology(self):
        commands = json.loads((ROOT/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())['commands']
        names = {c['params'].get('name') for c in commands}
        for topology in ('blockF', 'setRF', 'setTF'):
            prefix = 'g'+topology+'_block0_'
            expected = [prefix+n for n in ('SideStep', 'SideStepOpposite', 'Flange-1', 'Flange1', 'Relief1', 'Relief2', 'Relief3', 'Relief4')]
            self.assertTrue(set(expected) <= names, topology)
        for topology in ('blockS', 'setRS', 'setTS'):
            prefix = 'g'+topology+'_block0_'
            self.assertIn(prefix+'SideStep', names)
            self.assertIn(prefix+'SideStepOpposite', names)
            self.assertNotIn(prefix+'Flange-1', names)


if __name__ == '__main__':
    unittest.main()
