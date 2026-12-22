"""HIWIN EG, shape revision 2 (0.2.0): a saved part keeps the released shape; a new EGW-SA/CA block is tapped through the flange (T1, S15 p.58) and a new
size-20 rail has the drawn waist (p.46). No SolidCraft needed (tools/rebuild-check proves the same on saved designs)."""
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from tests import hiwin_rhai, shape_revision as rev
from vendors.hiwin.eg.guideway.src import catalogue, check, proof

GEN = Path(__file__).resolve().parents[1]/'vendors/hiwin/eg/guideway'
DESIGN = 'vendors/hiwin/eg/guideway/parametric/eg-guideway'
LAST = 'EGW20SA1R500_H'                                                             # the last configuration row of the released recipe
RELEASED = '18943ca8206da3e6a133250af5e5758d184aadb4275b7779636a7c8f474b3edc'       # the recipe of 0.1.0 to 0.1.2
NEW = ('rail_waist', 'pocket_d', 'pocket_blocks', 'pocket_pairs')                   # parameters that came with revision 2
T = {'15': 5, '20': 7, '25': 7.5, '30': 7, '35': 10}                                # S15 p.58 column T: the ledge on the side face
T1 = {'15': 7, '20': 9, '25': 10, '30': 10, '35': 13}                               # column T1: the flange, and the end of the drawn thread


def mm(text):
    return float(text.removesuffix(' mm'))


def read(code):
    reply, refusal = hiwin_rhai.read(GEN, code)
    if refusal:
        raise AssertionError(f'{code} is refused: {refusal}')
    return reply


def holds(condition, values):
    """Whether a rule condition of the recipe is true for the reader's parameters."""
    if condition['type'] == 'all':
        return all(holds(c, values) for c in condition['conditions'])
    if condition['type'] == 'not':
        return not holds(condition['condition'], values)
    assert condition['operator'] == 'ge', condition
    return float(values[condition['parameter']]) >= float(condition['expression'])


def wall(x, y, radius, top, bottom):
    return {'cylinder': {'axis': [0, 0, 1], 'origin': [x, y, bottom], 'radius': radius}, 'centroid': [x, y, (top+bottom)/2]}


