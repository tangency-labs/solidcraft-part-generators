"""MISUMI slot covers: the printed and scaled values, the section the recipe draws, the check, and the two code readers."""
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

ID = 'misumi.hsca.slot-cover'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/hsca-cover'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['hsca-cover']
RECIPE = json.loads((PKG / 'hsca-cover.recipe.json').read_text())['commands']

# Typed from the drawings on 2019 US pp.2902 to 2904, one dictionary per section.
PRINTED = {
    'Z6': dict(barb_w=8.5, width=8.1, web_t=1, head_t=.7, ledge_d=2.4, leg_d=5.5, height=8.7, foot_t=1, foot_w=4, tip_w=6.2),
    'Z8': dict(barb_w=10.6, width=10.1, web_t=1, head_t=1, ledge_d=5.9, leg_d=8.3, height=12.2, foot_t=1, foot_w=5, tip_w=7.9),
    'Z845': dict(barb_w=10.6, width=10.1, web_t=1, head_t=1, ledge_d=6.4, leg_d=8.6, height=12.7, foot_t=1, foot_w=5, tip_w=8),
    'M5': dict(width=7, head_t=1.55, neck_w=6, foot_w=6.5, height=4.75),
    'M6': dict(width=9, head_t=1.55, neck_w=8, foot_w=8.5, height=4.75),
    'M8': dict(width=11, head_t=1.55, neck_w=10, foot_w=10.5, height=8.25),
    'A5': dict(barb_w=7.2, width=6, head_t=.7, ledge_d=2.2, inner_ledge_d=2.5, inner_w=4.4, tip_t=.8, tip_w=6, height=5.9),
    'A6': dict(width=8, bump_w=5.2, head_t=.7, tip_w=9, height=9),
    'B5': dict(width=10, head_t=1, neck_w=6, foot_w=7, height=5.5),
    'B6': dict(width=13, head_t=1, neck_w=8, foot_w=9, height=5.5),
    'B8': dict(width=16, head_t=1.5, neck_w=10, foot_w=11, height=10),
    'V5': dict(width=11, head_t=1, neck_w=6.6, foot_w=9, height=4),
    'V6': dict(width=13, head_t=1, neck_w=8.6, foot_w=11, height=4),
    'J5': dict(width=8, height=6), 'J6': dict(width=10, height=10), 'J8': dict(width=12, height=12)}
CODES = {'Z6': 'HSCZ6-100', 'Z8': 'HSCZ8-1200', 'Z845': 'HSCZ845-50', 'M5': 'HSCM5-100', 'M6': 'HSCM6-50', 'M8': 'HSCM8-250', 'A5': 'HSCA5-B',
         'A6': 'HSCAS6-S-SET5', 'B5': 'HSCB5-S', 'B6': 'HSCB6-S', 'B8': 'HSCB8-S', 'V5': 'HSCV5-B', 'V6': 'HSCV6-S', 'J5': 'HSCJF5-R-500',
         'J6': 'HSCJ6-B-12', 'J8': 'HSCJ8-R-12'}
# The rows a wrong value of each printed size must fail.
ROW = dict(width='width', barb_w='barbs', web_t='center web', head_t='(top wall|head height)', ledge_d='ledge', leg_d='clip tip', height='total height',
           foot_t='center foot height', foot_w='(foot|barb)', tip_w='tips', neck_w='neck', inner_ledge_d='inner ledge', inner_w='between the legs', tip_t='thickness',
           bump_w='inner bumps')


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


def row_of(figure):
    return next(c['params']['values'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == figure)


def values_of(figure, **changed):
    values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add' and c['params']['unit'] == 'mm'}
    values.update({k[6:]: v for k, v in row_of(figure).items() if k.startswith('param:')})
    return {k: float(v) for k, v in {**values, **changed}.items()}


def round_corner(before, corner, after, radius):
    """The two tangent points and the middle of the arc that rounds a corner."""
    unit = lambda p: ((p[0] - corner[0]) / math.dist(p, corner), (p[1] - corner[1]) / math.dist(p, corner))
    u, v = unit(before), unit(after)
    half = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))) / 2
    run, bis = radius / math.tan(half), (u[0] + v[0], u[1] + v[1])
    size, far = math.hypot(*bis), radius / math.sin(half)
    if run > min(math.dist(before, corner), math.dist(after, corner)):
        raise AssertionError(f'a rounding of {radius} does not fit at {corner}')
    at = lambda d, k: (corner[0] + d[0] * k, corner[1] + d[1] * k)
    return at(u, run), at((bis[0] / size, bis[1] / size), far - radius), at(v, run)


