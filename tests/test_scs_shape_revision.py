"""MISUMI counterbored collars, shape revision 2 (0.2.0): a saved collar keeps its closed round screw seats, a new one has the seats of 2019 US
p.337, d2 wide and open to the outside. No SolidCraft needed (tools/rebuild-check proves the same on saved designs)."""
import ast
import json
import re
import unittest
from pathlib import Path

from tests import rhai_reader, scs_seats, shape_revision as rev
from vendors.misumi.scs.collar.src.catalog import _rows, counterbored_samples, counterbored_selection
from vendors.misumi.scs.collar.src.check import evaluate_mounting, mounting_requirements, seat_observations

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT/'vendors/misumi/scs/collar'
SCSG50 = json.loads((Path(__file__).parent/'fixtures/scsg50_chamfer_replies.json').read_text())     # recorded on the released SCSG50-22
SIZES = {r['D'] + '-' + r['B']: r for r in _rows('counterbored')}
DESIGNS = {                       # design: (last configuration row, digest of the recipe of 0.1.0 to 0.1.2, seats)
    'scs-counterbored': ('50-22', '904598df0cb416e71341baa2fbe3751afec594bc6c117ab06f44655c7aa5a136', ('Left', 'Right')),
    'scs-three': ('40-18', '800ae4d4d4ac6fe1af20e6b23369a12911bb172e13ca95d46379236a73e4df9d', ('Left', 'Right', 'Top')),
}


def commands(design):
    return rev.commands('vendors/misumi/scs/collar/parametric/' + design)


def number(expression, values):
    """An expression of the recipe as SolidCraft calculates it: + - * / over parameters and numbers."""
    def go(n):
        if isinstance(n, ast.BinOp):
            a, b = go(n.left), go(n.right)
            return {ast.Add: a + b, ast.Sub: a - b, ast.Mult: a * b, ast.Div: a / b if b else None}[type(n.op)]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -go(n.operand)
        return float(values[n.id]) if isinstance(n, ast.Name) else float(n.value)
    return go(ast.parse(str(expression), mode='eval').body)


def suppressed(cmds, revision):
    """{feature: suppressed} as the recipe's rules set it at a revision."""
    def holds(c):
        if c['type'] == 'not':
            return not holds(c['condition'])
        assert (c['type'], c['parameter'], c['operator']) == ('parameter', 'shape_revision', 'ge'), c
        return revision >= int(c['expression'])
    out = {}
    for rule in [r for c in cmds if c['command'] == 'config.rule' for r in c['params']['rules']]:
        if holds(rule['condition']):
            assert rule['effect']['type'] == 'drive_suppression' and rule['effect']['feature'] not in out, rule
            out[rule['effect']['feature']] = rule['effect']['value']
    return out


def seat_rows(code, faces, edges):
    """{label: passed} of the checker's seat rows."""
    rows = evaluate_mounting(code, 'counterbored', seat_observations(faces, edges)).rows
    return {r[1]: r[0] for r in rows if r[1].startswith('d2 seat ')}