class ShapeRevision(unittest.TestCase):
    def setUp(self):
        self.cmds = rev.commands(DESIGN)
        self.defaults = {c['params']['name']: c['params']['expression'] for c in self.cmds if c['command'] == 'parameters.add'}

    def test_revision_1_is_the_released_recipe(self):
        released = rev.released(self.cmds, LAST, NEW)
        self.assertEqual(rev.digest(released), RELEASED)
        self.assertFalse(re.findall('|'.join(NEW + ('shape_revision',)), str(released)))      # nothing in it reads a new parameter

    def test_the_default_is_1_and_no_row_sets_a_new_parameter(self):
        self.assertEqual(self.defaults['shape_revision'], '1')
        configured = next(c for c in self.cmds if c['command'] == 'config.configure')['params']['params']
        self.assertFalse(set(configured) & {'shape_revision', *NEW})
        self.assertFalse([c for c in self.cmds if c['command'] == 'config.row' and {f'param:{p}' for p in ('shape_revision', *NEW)} & set(c['params']['values'])])

    def test_every_added_feature_is_a_pocket_that_revision_1_keeps_off(self):
        added = rev.added(self.cmds, LAST)
        pockets = [c['params'] for c in added if c['command'] == 'solid.cylinder']
        self.assertEqual({c['command'] for c in added}, {'config.activate', 'solid.cylinder', 'timeline.suppress', 'config.rule'})
        self.assertEqual([c['params'] for c in added if c['command'] == 'timeline.suppress'], [{'feature': p['name'], 'suppressed': True} for p in pockets])
        rules = next(c for c in added if c['command'] == 'config.rule')['params']['rules']
        for values in ({'shape_revision': 1, 'pocket_blocks': 2, 'pocket_pairs': 2}, {**self.defaults, 'shape_revision': 2}):
            on = [r['effect'] for r in rules if holds(r['condition'], values)]
            self.assertEqual(on, [{'type': 'drive_suppression', 'feature': p['name'], 'value': True} for p in pockets])

    def drilled(self, code):
        """The pockets that revision 2 cuts for a code: (body, x, y, diameter, bottom, top)."""
        reply = read(code)
        values = {**self.defaults, **{k: v.removesuffix(' mm') for k, v in reply['parameters'].items()}}
        added = rev.added(self.cmds, LAST)
        rules = next(c for c in added if c['command'] == 'config.rule')['params']['rules']
        off = {r['effect']['feature']: r['effect']['value'] for r in rules if holds(r['condition'], values)}
        env = {k: float(v) for k, v in values.items() if re.fullmatch(r'-?[0-9.]+', v)}
        out = []
        for p in (c['params'] for c in added if c['command'] == 'solid.cylinder'):
            if not off[p['name']]:
                x, y, z = (eval(e, {'__builtins__': {}}, env) for e in p['base'])
                out.append((p['targets'][0], x, y, eval(p['diameter'], {'__builtins__': {}}, env), z, z+eval(p['height'], {'__builtins__': {}}, env)))
        return out

    def test_revision_2_taps_every_flange_hole_through_to_t1(self):
        for size in catalogue.SIZES:
            for load, count in (('S', 1), ('C', 1), ('S', 2), ('C', 2)):
                code = f'EGW{size}{load}A' + (f'{count}R1000' if count == 2 else '')
                with self.subTest(code=code):
                    part, given = catalogue.parse(code), read(code)['parameters']
                    b = part.block
                    self.assertEqual(b['M_depth'], T1[size])
                    self.assertEqual(given['shape_revision'], '2')
                    self.assertAlmostEqual(mm(given['hole_depth']), b['H']-b['H1'])          # the bore leaves the block
                    pockets = self.drilled(code)
                    self.assertEqual(len(pockets), count*b['n_holes'])
                    self.assertEqual(len({p[:3] for p in pockets}), len(pockets))
                    self.assertEqual({p[0] for p in pockets}, {f'Block {i+1}' for i in range(count)})
                    for _, x, y, diameter, bottom, top in pockets:
                        self.assertAlmostEqual(b['H']-top, T1[size])                         # what is left of the bore is the thread
                        self.assertLess(bottom, b['H1'])
                        self.assertAlmostEqual(diameter, 1.375*float(b['M'][1:]))
                        self.assertAlmostEqual(abs(y), b['B']/2)
                        centers = [mm(given[f'centre{i+1}']) for i in range(count)]
                        self.assertAlmostEqual(min(abs(x-c) for c in centers), (b['C'] or 0)/2)

    def test_other_blocks_and_rails_get_no_pocket(self):
        for code in ('EGH20CA', 'EGH25SA2R460ZBP', 'EGW25CB', 'EGW35CB2R1000ZBH'):
            self.assertEqual(self.drilled(code), [], code)
        self.assertEqual(self.drilled('EGR25R640'), [])

    def test_pocket_stays_clear_of_the_rail_channel_and_inside_the_steel_ends(self):
        for size in catalogue.SIZES:
            for load in 'SC':
                b, r = catalogue.parse(f'EGW{size}{load}A').block, catalogue.RAILS[size]
                radius = 1.375*float(b['M'][1:])/2
                channel = max(abs(x) for x, _ in proof.recipe_profile('block1RailChannelSketch', r['WR'], r['HR']))
                self.assertGreater(b['B']/2-radius, channel)
                self.assertGreater(b['L1']/2, (b['C'] or 0)/2+radius)

    def test_the_size_20_rail_has_the_drawn_waist_and_the_others_keep_theirs(self):
        def waist(points, HR):
            return 2*min(x for x, z in points if x > 0 and .3*HR < z < .7*HR)
        for size, r in catalogue.RAILS.items():
            points = proof.recipe_profile('RailEnvelopeSketch', r['WR'], r['HR'])
            self.assertAlmostEqual(waist(points, r['HR']), 15.0 if size == '20' else r['WR']*16.39996/23, places=6)
            for code in (f'EGR{size}R640', f'EGH{size}CA1R640'):
                given = read(code)['parameters']
                self.assertEqual(given['shape_revision'], '2')
                self.assertEqual(mm(given['rail_waist']) if 'rail_waist' in given else None, 15.0 if size == '20' else None)
        self.assertEqual(self.defaults['rail_waist'], 'rail_w*16.39996/23')