def outline(figure, **changed):
    """The closed outline of the one section the row leaves on: [(start, middle, end)], from the recipe's own sketch commands."""
    values, row = values_of(figure, **changed), row_of(figure)
    on = [c['params']['name'] for c in RECIPE if c['command'] == 'sketch.create' and not row['suppress:' + c['params']['name']]]
    assert len(on) == 1, on
    start = next(i for i, c in enumerate(RECIPE) if c['command'] == 'sketch.create' and c['params']['name'] == on[0])
    curves, fillets = {}, []
    number = lambda v: v if not isinstance(v, str) else eval(v, {'__builtins__': {}}, values)

    def point(p):
        if isinstance(p, str):
            name, end = p.split('.')
            return curves[name][0 if end == 'start' else 2]
        return (float(number(p[0])), float(number(p[1])))
    lines = arcs = 0
    for c in RECIPE[start + 1:]:
        p = c['params']
        if c['command'] == 'sketch.finish':
            break
        if c['command'] == 'sketch.line':
            chain = [point(q) for q in p['points']]
            chain += chain[:1] if p.get('closed') else []
            for a, b in zip(chain, chain[1:]):
                lines += 1
                curves[f'l{lines}'] = [a, None, b]
        elif c['command'] == 'sketch.arc.three_point':
            arcs += 1
            curves[f'a{arcs}'] = [point(p['start']), point(p['through']), point(p['end'])]
        else:
            fillets += [(name, number(p['radius'])) for name in p['points']]
    loop = list(curves.values())
    for name, radius in fillets:
        first = curves[name.split('.')[0]]
        nxt = next(c for c in loop if c is not first and math.dist(c[0], first[2]) < 1e-9)
        a, m, b = round_corner(first[0], first[2], nxt[2], radius)
        first[2], nxt[0] = a, b
        loop.insert(loop.index(first) + 1, [a, m, b])
    for a, b in zip(loop, loop[1:] + loop[:1]):
        assert math.dist(a[2], b[0]) < 1e-9, (figure, a, b)
    return [(a, m or ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b) for a, m, b in loop]


def results(code, section=None, length=None):
    """The check of a prism with this outline, as SolidCraft's measure and edge replies describe it."""
    part = GEN.parse(code)
    section, length = section or outline(part.figure), length or READER.parse(code)[0]['parameters']['length']
    edges = [dict(zip(('start', 'mid', 'end'), ([*p, z] for p in curve))) for z in (0, length) for curve in section]
    edges += [{'start': [*c[0], 0], 'mid': [*c[0], length / 2], 'end': [*c[0], length]} for c in section]
    points = [q for c in section for p in [checker.arc_points(*c)] for q in p]
    box = {'min': [min(p[0] for p in points), min(p[1] for p in points), 0], 'max': [max(p[0] for p in points), max(p[1] for p in points), length]}
    return checker.evaluate(part, {'bodies': [{'closed': True, 'bbox': box}]}, edges)


def failed(code, section=None, length=None):
    return [r[1] for r in results(code, section, length).rows if not r[0]]


def crossing(section):
    """Pairs of pieces of the outline that touch where they should not."""
    pieces = [s for c in section for s in zip(*(lambda p: (p, p[1:]))(checker.arc_points(*c)))]
    side = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return [(s, t) for i, s in enumerate(pieces) for t in pieces[i + 1:]
            if side(*s, t[0]) * side(*s, t[1]) < -1e-12 and side(*t, s[0]) * side(*t, s[1]) < -1e-12]


