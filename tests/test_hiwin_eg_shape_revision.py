"""HIWIN EG, shape revision 2 (0.2.0): a saved part keeps the released shape; a new EGW-SA/CA block is tapped through the flange (T1, S15 p.58) and a new
size-20 rail has the drawn waist (p.46). No SolidCraft needed (tools/rebuild-check proves the same on saved designs)."""
import copy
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
# Rows of the released recipe that 0.2.1 corrects, {row: {value: (as released, now)}}; None = the released row did not set it.
S15 = {'corner_run': (None, '0.991655'), 'corner_drop': (None, '1.049991'),
       'bottom_corner_run': (None, '1.062375'), 'bottom_corner_drop': (None, '1.124871')}        # what these two rows had by inheritance, now written
CORRECTED = {
    'EGW15CB1R160': {'grease_drop': ('7.5', '5.5')}, 'EGW15CBZAP': {'grease_drop': ('7.5', '5.5')},
    'EGW15CB1R160_H': {'grease_drop': ('7.5', '5.5'), **S15}, 'EGW15CBZAP_H': {'grease_drop': ('7.5', '5.5')},
    'EGH20CA2R1000ZAH_H': {'corner_run': (None, '1.224986'), 'corner_drop': (None, '1.184606'),
                      'bottom_corner_run': (None, '1.312345'), 'bottom_corner_drop': (None, '1.269085')},
    'EGH25SA2R460ZBP_H': {'corner_run': (None, '1.399984'), 'corner_drop': (None, '1.399989'),
                      'bottom_corner_run': (None, '1.499823'), 'bottom_corner_drop': (None, '1.499828')},
    'EGH30CA1R640Z0C_H': {'corner_run': (None, '1.749980'), 'corner_drop': (None, '1.723063'),
                      'bottom_corner_run': (None, '1.874779'), 'bottom_corner_drop': (None, '1.845942')},
    'EGH35CA1R840ZAP_H': {'corner_run': (None, '2.041643'), 'corner_drop': (None, '1.992291'),
                      'bottom_corner_run': (None, '2.187242'), 'bottom_corner_drop': (None, '2.134371')},
    'EGH20CA_H': {'corner_run': (None, '1.224986'), 'corner_drop': (None, '1.184606'),
                      'bottom_corner_run': (None, '1.312345'), 'bottom_corner_drop': (None, '1.269085')},
    'EGW20SA1R500_H': S15,
}
# The code readers a saved part can come from: hiwin.eg.guideway v0.1.0, v0.1.1 and v0.2.0, and the current one.
READERS = ('6d24895e0899aec047dd7b45a6cbcb32ff57d233', '005a1eab39d2d9f3613f10f4ecf815a7961462d1',
           'e98eb657df811532a26b02e26c7453dee1d9d18d', None)
NEW = ('rail_waist', 'pocket_d', 'pocket_blocks', 'pocket_pairs', 'ledge_t', 'ledge_blocks')   # parameters that came with revision 2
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
        undone = 0
        for c in released:
            if c['command'] != 'config.row':
                continue
            values = c['params']['values']
            for name, (before, now) in CORRECTED.get(c['params']['name'], {}).items():
                self.assertEqual(values['param:'+name], now)
                if before is None:
                    del values['param:'+name]
                else:
                    values['param:'+name] = before
                undone += 1
        self.assertEqual(undone, sum(map(len, CORRECTED.values())))
        self.assertEqual(rev.digest(released), RELEASED)                    # with the corrections undone, not one other value differs
        self.assertFalse(re.findall('|'.join(NEW + ('shape_revision',)), str(released)))      # nothing in it reads a new parameter

    def test_a_code_sends_every_value_that_a_corrected_row_changes(self):
        """A part inserted by code sends its own value for everything that differs between the released rows and the corrected ones,
        also where a row only inherits the change, so the part does not move."""
        def resolved(cmds):
            rows = {}
            for c in cmds:
                if c['command'] == 'config.row':
                    rows[c['params']['name']] = {**rows.get(c['params'].get('from'), {}), **c['params']['values']}
            return rows
        now = resolved(self.cmds)
        undone = [copy.deepcopy(c) for c in self.cmds]
        for c in undone:
            if c['command'] == 'config.row':
                for name, (before, _) in CORRECTED.get(c['params']['name'], {}).items():
                    if before is None:
                        del c['params']['values']['param:'+name]
                    else:
                        c['params']['values']['param:'+name] = before
        was = resolved(undone)
        changed = {row: {k.removeprefix('param:') for k, v in values.items()
                         if float(was[row].get(k, self.defaults[k.removeprefix('param:')])) != float(v)}
                   for row, values in ((r, {k: v for k, v in now[r].items() if k.startswith('param:')}) for r in now)}
        codes = [f'EGR{s}R1000' for s in T]
        codes += [f'EG{k}{s}{load}{m}{n}' for s in T for k, m in (('H', 'A'), ('W', 'A'), ('W', 'B')) for load in 'SC'
                  for n in ('', '1R1000', '2R1000')]
        for commit in READERS:
            with self.subTest(reader=commit):
                if commit and not hiwin_rhai.has_commit(commit):
                    self.skipTest('this checkout does not have the released commit')
                folder = hiwin_rhai.released('vendors/hiwin/eg/guideway', commit) if commit else GEN
                for code in codes:
                    reply, refusal = hiwin_rhai.read(folder, code)
                    self.assertIsNone(refusal, code)
                    self.assertLessEqual(changed[reply['configuration']], set(reply['parameters']), code)

    def test_the_default_is_1_and_no_row_sets_a_new_parameter(self):
        self.assertEqual(self.defaults['shape_revision'], '1')
        configured = next(c for c in self.cmds if c['command'] == 'config.configure')['params']['params']
        self.assertFalse(set(configured) & {'shape_revision', *NEW})
        self.assertFalse([c for c in self.cmds if c['command'] == 'config.row' and {f'param:{p}' for p in ('shape_revision', *NEW)} & set(c['params']['values'])])

    def test_every_added_feature_is_a_cut_that_revision_1_keeps_off(self):
        added = rev.added(self.cmds, LAST)
        pockets = [c['params'] for c in added if c['command'] == 'solid.cylinder']
        steps = [c['params'] for c in added if c['command'] == 'solid.extrude']
        features = pockets+steps
        self.assertEqual([p['operation'] for p in features], ['cut']*len(features))
        self.assertEqual({c['command'] for c in added}, {'config.activate', 'solid.cylinder', 'sketch.create', 'sketch.line', 'sketch.finish',
                                                         'solid.extrude', 'timeline.suppress', 'config.rule'})
        self.assertEqual([c['params'] for c in added if c['command'] == 'timeline.suppress'], [{'feature': p['name'], 'suppressed': True} for p in features])
        rules = next(c for c in added if c['command'] == 'config.rule')['params']['rules']
        for values in ({'shape_revision': 1, 'pocket_blocks': 2, 'pocket_pairs': 2, 'ledge_blocks': 2}, {**self.defaults, 'shape_revision': 2}):
            on = [r['effect'] for r in rules if holds(r['condition'], values)]
            self.assertEqual(on, [{'type': 'drive_suppression', 'feature': p['name'], 'value': True} for p in features])

    def test_a_flange_block_gets_the_left_step_at_the_printed_t(self):
        for code, blocks, t in (('EGW25CA', 1, 7.5), ('EGW35SA2R1000', 2, 10), ('EGH25CA', 0, 8)):
            with self.subTest(code=code):
                sent = read(code)['parameters']
                self.assertEqual(mm(sent['ledge_t']), t)
                self.assertEqual(int(sent.get('ledge_blocks', 0)), blocks)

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

    def test_missing_walls_and_step_faces_fail(self):
        rows = self.rows('EGW35SA', lambda *a: [])
        self.assertEqual([r[0] for r in rows if 'thread depth T1' in r[1]], [False, False])
        self.assertEqual([r[0] for r in rows if r[1] == 'Block 1 T, left side seen from the nipple end (+Y)'], [False])