class ThreadDepthCheck(unittest.TestCase):
    """The checker measures the thread from the wall of the bore, so it passes revision 2 only."""

    def rows(self, code, shape):
        part = catalogue.parse(code)
        b, top = part.block, part.block['H']
        xs = [0] if part.load == 'S' else [-b['C']/2, b['C']/2]
        faces = []
        for x in xs:
            for y in (-b['B']/2, b['B']/2):
                faces += shape(x, y, float(b['M'][1:])/2, top, b['H1'], T[part.size], T1[part.size])
        box = {'min': [-b['L1']/2, -b['W']/2, b['H1']], 'max': [b['L1']/2, b['W']/2, top]}
        with patch.object(check, 'run_measure', return_value=[{'bodies': [{'name': 'Block 1', 'bbox': box}]}, {'faces': faces}]):
            return check.check(part, None, None).rows

    def verdicts(self, code, shape):
        rows = self.rows(code, shape)
        depth = [r[0] for r in rows if 'thread depth T1' in r[1]]
        self.assertEqual(len(depth), catalogue.parse(code).block['n_holes'])
        self.assertEqual([r[0] for r in rows if 'mounting hole count' in r[1]], [True])
        self.assertEqual({r[0] for r in rows if 'mounting diameter' in r[1] or 'mounting center' in r[1]}, {True})
        return set(depth), [r[0] for r in rows if 'open into a pocket' in r[1]]

    def test_verdict_for_every_size(self):
        def corrected(x, y, r, top, bottom, t, t1):
            return [wall(x, y, r, top, top-t1), wall(x, y, 1.375*r, top-t1, bottom)]
        def split(x, y, r, top, bottom, t, t1):
            return [wall(x, y, r, top, top-t1)]*2+[wall(x, y, 1.375*r, top-t1, bottom)]
        def released(x, y, r, top, bottom, t, t1):
            return [wall(x, y, r, top, top-t)]
        def no_pocket(x, y, r, top, bottom, t, t1):
            return [wall(x, y, r, top, bottom)]
        def pocket_too_high(x, y, r, top, bottom, t, t1):
            return [wall(x, y, r, top, top-t), wall(x, y, 1.375*r, top-t, bottom)]
        for size in catalogue.SIZES:
            for load in 'SC':
                for shape, want in ((corrected, ({True}, [True])), (split, ({True}, [True])), (released, ({False}, [False])),
                                    (no_pocket, ({False}, [False])), (pocket_too_high, ({False}, [True]))):
                    with self.subTest(size=size, load=load, shape=shape.__name__):
                        self.assertEqual(self.verdicts(f'EGW{size}{load}A', shape), want)

    def test_the_flat_end_of_the_bore_gives_the_exact_depth(self):
        from vendors.hiwin.eg.guideway.src.check import flange_threads
        def flat(z): return {'plane_normal': [0, 0, -1], 'centroid': [0, 0, z]}
        bore = dict(wall(0, 0, 4, 36, 26), centroid=[0, 0, 31.0038])          # as measured on EGW30CA: 9.9924 instead of 10
        pocket = wall(0, 0, 6, 26, 5)
        depth = lambda *faces: flange_threads([bore, pocket, *faces], 36)[0]['depth']
        self.assertAlmostEqual(depth(flat(26), flat(5)), 10, 9)
        self.assertAlmostEqual(depth(flat(5)), 9.9924, 9)                     # no flat end near it: the wall's own depth
        self.assertAlmostEqual(depth(flat(26.05), flat(5)), 9.9924, 9)        # a face 0.05 away is not the end of this bore

    def test_missing_walls_fail_and_t_is_a_declared_gap(self):
        rows = self.rows('EGW35SA', lambda *a: [])
        self.assertEqual([r[0] for r in rows if 'thread depth T1' in r[1]], [False, False])
        self.assertEqual([r[0] for r in rows if r[1] == 'Block T'], [check.GAP])


if __name__ == '__main__':
    unittest.main()