class Data(unittest.TestCase):
    def test_printed_sizes(self):
        got = {}
        for row in cat.PRINTED.values():
            got.setdefault(row['figure'], {})[row['name']] = float(row['value'])
        self.assertEqual(got, PRINTED)

    def test_types_colors_and_lengths(self):
        columns = ('form', 'sizes', 'colors', 'set', 'length_mm', 'l_min', 'l_max', 'code_length')
        self.assertEqual({k: tuple(t[c] for c in columns) for k, t in cat.TYPES.items()}, {
            'HSCZ': ('length', '5|6|8|845', '', '', '', '50', '2500', ''), 'HSCM': ('length', '5|6|8', '', '', '', '50', '4000', ''),
            'HSCA': ('color', '5|6|8|845', 'B|S|Y|R', 'SET100', '2000', '', '', ''), 'HSCAS': ('set', '5|6|8', 'B|S', 'SET5', '1500', '', '', ''),
            'HSCL': ('color', '5|6|8|845', 'B|S', 'SET100', '2000', '', '', ''), 'HSCLS': ('set', '5|6|8', 'B|S', 'SET5', '1500', '', '', ''),
            'HSCB': ('color', '5|6|8', 'S', '', '2700', '', '', ''), 'HSCV': ('color', '5|6|8', 'B|S', '', '5000', '', '', ''),
            'HSCJ': ('fixed', '5|6|8', 'B|R', '', '12000', '', '', '12'), 'HSCJF': ('cut', '5|6|8', 'B|R', '', '', '100', '3000', '')})
        self.assertEqual({k: c['name'] for k, c in cat.COLORS.items() if c['color'] == 'R'}, {'HSCA-R': 'red', 'HSCJ-R': 'vermilion', 'HSCJF-R': 'vermilion'})
        self.assertEqual([k for k, t in cat.TYPES.items() for c in t['colors'].split('|') if c and f'{k}-{c}' not in cat.COLORS], [])

    def test_scaled_sizes_are_the_smallest_result_rounded_down(self):
        """drawn length / the largest scale of the same figure and direction; a rounding takes the smaller of its two directions."""
        drawn = cat._load('drawn.csv')
        for key, row in cat.SCALED.items():
            if row['scaled_by'] == 'V6-arch_w':            # a half circle on the bottom face: not measured in its own direction
                half = float(cat.SCALED['V6-arch_w']['value']) / 2
                self.assertEqual(float(row['value']), PRINTED['V6']['height'] - half, key)
                continue
            scales = {k: float(d['drawn_pt']) / float(d['value']) for k, d in drawn.items()
                      if (d['figure'], d['direction']) == (row['figure'], row['direction'])}
            largest = max(scales, key=scales.get)
            self.assertAlmostEqual(scales[row['scaled_by']], scales[largest], places=9, msg=key)
            self.assertEqual(float(row['value']), math.floor(10 * float(row['drawn_pt']) / scales[largest] + 1e-9) / 10, key)

    def test_every_drawn_length_is_a_printed_one(self):
        for key, d in cat._load('drawn.csv').items():
            self.assertIn(float(d['value']), PRINTED[d['figure']].values(), key)

    def test_no_section_is_drawn_that_is_refused(self):
        self.assertEqual(set(cat.FIGURES), set(PRINTED))
        self.assertEqual({k for k, r in cat.REFUSED.items() if r['kind'] == 'size'}, {'Z5', 'A8', 'A845', 'V8'})
        self.assertEqual(set(cat.FIGURES) & set(cat.REFUSED), set())
        offered = {t['figure'] + s for t in cat.TYPES.values() for s in t['sizes'].split('|')}
        self.assertEqual(offered, set(PRINTED) | {'Z5', 'A8', 'A845', 'V8'})