class ShapeRevision(unittest.TestCase):
    def test_revision_1_is_the_released_recipe(self):
        for design, (last, released, sides) in DESIGNS.items():
            cmds = commands(design)
            before = rev.released(cmds, last)
            for c in before:                                             # "0 mm" is the released 0
                if c['params'].get('name') == 'ClampClearance' and c['params']['base'][0] == '0 mm':
                    c['params']['base'][0] = 0
            self.assertEqual(rev.digest(before), released, design)
            openings = [f'Mount{s}SeatOpening' for s in sides]
            self.assertEqual([(c['command'], c['params'].get('name', c['params'].get('feature'))) for c in rev.added(cmds, last)],
                             [('solid.box', n) for n in openings] + [('timeline.suppress', n) for n in openings] + [('config.rule', None)])
            self.assertEqual(suppressed(cmds, 1), dict.fromkeys(openings, True))
            self.assertEqual(suppressed(cmds, 2), dict.fromkeys(openings, False))

    def test_the_clamp_screw_goes_in_from_the_right_in_revision_2(self):
        """p.337, seen from the screw seats (z = 0, so +X is on the left) with the slit down: head right, thread left. Revision 1 is its mirror image."""
        for design in DESIGNS:
            cmds = commands(design)
            for row in [c['params'] for c in cmds if c['command'] == 'config.row']:
                values = {k.removeprefix('param:'): v for k, v in row['values'].items()}
                half, y = float(SIZES[row['name']]['D1']) / 2, float(SIZES[row['name']]['Y'])
                span = {}
                for revision in (1, 2):
                    for c in rev.at(cmds, revision):
                        if c['command'] == 'solid.cylinder' and c['params'].get('axis') == 'X':
                            x = number(str(c['params']['base'][0]).replace(' mm', ''), values)
                            span[c['params']['name'], revision] = (x, x + number(c['params']['height'], values))
                for name, low, high in (('ClampClearance', 0, half + 1), ('ScrewHeadSeat', y, y + half + 1), ('ClampThread', -half, 0)):
                    for revision, want in ((1, (low, high)), (2, (-high, -low))):
                        for got, value in zip(span[name, revision], want):
                            self.assertAlmostEqual(got, value, delta=1e-12, msg=(design, row['name'], name, revision))

    def test_the_default_is_1_and_no_row_sets_the_parameter(self):
        for design in DESIGNS:
            cmds = commands(design)
            self.assertEqual([c['params']['expression'] for c in cmds if c['command'] == 'parameters.add'
                              and c['params']['name'] == 'shape_revision'], ['1'])
            self.assertNotIn('shape_revision', next(c for c in cmds if c['command'] == 'config.configure')['params']['params'])
            self.assertFalse([c for c in cmds if c['command'] == 'config.row' and 'param:shape_revision' in c['params']['values']])

    def test_revision_2_opens_every_seat_at_every_size(self):
        """Each cut starts at the hole axis, is d2 wide and t deep, and ends outside the collar. The recipe holds these as
        expressions over the table values, so SolidCraft moves no point to a rounded number."""
        seen = 0
        for design, (last, _, sides) in DESIGNS.items():
            cmds = commands(design)
            boxes = {c['params']['name']: c['params'] for c in rev.added(cmds, last) if c['command'] == 'solid.box'}
            for row in [c['params'] for c in cmds if c['command'] == 'config.row']:
                spec = SIZES[row['name']]
                values = {k.removeprefix('param:'): v for k, v in row['values'].items()}
                P, D1, d2, t = (float(spec[k]) for k in ('P', 'D1', 'd2', 't'))
                for side in sides:
                    with self.subTest(design=design, size=row['name'], side=side):
                        box = boxes[f'Mount{side}SeatOpening']; seen += 1
                        self.assertEqual(box['operation'], 'cut')
                        size = [number(box[k], values) for k in ('length', 'width', 'height')]
                        low = [number(v, values) for v in box['corner']]
                        high = [a + b for a, b in zip(low, size)]
                        out, across = (1, 0) if side == 'Top' else (0, 1)
                        near, far = (-high[out], -low[out]) if side == 'Left' else (low[out], high[out])
                        self.assertAlmostEqual(near, P / 2, delta=1e-12)
                        self.assertAlmostEqual(far, D1 / 2 + 1, delta=1e-12)
                        self.assertEqual((low[across], high[across]), (-d2 / 2, d2 / 2))
                        self.assertLess(low[2], 0)
                        self.assertAlmostEqual(high[2], t, delta=1e-12)
                        self.assertGreater(near, float(spec['D']) / 2)                         # clear of the bore
                        if side != 'Top':                                                     # clear of the clamp screw's head seat
                            self.assertGreater(float(spec['X']) - float(spec['R']), d2 / 2)
        self.assertEqual(seen, 27 * 2 + 16 * 3)

    def test_the_reader_passes_the_newest_revision(self):
        readers = rhai_reader.readers(GEN)
        for code in counterbored_samples():
            design = 'scs-three' if counterbored_selection(code)['holes'] == '3' else 'scs-counterbored'
            reply, refusal = readers[design].parse(code)
            self.assertIsNone(refusal)
            newest = max(re.findall(r"'shape_revision', 'operator': 'ge', 'expression': '(\d+)'", str(commands(design))), key=int)
            self.assertEqual(reply['parameters']['shape_revision'], newest, code)

    def test_the_checker_passes_open_seats_and_fails_the_released_ones(self):
        for code in counterbored_samples():
            spec = counterbored_selection(code)
            want = {f'd2 seat {what} {side}' for side in scs_seats.sides(spec) for what in ('walls', 'mouth')}
            for opened in (True, False):
                self.assertEqual(seat_rows(code, *scs_seats.seats(spec, opened)), dict.fromkeys(want, opened), code)

    def test_the_recorded_released_d50_fails_although_it_breaks_through(self):
        faces, edges = SCSG50['faces'], SCSG50['edges']
        self.assertEqual(set(seat_rows('SCSG50-22', faces, edges).values()), {False})
        for side in ('left', 'right'):
            mouth = seat_observations(faces, edges)['d2 seat mouth ' + side]
            self.assertAlmostEqual(mouth, 4.62, delta=.01)                                    # not the printed 17.5

    def test_one_seat_closed_or_too_narrow_fails_only_that_seat(self):
        for code in ('SCSG6-8', 'SCSGT40-18'):
            spec = counterbored_selection(code)
            narrow = dict(spec, d2=str(float(spec['d2']) - .2))
            for side in scs_seats.sides(spec):
                for other in ((spec, False), (narrow, True)):
                    parts = []
                    for good, bad in zip(scs_seats.seats(spec), scs_seats.seats(*other)):
                        def here(item):
                            p = item.get('mid') or item.get('centroid') or item['cylinder']['origin']
                            x, y = scs_seats.SIDES[side]
                            return p[0] * x + p[1] * y > abs(p[0] * y) + abs(p[1] * x) + 1e-7
                        parts.append([i for i in good if not here(i)] + [i for i in bad if here(i)])
                    failed = {label for label, passed in seat_rows(code, *parts).items() if not passed}
                    self.assertEqual(failed, {f'd2 seat walls {side}', f'd2 seat mouth {side}'}, (code, other[1]))

    def test_the_limits_are_the_printed_d2(self):
        for code in counterbored_samples():
            spec, bounds, _ = mounting_requirements(code, 'counterbored')
            for side in scs_seats.sides(spec):
                for what in ('walls', 'mouth'):
                    self.assertEqual(bounds[f'd2 seat {what} {side}'], (float(spec['d2']),) * 2)


if __name__ == '__main__':
    unittest.main()