class SideStep(unittest.TestCase):
    """0.2.2 and 0.2.3, in the same revision 2: a block steps in only on the left side seen from the grease nipple end, at the printed T (pp.57-59)."""

    def points(self, revision):
        cmds = rev.at(rev.commands(DESIGN), revision)
        return [c['params']['points'] for c in cmds if c['command'] == 'sketch.line'
                and 'bottom_corner_run' in str(c['params']['points'])]

    def test_the_right_wall_goes_straight_and_the_left_step_moves_to_t(self):
        old, new = self.points(1), self.points(2)
        self.assertEqual(len(old), 2)
        for before, after in zip(old, new):
            self.assertEqual(len(before), len(after))
            moved = [(a, b) for a, b in zip(before, after) if a != b]
            self.assertEqual(len(moved), 4)
            self.assertEqual([b[0] for a, b in moved if a[0].startswith('-')], ['-block_w/2']*2)
            self.assertEqual([b[1] for a, b in moved if not a[0].startswith('-')],
                             ['block_h-ledge_t-block_w*0.4028/64.4233', 'block_h-ledge_t'])

    def test_the_flange_step_starts_at_t_on_the_left(self):
        cuts = [c['params'] for c in rev.commands(DESIGN) if c['command'] == 'sketch.line'
                and 'ledge_t' in str(c['params']['points']) and 'block_w/2+1' in str(c['params']['points'])]
        self.assertEqual(len(cuts), 2)
        for cut in cuts:
            self.assertEqual(cut['points'][2:], [['block_w/2+1', 'block_h-ledge_t+1'],
                                                 ['block_w/2-block_w*0.894/93.2313', 'block_h-ledge_t-block_w*0.894/93.2313']])

    def test_the_checker_wants_the_left_step_only(self):
        lo, hi = [0, -21, 6], [50, 21, 30]
        step = 42*check.STEP_RATIO

        def faces(*sides):
            chamfers = [dict(plane_normal=[0, s*.7, -.7], centroid=[25, s*20.5, 6.5]) for s in (1, -1)]
            return chamfers+[dict(plane_normal=[0, s*.707, -.707], centroid=[25, s*(21-step/2), 22]) for s in sides]
        for name, sides, left, right in (('drawn', (1,), [(step, 22+step/2)], 0), ('released', (1, -1), [(step, 22+step/2)], 1),
                                         ('mirrored', (-1,), [], 1), ('none', (), [], 0)):
            with self.subTest(shape=name):
                got_left, got_right = check.side_steps(faces(*sides), lo, hi)
                self.assertEqual((len(got_left), got_right), (len(left), right))
                for a, b in zip(got_left, left):
                    self.assertAlmostEqual(a[0], b[0])
                    self.assertAlmostEqual(a[1], b[1])
        self.assertEqual(check.side_steps([], lo, hi), (None, None))


if __name__ == '__main__':
    unittest.main()
