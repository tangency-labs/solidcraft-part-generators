"""MISUMI lead screws with stepped ends: the printed values, the check, the recipe and the two code readers."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.mts.lead-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/lead-screw'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['lead-screw']
RECIPE = json.loads((PKG / 'lead-screw.recipe.json').read_text())['commands']
K, A, B = 'MTSRK16-456-F37-R10-T20-Q12-S10-E9', 'MTSWKA16-456-F37-R10-T20-Q12-S10-E9-X150', 'MTSBWKB20-582-F10-E10-G15-V12-S25-R15-X200'

# 2019 US p.826, typed from the page: D -> pitch, shortest L, longest L, the R, Q and V diameters.
PRINTED = {12: (2, 80, 1000, '7 8 9'), 14: (3, 80, 1000, '8 9 10'), 16: (3, 100, 1200, '9 10 12'), 18: (4, 150, 1200, '9 10 12'),
           20: (4, 150, 1200, '10 12 14 15'), 22: (5, 150, 1200, '10 12 14 15'), 25: (5, 150, 1200, '12 14 15 16 17'),
           28: (5, 150, 1200, '14 15 16 17 20'), 32: (6, 200, 1200, '14 15 16 17 20 25'), 36: (6, 200, 1200, '17 20 25'),
           40: (6, 200, 1200, '20 25 30'), 50: (8, 200, 1200, '25 30 35 40')}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READER.parse(code)[0]['properties']['part_number'], None


def outline(code, signed=False, **changed):
    """Corner points and R0.3 arcs of the recipe's own profile, with the row and parameters the reader gives for `code`: [(x, r)], arcs."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])['values']
    values.update({k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')})
    values.update({k: v for k, v in reply['parameters'].items() if k in values})
    values.update(changed)
    numbers = {k: float(v) for k, v in values.items()}
    at = lambda p: tuple(eval(str(v), {'__builtins__': {}, 'sqrt': math.sqrt}, numbers) for v in p)
    first = next(i for i, c in enumerate(RECIPE) if c['command'] == 'sketch.create')
    pieces = []
    for c in RECIPE[first + 1:]:
        if c['command'] == 'sketch.finish':
            break
        p = c['params']
        pieces.append(('line', *map(at, p['points'])) if c['command'] == 'sketch.line' else ('arc', at(p['start']), at(p['end']), at(p['through'])))
    for one, other in zip(pieces, pieces[1:] + pieces[:1]):
        assert math.dist(one[2], other[1]) < 1e-9, 'the profile is not closed'
        assert math.dist(one[1], one[2]) > 1e-6, 'zero-length piece'
    # The B types draw the profile below the axis (turned half a turn); the revolved solid is the same.
    return pieces if signed else [(kind, *((x, abs(y)) for x, y in points)) for kind, *points in pieces]


def measured(pieces, thread, number, mirror=None):
    """inspect.measure, model.faces, model.edges and component.metadata of the profile revolved about X."""
    flip = (lambda x: mirror - x) if mirror is not None else (lambda x: x)
    faces, edges, volume, corners = [], [], 0.0, set()
    for kind, a, b, *through in pieces:
        corners |= {a, b}
        if kind == 'arc':                        # exact volume below a concave quarter circle whose center lies outside
            r, (x0, x1) = abs(b[1] - a[1]), (a[0], b[0])
            foot, sign = min(a[1], b[1]), 1 if x1 > x0 else -1
            mid = foot + r                       # radius of the arc's center
            volume += sign * math.pi * (mid * mid * r - 2 * mid * math.pi * r * r / 4 + r ** 3 * 2 / 3)
            center = (a[0] if a[1] == foot else b[0], mid)
            assert abs(math.dist(center, through[0]) - r) < 1e-9 and through[0][1] < mid, 'the arc bulges the wrong way'
            continue
        volume += (b[0] - a[0]) * math.pi * a[1] ** 2 if a[1] == b[1] else 0
        if a[1] == b[1] and a[1] > 0:
            faces.append({'cylinder': {'radius': a[1], 'origin': [flip(a[0]), 0, 0], 'axis': [1, 0, 0]}, 'plane_normal': None})
        elif a[0] == b[0]:
            faces.append({'plane_normal': [1, 0, 0], 'centroid': [flip(a[0]), 0, 0]})
    edges = [{'start': [flip(x), r, 0], 'mid': [flip(x), -r, 0], 'end': [flip(x), r, 0]} for x, r in corners if r > 0]
    xs, big = [flip(x) for x, _ in corners], max(r for _, r in corners)
    body = {'closed': True, 'volume_mm3': abs(volume), 'bbox': {'min': [min(xs), -big, -big], 'max': [max(xs), big, big]}}
    return {'bodies': [body]}, faces, edges, {'metadata': {'part_number': number, 'description': f'A screw. Thread: {thread}. More words.'}}


def failed(code, made_from=None, mirror=False, **changed):
    """The rows that fail when the part of `made_from` (default: the code itself) stands where `code` was ordered."""
    part = GEN.parse(code)
    pieces = outline(made_from or code, **changed)
    shape = measured(pieces, part.thread_text, part.code, part.length if mirror else None)
    return {r[1] for r in checker.evaluate(part, *shape).rows if not r[0]}


class Printed(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual({r['D']: (r['P'], r['l_min'], r['l_max'], r['steps'].replace('|', ' ')) for r in cat.SIZES.values()}, PRINTED)
        self.assertEqual({r['D']: r['half'] for r in cat.SIZES.values()}, {d: 500 if d < 16 else 600 for d in PRINTED})

    def test_types(self):
        every = set(PRINTED)
        for typ, kind in cat.TYPES.items():
            sizes = {int(d) for d in kind['sizes'].split('|')}
            want = ({d for d in every if d <= 32} if typ.startswith('RMTS') else {14, 16, 20, 25, 28, 32} if 'YK' in typ else
                    every - {22, 36, 40, 50} if typ == 'MTSTRK' else {12, 14, 16, 18, 20} if typ == 'MTSTLK' else every)
            self.assertEqual(sizes, want, typ)
            self.assertEqual(kind['l_max'], 1000 if typ.startswith('RMTS') else 1200, typ)
            self.assertEqual(kind['center'], 80 if 'WK' in typ else 30 if 'YK' in typ else 0, typ)
            self.assertEqual(kind['hand'], 'both' if typ[-1] in 'AB' else {'R': 'right', 'L': 'left'}[typ[-2]], typ)
            self.assertEqual('303' in kind['material'], typ.startswith('MTST'), typ)
            self.assertEqual(kind['surface'], 'low temperature black chrome plating' if typ.startswith('RMTS') else
                             'black oxide' if typ.startswith('MTSB') else 'none', typ)
        self.assertEqual(len(cat.TYPES), 18)

    def test_rules(self):
        self.assertEqual(cat.RULES, {'corner_r': .3, 'step_min': 2, 'factor': 5, 'factor_small': 7, 'small_below': 10, 'x_min': 50})

    def test_sample_codes_build_every_type_and_every_row(self):
        parts = [GEN.parse(l.code) for l in GEN.codes() if l.valid]
        self.assertLess(len(parts), 150)
        self.assertEqual({p.part_type for p in parts}, set(cat.TYPES))
        self.assertEqual({p.row for p in parts}, {f'D{d}' for d in PRINTED})


class Shape(unittest.TestCase):
    def test_recipe_rows(self):
        rows = {c['params']['name']: c['params']['values'] for c in RECIPE if c['command'] == 'config.row'}
        self.assertEqual(rows, {f'D{d}': {'param:d': str(d)} for d in PRINTED})

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_where_the_steps_of_the_printed_examples_are(self):
        """x of every flat face and the diameters between them, worked out by hand from the drawings."""
        for code, want in ((K, [(0, 10), (37, 16), (426, 12), (446, 9), (456, 0)]),
                           (A, [(0, 10), (37, 16), (426, 12), (446, 9), (456, 0)]),
                           (B, [(0, 10), (10, 12), (25, 20), (557, 15), (582, 0)])):
            lines = [(min(a[0], b[0]), 2 * a[1]) for kind, a, b, *_ in outline(code) if kind == 'line' and a[1] == b[1] > 0]
            got = sorted((round(x - .3) if any(abs(x - .3 - w) < 1e-6 for w, _ in want) else round(x, 6), d) for x, d in lines)
            self.assertEqual(got, want[:-1], code)

    def test_the_mirror_image_fails(self):
        for line in GEN.codes():
            if line.valid:
                self.assertTrue(failed(line.code, mirror=True), line.code)
        got = failed(K, mirror=True)
        self.assertIn('F, left: length of R', got)
        self.assertIn('E diameter, right (S)', got)
        self.assertTrue(failed('MTSRK16-456-F10-R12-T10-Q12-S10-E11', mirror=True))         # the same R as Q and F as T

    def test_the_a_and_b_forms_are_not_each_other(self):
        a, b = 'MTSWKA20-582-F25-R15-T15-Q12-S10-E10-X252', 'MTSWKB20-582-F10-E10-G15-V12-S25-R15-X200'
        self.assertTrue(failed(a, b))
        self.assertTrue(failed(b, a))
        self.assertIn('E diameter, left (F)', failed(b, a))

    def test_swapped_letters_fail(self):
        for code, other, row in (
                (K, 'MTSRK16-456-F20-R10-T37-Q12-S10-E9', 'F, left: length of R'),
                (K, 'MTSRK16-456-F37-R10-T10-Q12-S20-E9', 'T, right: length of Q'),
                (K, 'MTSRK16-456-F10-R10-T20-Q12-S37-E9', 'S, right: length of E'),
                (K, 'MTSRK16-456-F37-R12-T20-Q10-S10-E9', 'R diameter, left (F)'),
                (B, 'MTSBWKB20-582-F15-E10-G10-V12-S25-R15-X200', 'G, left: length of V'),
                (B, 'MTSBWKB20-582-F25-E10-G15-V12-S10-R15-X200', 'S, right: length of R'),
                (B, 'MTSBWKB20-582-F10-E10-G15-V15-S25-R12-X200', 'V diameter, left (G)')):
            self.assertIn(row, failed(code, other), (code, other))

    def test_x_is_in_the_thread_property_only(self):
        """Both threads and what lies between them have D, so X is not on the solid: the property the check compares carries it."""
        a, b = (READER.parse(A[:-3] + x)[0]['properties']['screw_thread'] for x in ('150', '159'))
        self.assertNotEqual(a, b)
        self.assertEqual(a, GEN.parse(A).thread_text)

    def test_a_length_that_leaves_out_the_steps_fails(self):
        self.assertIn('L, end face to end face, all steps included', failed(K, 'MTSRK16-523-F37-R10-T20-Q12-S10-E9'))

    def test_wrong_dimensions_fail(self):
        self.assertIn('D diameter, middle (thread)', failed(A, d=16.1))
        for side in ('R, left', 'Q, right', 'E, right'):
            self.assertIn(f'R0.3 at the foot of {side}', failed(K, corner_r=.31))

    def test_the_profile_stays_on_one_side_of_the_axis(self):
        for code in (A, B, K):
            radii = [r for _, *points in outline(code, signed=True) for _, r in points]
            self.assertTrue(min(radii) >= 0 or max(radii) <= 0, code)

    def test_every_arc_turns_the_same_way_on_every_type(self):
        """A sketch arc keeps the way it turns when its points move, so a mirrored profile draws the other three quarters."""
        def turns(code):
            arcs = [piece[1:] for piece in outline(code, signed=True) if piece[0] == 'arc']
            return [(t[0] - a[0]) * (b[1] - a[1]) - (t[1] - a[1]) * (b[0] - a[0]) > 0 for a, b, t in arcs]
        for code in (A, B):
            self.assertEqual(turns(code), turns(K), code)

    def test_flats_bores_and_wrong_properties_fail(self):
        part = GEN.parse(K)

        def verdict(edit):
            shape = measured(outline(K), part.thread_text, part.code)
            edit(shape)
            return {r[1] for r in checker.evaluate(part, *shape).rows if not r[0]}
        self.assertEqual(verdict(lambda s: None), set())
        self.assertEqual(verdict(lambda s: s[1].append({'plane_normal': [0, 0, 1], 'centroid': [450, 0, 4]})), {'other flat faces'})
        self.assertEqual(verdict(lambda s: s[2].append({'start': [456, 2, 0], 'mid': [456, -2, 0], 'end': [456, 2, 0]})),
                         {'no center hole or tapped hole'})
        self.assertEqual(verdict(lambda s: s[1].append({'cylinder': {'radius': 2, 'origin': [450, 0, 0], 'axis': [0, 0, 1]}})),
                         {'every cylinder is on the axis'})
        left = GEN.parse(K.replace('MTSRK', 'MTSLK')).thread_text
        self.assertEqual(verdict(lambda s: s[3]['metadata'].update(description=f'Thread: {left}. ')), {'hand, pitch and extent of the thread'})

    def test_the_thread_property_names_the_side_of_each_hand(self):
        for code, text in ((K, 'D 16 mm, pitch 3 mm, right-hand from x = 37 to 426 mm'),
                           (K.replace('MTSRK', 'MTSTLK'), 'D 16 mm, pitch 3 mm, left-hand from x = 37 to 426 mm'),
                           (A, 'D 16 mm, pitch 3 mm, left-hand from x = 37 to 187 mm, right-hand from x = 267 to 426 mm'),
                           (A.replace('MTSWKA', 'MTSYKA'), 'D 16 mm, pitch 3 mm, left-hand from x = 37 to 187 mm, right-hand from x = 217 to 426 mm'),
                           (B, 'D 20 mm, pitch 4 mm, left-hand from x = 25 to 225 mm, right-hand from x = 305 to 557 mm')):
            self.assertEqual(GEN.parse(code).thread_text, text)
            # SolidCraft keeps the top-level `description` of resolve() on the part and drops `properties`.
            self.assertEqual(checker.stated_thread(READER.parse(code)[0]['description']), text)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        theirs = solidcraft(code)
        if theirs == (None, 'no template'):                # SolidCraft's own words: no design reads the code
            self.assertRegex(got[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
        else:
            self.assertEqual(theirs, got, code)
        return got

    def test_printed_examples_and_spellings(self):
        for code in (K, A, B):
            self.assertEqual(self.same(code), (code, None))
            self.assertEqual(self.same(code.lower()), (code, None))
        self.assertEqual(self.same('MTSRK ' + K[5:]), (K, None))
        self.assertEqual(self.same('MTSRK-' + K[5:]), (K, None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 35)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_type_and_size(self):
        """Offered exactly where the page offers it, and L ends where the page ends it."""
        for typ, kind in cat.TYPES.items():
            for d, (_, low, high, steps) in PRINTED.items():
                q = int(steps.split()[0])
                high = min(high, kind['l_max'])
                sold = str(d) in kind['sizes'].split('|')
                for length, inside in ((low, True), (low - 1, False), (high, True), (high + 1, False)):
                    if kind['layout'] == 'K':
                        rest = f'F2-R{q}-T2-Q{q}-S2-E{q - 1}'
                    else:
                        x = 50 if length < 300 else (500 if d < 16 else 600) - kind['center'] // 2 - (2 if kind['layout'] == 'A' else 4)
                        rest = f'F2-R{q}-T2-Q{q}-S2-E{q - 1}-X{x}' if kind['layout'] == 'A' else f'F2-E{q - 1}-G2-V{q}-S2-R{q}-X{x}'
                    room = kind['center'] == 0 or length - 6 - kind['center'] - 50 >= 1
                    code = f'{typ}{d}-{length}-{rest}'
                    self.assertEqual(self.same(code)[1] is None, sold and inside and room, (code, python(code)))

    def test_limits_of_the_steps(self):
        for rest, ok in (('F63-R9-T84-Q12-S10-E9', False), ('F63-R9-T60-Q12-S63-E9', True), ('F64-R9-T60-Q12-S63-E9', False),
                         ('F50-R10-T60-Q12-S50-E10', True), ('F51-R10-T60-Q12-S50-E10', False), ('F50-R10-T61-Q12-S50-E10', False),
                         ('F50-R10-T60-Q12-S51-E10', False), ('F2-R9-T2-Q9-S2-E5', True), ('F2-R9-T2-Q9-S2-E4', False), ('F2-R9-T2-Q9-S2-E9', False)):
            self.assertEqual(self.same('MTSLK16-456-' + rest)[1] is None, ok, rest)
        for rest, ok in (('F45-R9-T45-Q9-S40-E8-X100', True), ('F46-R9-T45-Q9-S40-E8-X100', False), ('F45-R9-T45-Q9-S41-E8-X100', False)):
            self.assertEqual(self.same('MTSBWKA16-456-' + rest)[1] is None, ok, rest)

    def test_limits_of_the_two_threads(self):
        """X and Y each stay on their half of the longest bar: 500 or 600 mm, less half of the center."""
        for typ, d, length, center, half in (('MTSWK', 12, 1000, 80, 500), ('MTSWK', 16, 1200, 80, 600), ('MTSYK', 14, 1000, 30, 500), ('MTSYK', 32, 1200, 30, 600)):
            q = int(PRINTED[d][3].split()[0])
            top = half - center // 2
            for x, ok in ((top - 7, True), (top - 6, False)):
                self.assertEqual(self.same(f'{typ}A{d}-{length - 20}-F7-R{q}-T3-Q{q}-S2-E{q - 1}-X{x}')[1] is None, ok, (typ, x))
            for x, ok in ((top - 10, True), (top - 9, False)):
                self.assertEqual(self.same(f'{typ}B{d}-{length - 20}-F7-E{q - 1}-G3-V{q}-S2-R{q}-X{x}')[1] is None, ok, (typ, x))
            full = length - center - top - 7                    # Y = top - 5 is the longest right-hand thread
            for x, ok in ((full, True), (full - 1, False)):
                self.assertEqual(self.same(f'{typ}A{d}-{length}-F7-R{q}-T3-Q{q}-S2-E{q - 1}-X{x}')[1] is None, ok, (typ, x))
        self.assertIsNone(self.same('MTSWKA12-137-F2-R7-T2-Q7-S2-E4-X50')[1])                    # Y = 1
        self.assertIn('leaves no right-hand thread', self.same('MTSWKA12-136-F2-R7-T2-Q7-S2-E4-X50')[1])

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(826)
        bases = [K, A, B] + [l.code for l in GEN.codes()]
        types = [*cat.TYPES, *cat.OTHER_TYPES]
        for _ in range(600):
            code = rng.choice(bases)
            if rng.random() < .3:
                code = rng.choice(types) + re.sub(r'^[A-Z]+', '', code)
            for _ in range(rng.choice((1, 1, 2))):
                at = rng.randrange(len(code))
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice('-0159.EFX ') + code[at:],
                                   re.sub(r'\d+', lambda m: str(rng.choice([int(m[0]), int(m[0]) + 1, int(m[0]) * 2])), code)])
            self.same(code)

    def test_the_longest_repair_stays_inside_the_script_limit(self):
        code = 'MTSWKB50-1190F195-E39-G200-V40-S175-R35-X160'
        self.assertIn('did you mean', self.same(code)[1] or '')
        reader = rhai_reader.Reader(PKG)
        reader.parse(code)
        self.assertGreater(reader.operations, 1000)
        self.assertLess(reader.operations, rhai_reader.OPERATIONS / 2)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in (K, A, B):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('lead-screw').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        for code in (K, A, B):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['dimensions'], code)


if __name__ == '__main__':
    unittest.main()
