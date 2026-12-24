"""MISUMI JBA and JBH bushings for locating pins: the printed values, the check, the recipe sections and the two code readers."""
import csv
import itertools
import json
import math
import random
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from runtime.check import GAP
from tests import rhai_reader

ID = 'misumi.jba.locating-bushing'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = sorted(READERS)
GENERIC = re.compile(r'`.*` is not a .* ordering code')
RECIPES = {name: json.loads((GEN.dir / f'parametric/{name}/{name}.recipe.json').read_text())['commands'] for name in DESIGNS}
MODES = {'0': 'MainSection', '1': 'RoundSection', '2': 'RunOutSection'}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    found, message = rhai_reader.read(GEN.dir, code)
    if found is None:
        return None, message
    return READERS[found].parse(code)[0]['properties']['part_number'], None


def values_of(design, row=None, given=None):
    """Every number of the recipe, with a configuration row and the parameters the code reader gives."""
    commands = RECIPES[design]
    texts = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    if row:
        cells = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == row)
        texts.update({k.removeprefix('param:'): v for k, v in cells.items()})
    texts.update({k: v for k, v in (given or {}).items() if k in texts})
    known = {}

    def number(name):
        if name not in known:
            known[name] = value(texts[name], number)
        return known[name]
    return number


def value(expression, number):
    if not isinstance(expression, str):
        return float(expression)
    text = re.sub(r'(\d+) deg', r'(\1*pi/180)', expression)
    names = {n: number(n) for n in set(re.findall(r'[A-Za-z_]\w*', text)) - {'sqrt', 'tan', 'pi'}}
    return float(eval(text, {'__builtins__': {}}, {**names, 'sqrt': math.sqrt, 'tan': math.tan, 'pi': math.pi}))


def section(design, name, number):
    """The sketch as [(start, mid, end)] in (x, radius); mid is None on a line."""
    commands = RECIPES[design]
    at = next(i for i, c in enumerate(commands) if c['command'] == 'sketch.create' and c['params']['name'] == name)
    point = lambda p: tuple(value(v, number) for v in p)
    out = []
    for c in itertools.takewhile(lambda c: c['command'] != 'sketch.finish', commands[at + 1:]):
        p = c['params']
        out.append((point(p['start']), point(p['through']), point(p['end'])) if 'through' in p else (point(p['points'][0]), None, point(p['points'][1])))
    return out


def build(code):
    part = GEN.parse(code)
    reply = READERS[part.design].parse(code)[0]
    number = values_of(part.design, reply['configuration'], reply['parameters'])
    return section(part.design, MODES[str(reply['parameters'].get('plain_end', 0))], number)


def center(start, mid, end):
    (ax, ay), (bx, by), (cx, cy) = start, mid, end
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    a, b, c = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    return (a * (by - cy) + b * (cy - ay) + c * (ay - by)) / d, (a * (cx - bx) + b * (ax - cx) + c * (bx - ax)) / d