class Shape(unittest.TestCase):
    def test_every_section_is_a_closed_outline_without_crossings(self):
        for figure in PRINTED:
            with self.subTest(figure=figure):
                section = outline(figure)
                self.assertEqual(crossing(section), [])
                mirrored = {(round(-p[0], 6) + 0.0, round(p[1], 6) + 0.0) for c in section for p in (c[0], c[2])}
                self.assertEqual(mirrored, {(round(p[0], 6) + 0.0, round(p[1], 6) + 0.0) for c in section for p in (c[0], c[2])})

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), [])

    def test_a_row_sets_every_size_of_its_own_section_and_no_other(self):
        for figure in PRINTED:
            names = {r['name'] for t in (cat.PRINTED, cat.SCALED) for r in t.values() if r['figure'] == figure}
            self.assertEqual({k[6:] for k in row_of(figure) if k.startswith('param:')}, names)
            self.assertEqual(sum(v is False for k, v in row_of(figure).items() if k.startswith('suppress:Cover')), 1)

    def test_no_channel_arch_goes_past_half_a_circle(self):
        """p.2903 draws no round bore: HSCV5 is flatter than half a circle and HSCV6 is half, so the rise never passes half the chord."""
        for figure in ('V5', 'V6'):
            (a, m, b), = [c for c in outline(figure) if abs(c[1][0]) < 1e-9 and abs(c[0][0] + c[2][0]) < 1e-9 and c[0][1] < c[1][1] < -1.5]
            rise, half = m[1] - a[1], abs(a[0] - b[0]) / 2
            with self.subTest(figure=figure):
                self.assertLessEqual(rise, half)
        self.assertEqual((rise, half, a[1]), (2.25, 2.25, -4))
        bad = failed(CODES['V6'], outline('V6', arch_d=1.6))
        self.assertEqual(bad, ['channel arch at most half a circle'])

    def test_every_wrong_printed_size_fails_on_its_own_row(self):
        for figure, sizes in PRINTED.items():
            for name, value in sizes.items():
                with self.subTest(figure=figure, name=name):
                    bad = failed(CODES[figure], outline(figure, **{name: value + .05}))
                    self.assertTrue(any(re.search(ROW[name], b) for b in bad), bad)

    def test_swapped_letters_fail(self):
        for figure, one, two in (('Z6', 'width', 'barb_w'), ('Z8', 'ledge_d', 'leg_d'), ('Z6', 'foot_w', 'tip_w'), ('M5', 'neck_w', 'foot_w'),
                                 ('M8', 'neck_w', 'foot_w'), ('A5', 'ledge_d', 'inner_ledge_d'), ('A6', 'width', 'tip_w'), ('B8', 'neck_w', 'foot_w'),
                                 ('V5', 'neck_w', 'foot_w'), ('J5', 'width', 'height')):
            with self.subTest(figure=figure, letters=(one, two)):
                sizes = PRINTED[figure]
                self.assertNotEqual(failed(CODES[figure], outline(figure, **{one: sizes[two], two: sizes[one]})), [])

    def test_the_cover_upside_down_fails(self):
        for figure, code in CODES.items():
            high = PRINTED[figure]['height']
            turned = [tuple((p[0], -high - p[1]) for p in curve) for curve in outline(figure)]
            mirrored = [tuple((p[0], -p[1]) for p in curve) for curve in outline(figure)]
            with self.subTest(figure=figure):
                self.assertNotEqual(failed(code, mirrored), [])
                if figure[0] != 'J':                       # a plain rectangle is the same upside down
                    self.assertNotEqual(failed(code, turned), [])

    def test_one_wrong_side_fails(self):
        """A cover whose left half is right and whose right half is too wide."""
        for figure, code in CODES.items():
            shifted = [tuple((p[0] + .1 if p[0] > 0 else p[0], p[1]) for p in curve) for curve in outline(figure)]
            with self.subTest(figure=figure):
                bad = failed(code, shifted)
                self.assertTrue(any('right' in b for b in bad), bad)
                self.assertFalse(any('left' in b for b in bad), bad)

    def test_a_wrong_length_fails_and_scaled_sizes_never_pass(self):
        self.assertEqual(failed('HSCZ6-100', length=101), ['length'])
        for figure, code in CODES.items():
            rows = {r[1]: r[0] for r in results(code).rows}
            self.assertEqual({k for k, ok in rows.items() if ok == 'GAP'}, {r['name'] for r in cat.SCALED.values() if r['figure'] == figure})


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('HSCZ5-100', 'HSCM5-100', 'HSCA6-B', 'HSCAS5-S-SET5', 'HSCA5-B-SET100', 'HSCJ6-B-12', 'HSCJF5-R-500'):
            got = self.same(code)
            self.assertEqual(got[0], None if code == 'HSCZ5-100' else code)

    def test_what_a_code_builds(self):
        for code, row, length in (('HSCZ845-2500', 'Z845', 2500), ('HSCM6-50', 'M6', 50), ('HSCA5-Y', 'A5', 2000), ('HSCLS6-B-SET5', 'A6', 1500),
                                  ('HSCB8-S', 'B8', 2700), ('HSCV5-S', 'V5', 5000), ('HSCJ8-R-12', 'J8', 12000), ('HSCJF8-B-100', 'J8', 100)):
            reply = READER.parse(code)[0]
            self.assertEqual((reply['configuration'], reply['parameters']['length']), (row, length), code)
            part = GEN.parse(code)
            self.assertEqual((part.figure, part.length), (row, length), code)
            self.assertEqual(part.material, reply['properties']['material'], code)

    def test_every_size_and_color_of_every_type(self):
        for typ, kind in cat.TYPES.items():
            for size in ('5', '6', '7', '8', '845'):
                for color in [''] if kind['form'] == 'length' else 'BSYRG':
                    tail = {'length': '100', 'color': '', 'set': 'SET5', 'fixed': '12', 'cut': '100'}[kind['form']]
                    code = '-'.join(filter(None, [typ + size, color, tail]))
                    made = (kind['figure'] + size in PRINTED and size in kind['sizes'].split('|')
                            and (not color or color in kind['colors'].split('|')))
                    self.assertEqual(self.same(code)[0], code if made else None, code)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 50)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_near_codes_that_are_named_are_real(self):
        for code, near in (('HSCA5-B-SET5', 'HSCAS5-B-SET5'), ('HSCLS6-S-SET100', 'HSCL6-S-SET100'), ('HSCJ6-B-500', 'HSCJF6-B-500'),
                           ('HSCJF5-R-12', 'HSCJ5-R-12'), ('HSCA5B', 'HSCA5-B'), ('HSCZ8450', 'HSCZ8-450'), ('HSCB5-S-SET100', 'HSCB5-S'), ('HSCAS5', 'HSCAS5-B-SET5')):
            message = self.same(code)[1]
            named = [w.rstrip('?') for w in message.split() if w.rstrip('?').startswith('HSC') and w.rstrip('?') != code and '-' in w and not w.endswith(':')]
            self.assertEqual(named, [near] if near else [], message)
            if near:
                self.assertEqual(self.same(near), (near, None))

    def test_the_set_letter_is_not_read_out_of_the_size(self):
        self.assertIsNone(self.same('HSCA-S5-B-SET5')[0])
        self.assertEqual(self.same('HSCAS-5-B-SET5')[0], 'HSCAS5-B-SET5')
        self.assertEqual(self.same('hsca 5-b')[0], 'HSCA5-B')

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2902)
        kinds = [*cat.TYPES, *cat.TYPES, *cat.NOT_MODELED, 'HSC', 'hscas']
        tails = ['', '-B', '-S', '-R', '-100', '-B-12', '-R-500', '-S-SET5', '-B-SET100', '-12', '-B-0100', '-050', '-99999999999', '-B-', '--B', '-1.5']
        for _ in range(900):
            code = rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '.']) + rng.choice(['5', '6', '8', '845', '7', '05', '']) + rng.choice(tails)
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BS05.') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in CODES.values():
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('hsca-cover').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_is_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        names = [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add']
        self.assertLessEqual(len(names), 64)
        self.assertNotIn('g', names)
        self.assertEqual({c['params']['body_name'] for c in RECIPE if c['command'] == 'solid.extrude'}, {'Main'})

    def test_every_section_is_off_until_its_row_turns_it_on(self):
        made = [c['params']['name'] for c in RECIPE if c['command'] in ('sketch.create', 'solid.extrude')]
        off = [c['params']['feature'] for c in RECIPE if c['command'] == 'timeline.suppress' and c['params']['suppressed']]
        self.assertEqual(sorted(made), sorted(off))

    def test_a_design_reads_back_as_its_code(self):
        """The stored values rebuild the code, so an edited part keeps it."""
        for code in ('HSCZ6-100', 'HSCA5-B', 'HSCAS5-S-SET5', 'HSCJF5-R-500'):
            values = READER.parse(code)[0]['parameters']
            again = '-'.join([values['part_type'] + values['size_code'], *(v for v in (values['color_code'], values['tail_code']) if v != 'NONE')])
            self.assertEqual(again, code)

    def test_proof_views_name_every_section(self):
        proof = GEN.module('proof')
        self.assertEqual(set(proof.VIEWS), set(PRINTED))
        self.assertEqual([proof.span(GEN.parse(CODES[f])) for f in ('Z6', 'M5', 'A5', 'A6', 'B8', 'V5')], [8.5, 7, 7.2, 9, 16, 11])


if __name__ == '__main__':
    unittest.main()
