"""MISUMI smooth idlers with bearings: the printed values, the recipe rows, the check on the recipe's own shape and the two code readers."""
import copy
import csv
import json
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from runtime.check import GAP
from tests import rhai_reader

ID = 'misumi.afbd.idler'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/smooth-idler'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['smooth-idler']
COMMANDS = json.loads((PKG / 'smooth-idler.recipe.json').read_text())['commands']
ROWS = {c['params']['name']: c['params']['values'] for c in COMMANDS if c['command'] == 'config.row'}

# 2019 US p.1428, typed from the page: W, D -> F, A, S, bearing, d, B, retaining ring number, all four materials.
CENTER = {('9', 20): (25, 5, 2.5, '695', 5, 4, 13, False), ('9', 25): (30, 5, 2.5, '695', 5, 4, 13, True),
          ('10', 25): (30, 6, 2.5, '696', 6, 5, 15, False), ('11', 25): (30, 7, 3, '696', 6, 5, 15, True),
          ('11.5', 25): (30, 7.5, 3.25, '696', 6, 5, 15, True), ('14', 30): (35, 9, 4, '698', 8, 6, 19, False),
          ('15', 30): (35, 11, 4.5, '698', 8, 6, 19, True), ('16', 40): (48, 11, 4, '6000', 10, 8, 26, True),
          ('19', 30): (36, 14, 6.5, '698', 8, 6, 19, False), ('19', 35): (45, 14, 5.5, '628', 8, 8, 24, True),
          ('19', 45): (55, 14, 5, '6200', 10, 9, 30, True), ('22', 35): (45, 17, 7, '6000', 10, 8, 26, False),
          ('22', 45): (55, 17, 6.5, '6200', 10, 9, 30, True), ('26', 40): (48, 21, 9, '6000', 10, 8, 26, False),
          ('26', 45): (55, 21, 8.5, '6200', 10, 9, 30, False), ('26', 50): (58, 21, 8.5, '6200', 10, 9, 30, True)}
# W, Nominal -> D, F, A, bearing, d, B.
BOTH = {('9', '15'): (15, 18, 5, '675', 5, 2.5), ('9', '20W'): (20, 25, 5, '676', 6, 3), ('11', '15'): (15, 18, 7, '675', 5, 2.5),
        ('11', '20'): (20, 25, 7, '676', 6, 3), ('11.5', '15'): (15, 18, 7.5, '675', 5, 2.5), ('11.5', '20'): (20, 25, 7.5, '676', 6, 3),
        ('15', '20'): (20, 25, 11, '686', 6, 5), ('15', '25'): (25, 30, 11, '688', 8, 5), ('19', '25'): (25, 32, 14, '688', 8, 5),
        ('19', '30W'): (30, 36, 14, '688', 8, 5), ('22', '25'): (25, 32, 17, '688', 8, 5), ('22', '35W'): (35, 45, 17, '6000', 10, 8),
        ('26', '40W'): (40, 48, 21, '6000', 10, 8), ('26', '45W'): (45, 55, 21, '6201', 12, 10), ('27', '60'): (60, 67, 22, '6201', 12, 10),
        ('32', '45'): (45, 55, 27, '6201', 12, 10), ('32', '65'): (65, 74, 27, '6201', 12, 10), ('37', '55'): (55, 67, 32, '6201', 12, 10),
        ('37', '65'): (65, 74, 32, '6201', 12, 10), ('45', '70'): (70, 80, 40, '6202', 15, 11), ('49', '60'): (60, 67, 44, '6202', 15, 11),
        ('49', '70'): (70, 80, 44, '6202', 15, 11), ('58', '60'): (60, 67, 53, '6202', 15, 11), ('59', '70'): (70, 80, 54, '6202', 15, 11)}
# p.1028 and p.1025: bearing -> d, D, B, dh max.
BEARINGS = {'675': (5, 8, 2.5, 7.4), '695': (5, 13, 4, 11.4), '676': (6, 10, 3, 9.3), '686': (6, 13, 5, 11.8), '696': (6, 15, 5, 13.4),
            '688': (8, 16, 5, 14.4), '698': (8, 19, 6, 17), '628': (8, 24, 8, 22), '6000': (10, 26, 8, 24), '6200': (10, 30, 9, 26),
            '6201': (12, 32, 10, 28), '6202': (15, 35, 11, 31)}