def measured(profile):
    """inspect.measure, model.faces and model.edges of the profile turned around X."""
    corners = [s for s, _, _ in profile]
    xs, top = [x for x, _ in corners], max(r for _, r in corners)
    faces, edges = [], []
    for (x0, r0), mid, (x1, r1) in profile:
        edges.append({'start': [x0, r0, 0], 'end': [x1, r1, 0],
                      'mid': [*mid, 0] if mid else [(x0 + x1) / 2, (r0 + r1) / 2, 0]})
        if mid is None and abs(r0 - r1) < 1e-9:
            faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': r0, 'origin': [x0, 0, 0], 'axis': [1, 0, 0]}})
    edges += [{'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]} for x, r in corners]
    body = {'closed': True, 'bbox': {'min': [min(xs), -top, -top], 'max': [max(xs), top, top]}}
    return {'bodies': [body]}, faces, edges


def rows_of(code, profile=None):
    return checker.evaluate(GEN.parse(code), *measured(build(code) if profile is None else profile)).rows


def failed(code, profile=None):
    return {r[1] for r in rows_of(code, profile) if not r[0]}


def moved(profile, change):
    """The profile with every point p replaced by change(p)."""
    return [(change(s), m and change(m), change(e)) for s, m, e in profile]


class Printed(unittest.TestCase):
    """Typed again from the tables of 2019 US pp.1680 to 1683."""

    def test_stock_tables(self):
        got = {g: [(r['d'], r['D'], r['N'], float(r['R']), r['H'], r['T']) for r in cat.STOCK.values() if r['group'] == g]
               for g in ('JBA', 'JBAU', 'JBH', 'JBHU')}
        for group, rows in got.items():
            for d, D, wall, *_ in rows:
                self.assertAlmostEqual(float(wall), (D - d) / 2, msg=f'{group}{d}')
        self.assertEqual([r[0] for r in got['JBA']], [2, 3, 4, 5, 6, 8, 10, 12, 13, 15, 16, 20, 25])
        self.assertEqual([r[0] for r in got['JBH']], [r[0] for r in got['JBA']])
        self.assertEqual(cat.STOCK['JBA-12']['D'], 18)
        self.assertEqual((cat.STOCK['JBH-5']['H'], cat.STOCK['JBH-5']['T']), (14, 3))

    def test_length_lists(self):
        """p.1680 and p.1682: * marks a length that the last stainless or plated type of the table does not have."""
        want = {
            'JBA': ['5 6 7 8 10 12', '5 6 7 8 10 12', '5 6 7 8 10 12 15 *16 20', '5 6 7 8 10 12 15 16 20', '5 6 7 8 10 12 15 16 20 25',
                    '5 6 7 8 10 12 15 16 20 25', '6 7 8 10 12 15 16 20 25 30', '8 10 12 15 16 20 25 30', '10 12 *15 16 20 *25 30',
                    '12 15 16 20 *25 30', '12 15 16 20 25 30', '12 15 16 20 25 30', '16 20 25 30 *35'],
            'JBAU': ['5 6 8 10 12', '5 6 8 10 12 15 16', '5 6 8 10 12 15 16 20', '5 6 8 10 12 15 16 20', '6 8 10 12 15 16 20', '6 8 10 12 15 16 20',
                     '8 10 12 15 16 20', '10 12 *15 16 20', '10 12 15 16 20', '10 12 15 16 20 25', '12 15 16 20 25', '20 25'],
            'JBH': ['5 6 8 10 12', '5 6 8 *10 12', '*5 6 8 10 12 15 *16 20', '5 6 8 10 12 15 16 20', '5 6 8 10 12 15 16 20 25',
                    '5 6 8 10 12 15 16 20 25', '6 8 10 12 15 16 20 25', '8 10 12 15 16 20 25 30', '10 12 15 16 20 25 30',
                    '10 *12 *15 *16 *20 *25 *30', '10 12 15 16 20 25 30', '12 15 16 20 25 30', '16 20 25 *30 35'],
            'JBHU': ['6 8 10 12', '6 8 10 12 15 16', '6 8 10 12 *15 *16 20', '6 8 10 12 *15 16 20', '6 8 10 12 *15 16 20', '6 8 10 12 15 16 20',
                     '8 10 12 15 16 *20', '10 12 15 16 20', '12 15 16 20', '12 15 16 20 *25', '12 15 16 20 25', '20 25']}
        for group, lists in want.items():
            rows = [r for r in cat.STOCK.values() if r['group'] == group]
            got = [' '.join('*' * (n in cat.listed(r['starred'])) + n for n in cat.listed(r['lengths'])) for r in rows]
            self.assertEqual(got, lists, group)

    def test_sizes_not_offered_in_a_type(self):
        got = {r['key']: set(cat.listed(r['not_for'])) for r in cat.STOCK.values() if r['not_for'] != ''}
        self.assertEqual(got, {'JBH-2': {'JBHN', 'JBHMN', 'JBHC', 'JBHMC'}, 'JBH-13': {'JBHC', 'JBHMC'},
                               'JBHU-13': {'JBHUN', 'JBHUNP', 'JBHUC', 'JBHUCP'}})

    def test_types(self):
        fits = {fit: {k for k, t in cat.TYPES.items() if t['fit'] == fit} for fit in ('p6', 'm6', 'h7')}
        stock = {'p6': ['JBA', 'JBAN', 'JBAC', 'JBH', 'JBHN', 'JBHC', 'JBAUP', 'JBAUNP', 'JBAUCP', 'JBHUP', 'JBHUNP', 'JBHUCP'],
                 'm6': ['JBAM', 'JBAMN', 'JBAMC', 'JBHM', 'JBHMN', 'JBHMC', 'JBAU', 'JBAUN', 'JBAUC', 'JBHU', 'JBHUN', 'JBHUC'], 'h7': []}
        for fit, letter in (('p6', 'P'), ('m6', ''), ('h7', 'H')):
            self.assertEqual(fits[fit], {*stock[fit], *(b + m + letter for b in ('JBAF', 'JBHF') for m in ('', 'B', 'M', 'S', 'C'))}, fit)
        plated = {k for k, t in cat.TYPES.items() if t['surface'] == 'electroless nickel plating'}
        self.assertEqual(plated, {k for k in cat.TYPES if re.fullmatch(r'JB[AH](M?N|UNP?|FM[PH]?)', k)})
        self.assertEqual({k for k, t in cat.TYPES.items() if t['bore_fit'] == 'nickel'}, {k for k in plated if 'F' not in k})
        self.assertEqual(set(cat.NOT_OFFERED), {'JBHUF' + m + p for m in ('', 'B', 'M', 'C') for p in ('', 'P')})

    def test_limits(self):
        rows = lambda table, cols: [tuple(float(r[c]) for c in cols) for r in table.values()]
        self.assertEqual(rows(cat.OUTSIDE, ('from', 'to', 'p6_upper', 'p6_lower', 'm6_upper', 'm6_lower', 'h7_upper', 'h7_lower')),
                         [(5, 6, .020, .012, .012, .004, 0, -.012), (7, 10, .024, .015, .015, .006, 0, -.015), (11, 18, .029, .018, .018, .007, 0, -.018),
                          (19, 30, .035, .022, .021, .008, 0, -.021), (31, 35, .042, .026, .025, .009, 0, -.025)])
        self.assertEqual(rows(cat.BORE, ('from', 'to', 'plain_upper', 'plain_lower', 'nickel_upper', 'nickel_lower')),
                         [(2, 3, .008, .002, .010, 0), (4, 6, .012, .004, .012, 0), (8, 10, .014, .005, .014, .005),
                          (12, 16, .017, .006, .017, .006), (20, 25, .020, .007, .020, .007)])

    def test_configurable_tables_cover_every_diameter(self):
        for group in ('JBAF', 'JBHF'):
            self.assertEqual([r['D'] for r in cat.MADE.values() if r['group'] == group], list(range(5, 36)))
        row = cat.MADE['JBHF-25']
        self.assertEqual([float(row[c]) for c in ('p_min', 'p_max', 'l_min', 'l_max', 'R', 'H', 'T')], [13, 15.5, 5, 35, 2, 30, 5])

    def test_drawing_labels(self):
        want = dict(lead_length=1.5, lead_angle=10, stock_length_lower=-.5, made_length_lower=-.3, p_upper=.01, guide_upper=-.03, guide_lower=-.05,
                    guide_min=1, guide_max=3, flange_chamfer=.5, groove_width=1, groove_upper=0, groove_lower=-.2, ratio_small=2.5, ratio_small_to=3.59, ratio_large=3,
                    round_limit=2, round_limit_wall=2, rc_d_min=10, rc_wall_min=1.5, tc_min=3, tc_d_min=12)
        self.assertEqual({k: cat.DRAWING[k] for k in want}, want)

    def test_fits(self):
        self.assertEqual(GEN.parse('JBAC12-10').D_limits, (18.018, 18.029))          # D 18 p6
        self.assertEqual(GEN.parse('JBAM12-10').D_limits, (18.007, 18.018))          # D 18 m6
        self.assertEqual(GEN.parse('JBAFH10-P4.00-L8.5').D_limits, (9.985, 10))
        self.assertEqual(GEN.parse('JBAF10-P4.00-L8.5').d_limits, (4, 4.01))

    def test_the_part_number_examples(self):
        for code in ('JBAC12-10', 'JBAUN8-8', 'JBAF10-P4.00-L8.5', 'JBH5-8', 'JBHUN12-12', 'JBHFM25-P14.00-L20.0', 'JBHFM12-P8.00-L12.0-RC'):
            self.assertEqual(python(code), (code, None))


class Shape(unittest.TestCase):
    STRAIGHT, MADE, FLANGED, CUSTOM = 'JBAC12-10', 'JBAF10-P4.00-L8.5', 'JBH5-8', 'JBHFM25-P14.00-L20.0'

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_every_size_row_is_built(self):
        built = {(p.design, p.key) for p in (GEN.parse(line.code) for line in GEN.codes() if line.valid)}
        rows = {(d, c['params']['name']) for d in DESIGNS for c in RECIPES[d] if c['command'] == 'config.row'}
        self.assertEqual(len(rows), len(cat.STOCK) + len(cat.MADE))
        self.assertEqual(rows - built, set())

    def test_the_mirror_image_fails(self):
        for code in (self.STRAIGHT, self.MADE, self.FLANGED, self.CUSTOM, 'JBHFM25-P14.00-L20.0-RC'):
            part = GEN.parse(code)
            bad = failed(code, moved(build(code), lambda p: (part.length - part.T - p[0], p[1])))
            if not part.far_round:
                self.assertIn('R at the entry end', bad, code)
            self.assertIn('D outside diameter, up to the ' + ('guide part' if part.made else 'lead-in'), bad, code)

    def swapped(self, code, **wrong):
        """The part with one printed value put in the place of another."""
        part = GEN.parse(code)
        reply = READERS[part.design].parse(code)[0]
        number = values_of(part.design, reply['configuration'], {**reply['parameters'], **wrong})
        return failed(code, section(part.design, 'MainSection', number))

    def test_swapped_letters_fail(self):
        self.assertIn('d bore', self.swapped(self.STRAIGHT, bore_d=10))
        self.assertIn('N wall', self.swapped(self.STRAIGHT, outer_d=16))
        self.assertTrue(any(n.startswith('L, ') for n in self.swapped(self.FLANGED, length=5)))              # L measured over the flange
        self.assertTrue(any(n.startswith('T, ') for n in self.swapped(self.FLANGED, flange_t=8, length=3)))  # T and L
        self.assertIn('H flange diameter, up to the sharp back edge', self.swapped(self.FLANGED, flange_d=12))
        self.assertIn('R at the entry end', self.swapped(self.CUSTOM, round_r=1.5))
        self.assertIn('P bore', self.swapped(self.CUSTOM, bore_nom=14.02))

    def test_wrong_details_fail(self):
        cases = ((self.STRAIGHT, dict(lead_l=1), 'lead-in at the plain end: axial length'),
                 (self.STRAIGHT, dict(lead_a='15 deg'), 'lead-in at the plain end: angle, degrees'),
                 (self.STRAIGHT, dict(outer_dev=0), 'D outside diameter, up to the lead-in'),
                 (self.STRAIGHT, dict(bore_dev=0), 'd bore'),
                 (self.MADE, dict(guide_d=10), 'guide part diameter at the plain end'),
                 (self.MADE, dict(guide_l=3.5), 'guide part length'),
                 (self.FLANGED, dict(chamfer=1), 'C0.5 on the flange front edge: axial leg'),
                 (self.CUSTOM, dict(groove_w=2), 'groove behind the flange: 1.0 mm wide, from the flange back face'),
                 (self.CUSTOM, dict(groove_d=24.7), 'groove behind the flange: diameter'))
        for code, wrong, row in cases:
            with self.subTest(code=code, wrong=wrong):
                self.assertIn(row, self.swapped(code, **wrong))

    def test_a_cone_for_the_bore_round_fails(self):
        flat = [(s, None, e) for s, _, e in build(self.STRAIGHT)]
        self.assertIn('R at the entry end', failed(self.STRAIGHT, flat))

    def test_round_at_both_ends(self):
        plain, both = 'JBHFM25-P14.00-L20.0', 'JBHFM25-P14.00-L20.0-RC'
        self.assertIn('RC: R at the plain end', failed(both, build(plain)))
        self.assertIn('the bore edge at the plain end is sharp', failed(plain, build(both)))

    def test_a_round_wider_than_the_wall_runs_out(self):
        for p, out in (('7.95', False), ('7.96', True), ('8.00', True), ('8.50', True)):
            code = f'JBHFM12-P{p}-L12.0-RC'
            part = GEN.parse(code)
            with self.subTest(code=code):
                self.assertEqual(checker.runs_out(part, sum(part.d_limits) / 2), out)
                self.assertEqual(READERS[part.design].parse(code)[0]['parameters']['plain_end'], 2 if out else 1)
                self.assertEqual(failed(code), set())
                end = max(s[0] for s, _, _ in build(code))
                self.assertTrue(part.length - .02 < end <= part.length)     # the most any text says

    def test_the_wall_condition_of_the_second_round_holds_everywhere(self):
        """p.1683: RC for a wall of 1.5 mm or more. No listed P comes under it from D 10 up, so the readers have no message for it."""
        for row in cat.MADE.values():
            if row['group'] == 'JBHF' and row['D'] >= cat.DRAWING['rc_d_min']:
                self.assertGreaterEqual((row['D'] - row['p_max']) / 2, cat.DRAWING['rc_wall_min'], row['key'])

    def test_flange_thickness_alteration(self):
        thin = 'JBHF25-P14.00-L20.0-TC3'
        profile = build(thin)
        self.assertAlmostEqual(min(s[0] for s, _, _ in profile), -3)
        self.assertAlmostEqual(max(s[0] for s, _, _ in profile), 20)           # material comes off the front face; L stays
        self.assertTrue(failed('JBHF25-P14.00-L20.0', profile))
        self.assertTrue(failed(thin, build('JBHF25-P14.00-L20.0')))

    def test_chosen_and_undrawn_values_are_never_counted(self):
        gaps = lambda code: {r[1] for r in rows_of(code) if r[0] == GAP}
        common = {'material, surface treatment and hardness', 'surface roughness and concentricity'}
        self.assertEqual(gaps(self.STRAIGHT), common)
        self.assertEqual(gaps(self.FLANGED), common | {'undercut behind the flange'})
        self.assertEqual(gaps(self.MADE), common | {'guide part length as drawn'})
        self.assertEqual(gaps('JBAF12-P8.00-L10.0'), common | {'guide part length as drawn', 'R at the entry end as drawn'})

    def test_every_section_is_a_simple_outline(self):
        """All sections of all sizes at the smallest and largest P and the shortest L, also the unused ones."""
        def simple(profile, name):
            lines = []
            for i, (s, m, e) in enumerate(profile):
                self.assertTrue(math.dist(e, profile[(i + 1) % len(profile)][0]) < 1e-9, name)
                self.assertGreater(math.dist(s, e), 5e-4, name)
                self.assertGreater(min(s[1], e[1]), 0, name)
                lines += [(s, m), (m, e)] if m else [(s, e)]
            side = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
            for i, j in itertools.combinations(range(len(lines)), 2):
                if j - i in (1, len(lines) - 1):
                    continue
                (a, b), (c, d) = lines[i], lines[j]
                self.assertFalse(side(a, b, c) * side(a, b, d) <= 0 and side(c, d, a) * side(c, d, b) <= 0, name)
        for design in DESIGNS:
            made = design.endswith('-configurable')
            for row in (c['params']['name'] for c in RECIPES[design] if c['command'] == 'config.row'):
                r = (cat.MADE if made else cat.STOCK)[row]
                bores = (f"-P{r['p_min']}-L{r['l_min']}", f"-P{r['p_max']}-L{r['l_min']}") if made else ('-' + cat.listed(r['lengths'])[0],)
                for typ, rest in itertools.product([t for t, k in cat.TYPES.items() if k['group'] == r['group']][:3], bores):
                    code = f"{typ}{r['D'] if made else r['d']}{rest}"
                    if python(code)[1]:
                        continue
                    reply = READERS[design].parse(code)[0]
                    number = values_of(design, row, reply['parameters'])
                    for name in MODES.values() if design == 'jba-flanged-configurable' else ['MainSection']:
                        simple(section(design, name, number), f'{code} {name}')
                    self.assertEqual(failed(code), set(), code)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 25)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_a_named_code_is_offered(self):
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            for code in re.findall(r'[;,] (JB\S+) is (?:offered|the bushing)|did you mean (JB[^\s?]+)', line):
                self.assertIsNone(python(''.join(code))[1], line)

    def test_starred_lengths(self):
        for row in cat.STOCK.values():
            for typ, kind in cat.TYPES.items():
                if kind['group'] == row['group'] and typ not in cat.listed(row['not_for']):
                    for length in cat.listed(row['lengths']):
                        code = f"{typ}{row['d']}-{length}"
                        refused = bool(kind['star_other']) and length in cat.listed(row['starred'])
                        self.assertEqual(python(code)[1] is not None, refused, code)

    def test_round_that_leaves_no_end_face(self):
        self.assertIsNone(self.same('JBAFH12-P7.98-L10.0')[1])
        self.assertIn('leaves no end face', self.same('JBAFH12-P7.99-L10.0')[1])
        self.assertEqual(GEN.parse('JBAFH12-P8.00-L10.0').R, 1.5)

    def test_length_ratio(self):
        self.assertIsNone(self.same('JBAF10-P4.00-L12.0')[1])
        self.assertIn('over P x 3.0', self.same('JBAF10-P4.00-L12.1')[1])
        self.assertIsNone(self.same('JBHF8-P3.20-L5.0')[1])                       # L + T = 8.0 = P x 2.5
        self.assertIn('over P x 2.5', self.same('JBHF8-P3.20-L5.1')[1])

    def test_one_spelling_per_part(self):
        self.assertEqual(self.same('jbaf10-p4-l8.5'), ('JBAF10-P4.00-L8.5', None))
        self.assertEqual(self.same('JBHF25-P14-L20-TC3-RC'), ('JBHF25-P14.00-L20.0-RC-TC3', None))
        self.assertEqual(self.same('JBA 12-10'), ('JBA12-10', None))

    def test_a_missing_hyphen_names_the_code(self):
        self.assertEqual(self.same('JBA1210'), (None, 'JBA1210: did you mean JBA12-10?'))
        self.assertEqual(self.same('JBAF10P4.00-L8.5'), (None, 'JBAF10P4.00-L8.5: did you mean JBAF10-P4.00-L8.5?'))

    def test_both_readers_agree_on_random_codes(self):
        rng = random.Random(1680)
        accepted = 0
        for _ in range(1200):
            typ = rng.choice([*cat.TYPES, *cat.NOT_OFFERED])
            if cat.is_made(typ):
                row = rng.choice([r for r in cat.MADE.values() if r['group'] == cat.TYPES.get(typ, {'group': 'JBHF'})['group']])
                p = rng.choice([row['p_min'], row['p_max'], round(rng.uniform(row['p_min'], row['p_max']), 2), '3.59', '3.6', '7.99', '08', '4.', '4.123'])
                long = rng.choice([row['l_min'], row['l_max'], round(rng.uniform(row['l_min'], min(row['l_max'], 3 * p if isinstance(p, float) else 9)), 1), '5.55'])
                code = f"{typ}{rng.choice([row['D']] * 9 + [4, 36])}-P{p}-L{long}" + rng.choice(
                    [''] * 5 + ['-RC', '-TC3', '-RC-TC4', '-TC4-RC', '-TC2', '-TC', '-RS', '-RC-RC', '-TC04', '-XX', '-A-B-C-D'])
            else:
                row = rng.choice([r for r in cat.STOCK.values() if r['group'] == cat.TYPES[typ]['group']])
                code = f"{typ}{rng.choice([row['d']] * 9 + [7, 1])}-{rng.choice([*cat.listed(row['lengths']), '9', '05'])}" + rng.choice([''] * 9 + ['-RC'])
            if rng.random() < .2:
                at = rng.randrange(len(code))
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice('-JPL1.UFH') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            accepted += ours[1] is None
            if theirs[1] == 'no template' or GENERIC.fullmatch(theirs[1] or ''):
                self.assertRegex(ours[1] or 'accepted', GENERIC, code)
            else:
                self.assertEqual(theirs, ours, code)
        self.assertGreater(accepted, 100)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name in DESIGNS:
            for table, rows in GEN.module('tables').tables(name).items():
                with (GEN.dir / f'parametric/{name}/tables/{table}').open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, table)

    def test_recipes_and_readers_are_sound(self):
        for name in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / f'parametric/{name}'), [], name)

    def test_one_plain_end_is_on_at_a_time(self):
        rules = [r for c in RECIPES['jba-flanged-configurable'] if c['command'] == 'config.rule' for r in c['params']['rules']]
        on = {r['condition']['expression']: r['effect']['feature'] for r in rules if r['effect']['value'] is False}
        off = {r['condition']['condition']['expression']: r['effect']['feature'] for r in rules if r['effect']['value'] is True}
        self.assertEqual(on, off)
        sections = {c['params']['name']: c['params']['sketch'] for c in RECIPES['jba-flanged-configurable'] if c['command'] == 'solid.revolve'}
        self.assertEqual({mode: sections[feature] for mode, feature in on.items()}, MODES)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('JBAC12-10', 'JBAF10-P4.00-L8.5', 'JBH5-8', 'JBHFM25-P14.00-L20.0', 'JBHF25-P14.00-L20.0-RC-TC3'):
            reader = READERS[GEN.parse(code).design]
            reply = reader.parse(code)[0]
            again = reader.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['part_type'] + again['rest'], code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('JBAC12-10', 'JBAF10-P4.00-L8.5', 'JBH5-8', 'JBHFM12-P8.00-L12.0-RC'):
            self.assertEqual(registry.find(code).id, ID)


if __name__ == '__main__':
    unittest.main()
