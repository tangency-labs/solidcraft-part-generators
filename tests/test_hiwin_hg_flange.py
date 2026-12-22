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


def fixture(part, dt=0, dt1=0, sides=(1,)):
    """Full-length edges at the two sides of the block, as the cuts leave them.

    `sides` are the Y signs with the side step: (1,) as drawn (+Y is the left seen from the nipple end),
    (1, -1) as first released, (-1,) mirrored, () none. A side without the step shows its chamfer edges.
    """
    b = part.block
    detail = next(r for r in read_csv(HG.DATA/'block-details.csv')
                  if r['key'] == part.series+part.size+part.load+part.mount)
    half, step = b['W']/2, HG.profile(part.series[2], b)['side_step']
    chamfer = .025*b['W']
    box = dict(min=[-b['L1']/2, -half, b['H1']], max=[b['L1']/2, half, b['H']])
    z_t = b['H']-float(detail['T'])-dt
    z_low = b['H']-float(detail['T1'])-dt1 if part.series == 'HGW' else b['H1']
    points = []
    for side in (1, -1):
        if side in sides:
            # The step face meets the underside inside the flange edge.
            points += [(side*(half-step), z_t), (side*half, z_t), (side*(half-step), z_low)]
        else:
            points += [(side*(half-chamfer), b['H']), (side*half, b['H']-chamfer)]
            if part.series == 'HGW':
                points.append((side*half, z_low))
            else:
                points += [(side*(half-chamfer), b['H1']), (side*half, b['H1']+chamfer)]
    edges = [dict(start=[box['min'][0], y, z], end=[box['max'][0], y, z],
                  mid=[0, y, z], length=b['L1']) for y, z in points]
    return box, edges


LEFT, RIGHT = 'block T, left side seen from the nipple end (+Y)', 'steps on the right side seen from the nipple end (-Y)'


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
                                 [LEFT, RIGHT, 'block T1'] if part.series == 'HGW'
                                 else [LEFT, RIGHT])
                self.assertTrue(all(r[0] is True for r in rows))
                self.assertTrue(any(r[0] is False for r in self.measure(part, *fixture(part, dt=.5))))
                if part.series == 'HGW':
                    self.assertTrue(any(r[0] is False for r in self.measure(part, *fixture(part, dt1=.5))))
                self.assertTrue(all(r[0] is False for r in self.measure(part, None, [])))

    def test_split_boundaries_and_competing_bottom_edges(self):
        for key in BLOCKS:
            part = HG.parse(key)
            box, edges = fixture(part)
            split = []
            for edge in edges:
                a, b = edge['start'], edge['end']
                m = edge['mid']
                for start, end in ((a, m), (m, b)):
                    split.append(dict(start=start, end=end,
                                      mid=[(x+y)/2 for x, y in zip(start, end)],
                                      length=dist(start, end)))
            # The inner body's bottom and tunnel roof are also longitudinal.
            for y in (-part.rail['WR']/2, part.rail['WR']/2):
                for z in (part.block['H1'], part.rail['HR']):
                    a = [box['min'][0], y, z]
                    b = [box['max'][0], y, z]
                    split.append(dict(start=a, end=b, mid=[0, y, z], length=dist(a, b)))
            with self.subTest(code=key):
                self.assertTrue(all(r[0] is True for r in self.measure(part, box, split[::-1])))
                # A plausible extra outer boundary must not hide ambiguity.
                a = [box['min'][0], edges[0]['start'][1], part.block['H']-.1]
                b = [box['max'][0], a[1], a[2]]
                split.append(dict(start=a, end=b, mid=[0, a[1], a[2]], length=dist(a, b)))
                a, b = list(a), list(b)
                for e in (a, b):
                    e[1] = part.block['W']/2
                split.append(dict(start=a, end=b, mid=[0, a[1], a[2]], length=dist(a, b)))
                self.assertFalse(self.measure(part, box, split)[0][0])

    def test_each_flange_underside_is_required_without_catalog_selection(self):
        for key in BLOCKS:
            part = HG.parse(key)
            if part.series != 'HGW':
                continue
            box, edges = fixture(part)
            underside = part.block['H']-part.block['T1']
            for side in (-1, 1):
                damaged = [e for e in edges if not
                           (e['start'][1]*side > 0 and
                            abs(e['start'][2]-underside) < 1e-6)]
                # A lower body-bottom edge used to become the candidate when
                # the true flange boundary disappeared.
                y = side*HG.profile('W', part.block)['body_width']/2
                a, b = [box['min'][0], y, part.block['H1']], [box['max'][0], y, part.block['H1']]
                damaged.append(dict(start=a, end=b, mid=[0, y, a[2]], length=dist(a, b)))
                with self.subTest(code=key, side=side):
                    self.assertFalse(self.measure(part, box, damaged)[-1][0])

    def test_the_released_the_mirrored_and_no_step_fail(self):
        for key in BLOCKS:
            part = HG.parse(key)
            for name, sides, failing in (('released', (1, -1), {RIGHT}), ('mirrored', (-1,), {LEFT, RIGHT}),
                                         ('none', (), {LEFT})):
                with self.subTest(code=key, shape=name):
                    rows = self.measure(part, *fixture(part, sides=sides))
                    failed = {r[1] for r in rows if not r[0]}
                    self.assertEqual(failed - {'block T1'}, failing)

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

    def test_through_holes_remove_steel_below_the_sloped_underside(self):
        commands = json.loads((ROOT/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())['commands']
        holes = [c['params'] for c in commands if c['command'] == 'solid.cylinder'
                 and 'MountingHoles' in c['params']['name']
                 and any(t.endswith('F_Block1') for t in c['params']['targets'])]
        self.assertEqual(len(holes), 12)
        for key in BLOCKS:
            part = HG.parse(key)
            if part.series != 'HGW':
                continue
            b = part.block
            values = dict(block0_top=b['H'], block0_bottom=b['H1'],
                          block0_centre=0, block0_spacing_b=b['B'],
                          block0_spacing_c=b['C'])
            for hole in holes:
                base = eval(hole['base'][2], {'__builtins__': {}}, values)
                height = eval(hole['height'], {'__builtins__': {}}, values)
                self.assertLessEqual(base, b['H1']+1e-9)
                self.assertGreaterEqual(base+height, b['H']-1e-9)


if __name__ == '__main__':
    unittest.main()