FLANGE_FEATURES = ['FlangeShoulder', 'FlangeLeftProfile', 'FlangeLeft', 'FlangeRightProfile', 'FlangeRight']
FAR_FEATURES = ['BearingSeatFar', 'BearingRingFar', 'BearingBoreFar']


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


def configuration(code):
    return READER.parse(code)[0]['configuration']


def merged(spans):
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1] + 1e-9:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


class Built:
    """The replies SolidCraft gives for one recipe row, worked out from the recipe's own commands.

    Every solid turns about X, so a body is a set of (x, r) cells. The part of a flange outside the belt surface is not made of such cells: it is
    added as the cone it is, with a circle at each of its corners.
    """

    def __init__(self, row, **changes):
        values = {c['params']['name']: c['params']['expression'] for c in COMMANDS if c['command'] == 'parameters.add'}
        values.update({k.removeprefix('param:'): v for k, v in ROWS[row].items() if k.startswith('param:')})
        self.values = {k: float(v) for k, v in values.items() if k not in ('part_type', 'width_code', 'nominal')}
        self.values.update(changes)
        self.off = {k.removeprefix('suppress:') for k, v in ROWS[row].items() if k.startswith('suppress:') and v}
        self.bodies, self.slopes, points = {}, [], {}
        last = None
        for c in COMMANDS:
            kind, p = c['command'], c['params']
            if kind == 'sketch.create':
                last = p['name']
            elif kind == 'sketch.line':
                points[last] = [(self.at(x), self.at(r)) for x, r in p['points']]
            elif kind == 'solid.cylinder' and p['name'] not in self.off:
                x = self.at(p['base'][0])
                box = (x, x + self.at(p['height']), 0, self.at(p['diameter']) / 2)
                if p['operation'] == 'new':
                    self.bodies[p['body_name']] = [('add', box)]
                else:
                    self.bodies[p.get('targets', ['Idler'])[0]].append(('cut' if p['operation'] == 'cut' else 'add', box))
            elif kind == 'solid.revolve' and p['name'] not in self.off:
                self.flange(points[p['sketch']])
            elif kind.startswith('solid.') and p['name'] not in self.off:
                raise AssertionError(f'{kind}: not known here')

    def at(self, value):
        return float(eval(str(value), {'__builtins__': {}}, self.values))

    def flange(self, corners):
        belt = self.values['belt_d'] / 2
        root = [p for p in corners if p[1] <= belt + 1e-9]
        xs, rs = [p[0] for p in root], [p[1] for p in root]
        self.bodies['Idler'].append(('add', (min(xs), max(xs), min(rs), max(rs))))
        self.slopes += [p for p in corners if p[1] >= belt - 1e-9]

    def body(self, name):
        steps = self.bodies[name]
        xs = sorted({v for _, b in steps for v in b[:2]})
        rs = sorted({v for _, b in steps for v in b[2:]})

        def solid(x, r):
            state = False
            for what, (x0, x1, r0, r1) in steps:
                if x0 < x < x1 and r0 < r < r1:
                    state = what == 'add'
            return state
        columns = {x: merged((r0, r1) for r0, r1 in zip(rs, rs[1:]) if solid((x + x1) / 2, (r0 + r1) / 2)) for x, x1 in zip(xs, xs[1:])}
        walls, corners = {}, set()
        for x, x1 in zip(xs, xs[1:]):
            for r in {v for span in columns[x] for v in span} - {0}:
                walls.setdefault(r, []).append((x, x1))
        for r, spans in walls.items():
            corners |= {(x, r) for span in merged(spans) for x in span}
        used = [x for x in columns if columns[x]]
        low, high = min(used), max(x1 for x, x1 in zip(xs, xs[1:]) if columns[x])
        slopes = self.slopes if name == 'Idler' else []
        outer = max([r for _, r in corners] + [r for _, r in slopes])
        low, high = min([low] + [x for x, _ in slopes]), max([high] + [x for x, _ in slopes])
        corners |= set(slopes)
        box = {'min': [low, -outer, -outer], 'max': [high, outer, outer]}
        faces = [{'cylinder': {'radius': r, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}} for r in [*walls, *({r for _, r in slopes if r == outer})]]
        edges = [{'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]} for x, r in corners]
        return {'name': name, 'closed': True, 'bbox': box}, faces, edges

    def replies(self, mirrored=False):
        bodies, faces, edges = [], {}, {}
        for name in self.bodies:
            body, faces[name], edges[name] = self.body(name)
            if mirrored:
                width = self.values['width']
                low, high = body['bbox']['min'][0], body['bbox']['max'][0]
                body['bbox']['min'][0], body['bbox']['max'][0] = width - high, width - low
                edges[name] = [{k: [width - v[0], *v[1:]] for k, v in e.items()} for e in edges[name]]
            bodies.append(body)
        if mirrored and len(self.bodies) == 3:             # the names follow the place: Bearing 1 is the left one
            bodies[1]['name'], bodies[2]['name'] = 'Bearing 2', 'Bearing 1'
        return {'bodies': bodies}, faces, edges


def failed(code, built=None, mirrored=False):
    rows = checker.evaluate(GEN.parse(code), *(built or Built(configuration(code))).replies(mirrored))
    return {r[1] for r in rows.rows if not r[0] and r[0] != GAP}


class Printed(unittest.TestCase):
    def test_center_bearing_table(self):
        rows = {(r['W'], r['D']): (r['F'], r['A'], r['S'], r['bearing'], r['d'], r['B'], int(r['ring_rtws'].removeprefix('RTWS')), r['steel'] == 'yes')
                for r in cat.SIZES.values() if r['table'] == 'center'}
        self.assertEqual(rows, CENTER)
        for r in cat.SIZES.values():
            if r['table'] == 'center':
                self.assertEqual((r['key'], r['nominal']), (f"{r['W']}-{r['D']}", str(r['D'])))
                self.assertEqual(r['ring_rtwn'], r['ring_rtws'].replace('RTWS', 'RTWN'))

    def test_both_sides_bearing_table(self):
        rows = {(r['W'], r['nominal']): (r['D'], r['F'], r['A'], r['bearing'], r['d'], r['B']) for r in cat.SIZES.values() if r['table'] == 'both'}
        self.assertEqual(rows, BOTH)
        for r in cat.SIZES.values():
            if r['table'] == 'both':
                self.assertEqual((r['key'], r['steel'], r['S'], r['ring_rtws']), (f"{r['W']}-{r['nominal']}", 'no', None, None))
                twin = f"{r['W']}-{r['D']}"                       # the W marks a size that also exists with one bearing
                self.assertEqual(r['nominal'].endswith('W'), twin != r['key'] and twin in cat.SIZES, r['key'])

    def test_the_letters_add_up_to_W(self):
        for r in cat.SIZES.values():
            if r['table'] == 'center':
                self.assertEqual(float(r['W']), 2 * r['S'] + r['B'], r['key'])
            else:
                self.assertGreater(float(r['W']), 2 * r['B'], r['key'])
            self.assertIn(float(r['W']) - r['A'], (4, 5), r['key'])

    def test_bearings_agree_with_the_idler_page(self):
        self.assertEqual({k: (b['d'], b['D'], b['B'], b['dh_max']) for k, b in cat.BEARINGS.items()}, BEARINGS)
        for r in cat.SIZES.values():
            bearing = cat.BEARINGS[r['bearing']]
            self.assertEqual((r['d'], r['B']), (bearing['d'], bearing['B']), r['key'])

    def test_belt_widths(self):
        want = {'9': ('none', '040'), '10': ('019', 'none'), '11': ('none', '060'), '11.5': ('025', 'none'), '14': ('031', 'none'), '15': ('037', '100'),
                '16': ('037', '100'), '19': ('050', 'none'), '22': ('none', '150'), '26': ('075', 'none'), '27': ('none', '200'), '32': ('100', '250'),
                '37': ('none', '300'), '45': ('150', 'none'), '49': ('none', '400'), '58': ('none', '500'), '59': ('200', 'none')}
        for r in cat.SIZES.values():
            self.assertEqual((r['belt_inch'], r['belt_mm']), want[r['W']], r['key'])

    def test_types(self):
        for typ, kind in cat.TYPES.items():
            self.assertEqual(kind['flanged'], 'yes' if typ.endswith('DF') else 'no')
            self.assertEqual(kind['ring'], 'ring_rtwn' if typ.startswith('B') else 'ring_rtws')
            self.assertEqual(kind['material'], {'A': '2000 series aluminum alloy', 'S': '304 stainless steel'}.get(typ[0], '1045 carbon steel or equivalent'))
            self.assertEqual(kind['bearing_material'], 'stainless steel' if typ[0] == 'S' else 'steel')
            self.assertEqual(kind['surface'], {'A': 'clear anodize', 'B': 'black oxide', 'M': 'electroless nickel plating', 'S': 'none printed'}[typ[0]])

    def test_the_number_of_codes_the_readme_states(self):
        self.assertEqual(sum(cat.offered(t, k) for t in cat.TYPES for k in cat.SIZES), 134)
        self.assertIn('134 codes', (GEN.dir / 'README.md').read_text())


class Shape(unittest.TestCase):
    def test_every_recipe_row_is_its_printed_row(self):
        want = {}
        sizes = [(w, str(d), d, f, a, s, brg, bore, b) for (w, d), (f, a, s, brg, bore, b, _, _) in CENTER.items()]
        sizes += [(w, n, d, f, a, None, brg, bore, b) for (w, n), (d, f, a, brg, bore, b) in BOTH.items()]
        for w, nominal, d, f, a, s, brg, bore, b in sizes:
            for flanged in (False, True):
                width, center = float(w), s is not None
                numbers = dict(width=width, belt_d=d, flange_d=f, belt_a=a, belt_w=a if flanged else width, bore_d=bore, outer_d=BEARINGS[brg][1],
                               shoulder_d=BEARINGS[brg][3], bearing_b=b, bearing_x=s if center else 0, seat_x=s if center else -1,
                               seat_l=width - s + 1 if center else b + 1)
                row = {'param:' + k: float(v) for k, v in numbers.items()}
                row.update({'suppress:' + k: not flanged for k in FLANGE_FEATURES} | {'suppress:' + k: center for k in FAR_FEATURES})
                want[f'{w}-{nominal}' + ('-F' if flanged else '')] = row
        self.assertEqual({n: {k: v if isinstance(v, bool) else float(v) for k, v in r.items()} for n, r in ROWS.items()}, want)

    def test_drawing_only_sizes_are_the_ones_in_the_data(self):
        defaults = {c['params']['name']: c['params']['expression'] for c in COMMANDS if c['command'] == 'parameters.add'}
        self.assertEqual({k: float(defaults[k]) for k in cat.APPEARANCE}, {k: float(v) for k, v in cat.APPEARANCE.items()})
        self.assertFalse(set(cat.APPEARANCE) & {k.removeprefix('param:') for r in ROWS.values() for k in r})

    def test_walls_stay_solid(self):
        """The approximate shoulders leave material around the bearing, and the flange lies outside A and inside W, in every size."""
        for key, r in cat.SIZES.items():
            shoulder = r['D'] - 2 * cat.APPEARANCE['flange_step']
            bearing = cat.BEARINGS[r['bearing']]
            self.assertGreaterEqual(shoulder - bearing['D'], 2, key)
            self.assertTrue(r['d'] < bearing['dh_max'] < bearing['D'], key)
            self.assertGreater((float(r['W']) - r['A']) / 2, cat.APPEARANCE['flange_t'] + cat.APPEARANCE['rim_gap'], key)

    def test_every_offered_code_passes_its_check(self):
        for typ in cat.TYPES:
            for key in cat.SIZES:
                if cat.offered(typ, key):
                    with self.subTest(code=typ + key):
                        self.assertEqual(failed(typ + key), set())

    def test_a_mirrored_center_bearing_fails(self):
        for code in ('AFBD9-20', 'AFDF16-40', 'SFDF26-50'):
            wrong = failed(code, mirrored=True)
            self.assertIn('left opening: smaller than the bearing, wider than its bore', wrong, code)
            self.assertIn('right opening: as wide as the bearing', wrong, code)
        self.assertEqual(failed('AFDF26-40W', mirrored=True), set())             # symmetric on the page

    def test_swapped_letters_fail(self):
        swaps = {('belt_d', 'flange_d'): 'D belt surface', ('belt_d', 'width'): 'W length of the roller',
                 ('bore_d', 'bearing_b'): 'Bearing 1: d bore'}
        for code in ('AFDF9-20', 'AFDF16-40', 'AFDF19-45', 'AFDF11-15', 'AFDF59-70'):
            row = configuration(code)
            values = Built(row).values
            for (a, b), name in swaps.items():
                if (a, b) == ('belt_d', 'width') and values['width'] <= values['outer_d']:
                    continue                              # a roller of diameter W would lie inside the bearing seat: no part at all
                if (a, b) == ('belt_d', 'flange_d'):
                    built = Built(row, belt_d=values['flange_d'], flange_d=values['flange_d'] + 1)          # D where the page has F
                else:
                    built = Built(row, **{a: values[b], b: values[a]})
                self.assertIn(name, failed(code, built), (code, a, b))
            self.assertIn('A clear width between the flanges at the belt surface',
                          failed(code, Built(row, belt_a=values['width'] - 2, belt_w=values['width'] - 2)), code)

    def test_S_and_B_swapped_fail(self):
        for code in ('AFBD9-20', 'AFDF19-45'):
            part = GEN.parse(code)
            built = Built(configuration(code), bearing_x=part.B, seat_x=part.B, seat_l=part.W - part.B + 1, bearing_b=part.W - 2 * part.B)
            wrong = failed(code, built)
            self.assertLessEqual({'S left: left end face to the bearing', 'S right: bearing to the right end face', 'Bearing 1: B width'}, wrong, code)

    def test_a_small_error_in_any_printed_size_fails(self):
        """0.02 mm on one number of the recipe must fail the row of its letter."""
        rows = {'width': 'W length of the roller', 'belt_d': 'D belt surface', 'flange_d': 'F flange diameter (Y)',
                'bore_d': 'Bearing 1: d bore', 'outer_d': 'Bearing 1: outer diameter', 'bearing_b': 'Bearing 1: B width'}
        for code in ('AFDF9-20', 'AFDF26-50', 'AFDF9-15', 'AFDF59-70'):
            for name, row in rows.items():
                values = Built(configuration(code)).values
                self.assertIn(row, failed(code, Built(configuration(code), **{name: values[name] + .02})), (code, name))
        a = Built('16-40').values
        self.assertIn('S left: left end face to the bearing', failed('AFBD16-40', Built('16-40', bearing_x=a['bearing_x'] + .02)))
        self.assertIn('bearing seat: shoulder on the left, S from the left end face', failed('AFBD16-40', Built('16-40', seat_x=a['seat_x'] + .02)))

    def test_the_kind_of_idler_is_checked(self):
        """A flange too many or missing, and one bearing in place of two, fail."""
        self.assertIn('D roller diameter, no flange (Y)', failed('AFBD16-40', Built('16-40-F')))
        self.assertIn('F flange diameter (Y)', failed('AFDF16-40', Built('16-40')))
        self.assertIn('closed bodies', failed('AFBD9-20', Built('9-20W')))
        two = Built('26-40W-F').replies()
        body = copy.deepcopy(two[0]['bodies'])
        body[2]['bbox']['min'][0] -= 1
        body[2]['bbox']['max'][0] -= 1
        rows = checker.evaluate(GEN.parse('AFDF26-40W'), {'bodies': body}, two[1], two[2]).rows
        self.assertEqual({r[1] for r in rows if not r[0] and r[0] != GAP}, {'right bearing: flush with the right end face'})

    def test_a_flange_that_leans_inward_fails(self):
        built = Built('16-40-F')
        belt, low = built.values['belt_d'] / 2, (16 - 11) / 2
        built.slopes = [(2 * low - x if x < 8 and r > belt else x, r) for x, r in built.slopes]
        self.assertEqual(failed('AFDF16-40', built), {'F left flange rim: between A and the left end face'})


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code, double in (('AFBD9-20', False), ('AFBD11-15', True)):
            self.assertEqual(self.same(code), (code, None))
            self.assertEqual(GEN.parse(code).double, double)

    def test_every_type_with_every_size(self):
        """All eight types in the sizes with a dot in the material columns, only AFBD and AFDF in the others."""
        steel = {f'{w}-{d}' for (w, d), row in CENTER.items() if row[7]}
        self.assertEqual(len(steel), 9)
        for typ in cat.TYPES:
            for key in cat.SIZES:
                code = typ + key
                accepted = self.same(code)[1] is None
                self.assertEqual(accepted, typ[0] == 'A' or key in steel, code)

    def test_one_spelling_per_part(self):
        for code in ('afdf26-40w', 'AFDF-26-40W', 'AFDF 26-40W'):
            self.assertEqual(self.same(code), ('AFDF26-40W', None))

    def test_the_W_at_the_end_decides_how_many_bearings(self):
        self.assertEqual((GEN.parse('AFBD9-20').bearing, GEN.parse('AFBD9-20W').bearing), ('695ZZ', '676ZZ'))
        self.assertEqual([READER.parse(c)[0]['properties']['bearings'] for c in ('AFBD9-20', 'AFBD9-20W')], ['695ZZ', '676ZZ x 2'])

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 12)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_sample_codes_build_every_row(self):
        self.assertEqual({configuration(l.code) for l in GEN.codes() if l.valid}, set(ROWS))

    def test_a_suggested_code_is_offered(self):
        for typ in cat.TYPES:
            for width in cat.WIDTHS:
                for nominal in ('15', '20', '20W', '25W', '30', '30W', '45W', '60W', '70'):
                    message = self.same(f'{typ}{width}-{nominal}')[1] or ''
                    if meant := re.search(r'did you mean (\S+)\?', message):
                        self.assertEqual(self.same(meant[1]), (meant[1], None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1428)
        kinds = [*cat.TYPES, *cat.NOT_MODELED, 'afbd', 'AFBF']
        for _ in range(900):
            code = (rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice([*cat.WIDTHS, '12', '09', '9.0', '11.', '123456'])
                    + rng.choice(['-', '-', '-', '', '--', '.']) + rng.choice(['15', '20', '20W', '20w', '25', '40W', '45', '60', '70', '020', '1000', 'W', '20WW']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BW0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_cap_screws_refuse_the_stainless_idlers(self):
        """SFB is a cap screw type too: its template can read SFBD9-25, but no cap screw is ever made of an idler code."""
        screws = next(g for g in registry.generators() if g.id == 'misumi.cb.cap-screw')
        for key in cat.SIZES:
            self.assertIsNone(rhai_reader.read(screws.dir, f'SFBD{key}')[0], key)
            with self.assertRaises(ValueError):
                screws.parse(f'SFBD{key}')

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('AFBD9-20', 'AFDF26-40W', 'SFDF11.5-25'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('smooth-idler').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        self.assertNotIn('g', [c['params']['name'] for c in COMMANDS if c['command'] == 'parameters.add'])

    def test_part_text(self):
        plain, flanged = (READER.parse(c)[0]['properties'] for c in ('BFBD16-40', 'AFDF26-40W'))
        self.assertEqual((plain['retaining_ring'], plain['flange_material'], plain['surface']), ('RTWN26', 'no flange', 'black oxide'))
        self.assertEqual((flanged['retaining_ring'], flanged['flange_material']), ('none', 'aluminum alloy'))
        self.assertIn('not a printed dimension', flanged['description'])
        self.assertNotIn('flange', plain['description'])
        self.assertIn('retaining ring and its groove are not modeled', plain['description'])
        self.assertNotIn('retaining ring', flanged['description'])
        self.assertEqual(READER.parse('AFBD15-30')[0]['properties']['applicable_belt_width'], 'inch code 037, mm code 100')

    def test_a_design_reads_back_as_its_code(self):
        for code in ('AFBD11.5-25', 'AFDF26-40W'):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['width_code'] + '-' + values['nominal'], code)


if __name__ == '__main__':
    unittest.main()
