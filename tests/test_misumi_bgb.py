"""MISUMI bearings with housings: the printed values, the dots and ranges, the recipe, the check and the code readers."""
import csv
import itertools
import json
from pathlib import Path
import re
import subprocess
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/bgb/bearing-housing'
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader
from runtime import recipe_static, recipe_units, registry, rhai_static

GENERATOR = next(g for g in registry.generators() if g.id == 'misumi.bgb.bearing-housing')
cat, checker = GENERATOR.module('catalogue'), GENERATOR.module('check')
DESIGNS = ('block-single', 'block-double', 'l-shape')
READERS = rhai_reader.readers(GEN)
BEARINGS = ('623 624 605 625 606 626 608 628 6900 6000 6200 6901 6001 6201 6902 6002 6202 6903 6003 6203 6904 6004 6204 6005 6205 6006 6206').split()
EXAMPLES = {'block-single': 'BGBK6000ZZ-30', 'block-double': 'BGBW6000ZZ-25-30', 'l-shape': 'BGLK6000ZZ-30'}


def data(name):
    return {r['key']: r for r in csv.DictReader((GEN / f'data/{name}.csv').open())}


def codes(valid):
    lines = [line for line in (GEN / 'codes.txt').read_text().splitlines() if line and line[0] != '#']
    return [tuple(x.strip() for x in line.lstrip('!').partition('#')[::2]) for line in lines if (line[0] == '!') != valid]


def python(code):
    try:
        return cat.parse(code), None
    except ValueError as error:
        return None, str(error)


def commands(design):
    return json.loads((GEN / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def recipe_rows(design):
    return {c['params']['name']: {k.removeprefix('param:'): v for k, v in c['params']['values'].items()}
            for c in commands(design) if c['command'] == 'config.row'}


def build(code, **changed):
    """What inspect.measure and model.faces report for the recipe's own features, with the values the code reader hands to SolidCraft.

    Only the features' commands are evaluated here, never the parsed part: a value that drives the wrong feature shows up as a wrong size."""
    design, refusal = rhai_reader.read(GEN, code)
    assert refusal is None, refusal
    reply = READERS[design].parse(code)[0]
    v = {c['params']['name']: c['params']['expression'] for c in commands(design) if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    v.update(recipe_rows(design)[reply['configuration']])
    v.update({k: x for k, x in reply['parameters'].items() if k in v})
    v = {k: float(x) for k, x in v.items()}
    v.update(changed)

    def value(x):
        return float(eval(x, {'__builtins__': {}}, v)) if isinstance(x, str) else float(x)
    solids, faces, sketch, foot = {}, {}, [], None
    suppressed = v['chamfered'] != 1
    for c in commands(design):
        p, name = c['params'], c['params'].get('name', '').split(' (')[0]
        if c['command'] == 'sketch.line':
            sketch.append([(value(a), value(b)) for a, b in p['points']])
        elif c['command'] == 'solid.box' and p['operation'] == 'new':
            low = [value(x) for x in p['corner']]
            high = [a + value(p[k]) for a, k in zip(low, ('length', 'width', 'height'))]
            solids[p['body_name']] = (low, high)
            faces[p['body_name']] = []
        elif c['command'] == 'solid.box' and name == 'AboveFoot':
            top, back = value(p['corner'][2]), value(p['corner'][0]) + value(p['length'])
            low, high = solids['Housing']
            foot = back, top
            faces['Housing'] += [{'plane_normal': [0, 0, 1], 'centroid': [(low[0] + back) / 2, 0, top]},
                                 {'plane_normal': [-1, 0, 0], 'centroid': [back, 0, (top + high[2]) / 2]}]
        elif c['command'] == 'solid.cylinder':
            r, base, long = value(p['diameter']) / 2, [value(x) for x in p['base']], value(p['height'])
            axis = [1, 0, 0] if p['axis'] == 'X' else [0, 0, 1]
            if p['operation'] == 'new':
                solids[p['body_name']] = ([base[0], base[1] - r, base[2] - r], [base[0] + long, base[1] + r, base[2] + r])
                faces[p['body_name']] = []
            body = p.get('body_name') or p['targets'][0]
            faces[body].append({'cylinder': {'radius': r, 'origin': base, 'axis': axis}})
            along = 'XYZ'.index(p['axis'])
            for end in (base[along], base[along] + long):       # an end inside the body leaves a face
                if solids[body][0][along] < end < solids[body][1][along]:
                    center = list(base)
                    center[along] = end
                    if foot and body == 'Housing' and center[0] < foot[0] and center[2] > foot[1]:
                        continue            # in the open space above the foot
                    faces[body].append({'plane_normal': axis, 'centroid': center})
        elif c['command'] == 'solid.extrude' and not suppressed:
            low, high = solids['Housing']
            for (y1, z1), (y2, z2), _ in sketch:
                slope = (z2 - z1) / (y2 - y1)
                side = high[1] if y1 > 0 else low[1]
                a, b = (side, z1 + slope * (side - y1)), (y1 + (high[2] - z1) / slope, high[2])
                n = [0, -slope / abs(slope) * .5 ** .5, .5 ** .5]
                faces['Housing'].append({'plane_normal': n, 'centroid': [(low[0] + high[0]) / 2, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2]})
    measured = {'bodies': [{'name': n, 'closed': True, 'bbox': {'min': low, 'max': high}} for n, (low, high) in solids.items()]}
    return measured, faces


def failures(part, built):
    return [r for r in checker.evaluate(part, *built).rows if r[0] is False]


class PrintedValues(unittest.TestCase):
    def test_sizes(self):
        """Pinned to the page images of pp.1004, 1005 and 991."""
        #          d   D  dh   B  H-h  L  L1   T   M
        single = {'624': (4, 13, 9, 5, 11, 22, 14, 10, 4), '625': (5, 16, 12, 5, 12, 28, 16, 10, 4), '6000': (10, 26, 22, 8, 17, 38, 26, 15, 5),
                  '6202': (15, 35, 29, 11, 22, 44, 30, 17, 6), '6206': (30, 62, 55, 16, 36, 82, 62, 23, 10)}
        for key, want in single.items():
            r = cat.SIZES['block-single'][key]
            self.assertEqual(tuple(float(r[k]) for k in ('d', 'D', 'dh', 'B', 'top', 'L', 'L1', 'T')) + (float(r['M'][1:]),), want, key)
        double = {'624': (22, 14, 5, 'M4', '20|30', '19:29', '31:40'), '6000': (38, 26, 6, 'M5', '25|40', '23:39', '41:50'),
                  '6202': (44, 30, 7, 'M6', '35|50', '26:49', '51:60'), '6206': (82, 62, 10, 'M10', '50|60', '39:59', '61:100')}
        for key, want in double.items():
            r = cat.SIZES['block-double'][key]
            self.assertEqual((float(r['L']), float(r['L1']), float(r['G']), r['M'], r['T_select'], r['T_range_1'], r['T_range_2']), want, key)
        #            L  L1   W  W1   T   S  d1
        l_shape = {'624': (22, 12, 20, 15, 10, 5, 4.5), '625': (28, 16, 22, 16, 10, 10, 4.5), '6000': (38, 26, 27, 21, 15, 10, 5.5),
                   '6902': (42, 30, 24, 18, 12, 15, 5.5), '6202': (44, 30, 31, 24, 17, 15, 6.5), '6206': (82, 62, 43, 33, 23, 20, 11)}
        for key, want in l_shape.items():
            r = cat.SIZES['l-shape'][key]
            self.assertEqual(tuple(float(r[k]) for k in ('L', 'L1', 'W', 'W1', 'T', 'S', 'd1')), want, key)

    def test_the_three_tables_agree_on_the_bearing(self):
        for key in BEARINGS:
            rows = [tuple(cat.SIZES[d][key][k] for k in ('d', 'D', 'D_upper', 'dh', 'B', 'top', 'L')) for d in DESIGNS]
            self.assertEqual(len(set(rows)), 1, key)
        for design in DESIGNS:
            self.assertEqual(list(cat.SIZES[design]), BEARINGS)

    def test_shaft_heights(self):
        for design, key, want in (('block-single', '6000', ('25|30|40', '25', '40')), ('block-double', '6206', ('50|80', '50', '80')),
                                  ('l-shape', '6202', ('40|50', '40', '50')), ('block-single', '6202', ('30|40|50', '30', '50'))):
            r = cat.SIZES[design][key]
            self.assertEqual((r['h_select'], r['h_min'], r['h_max']), want, (design, key))

    def test_available_types(self):
        """The dots: which bearing number is sold in which type."""
        first, last = BEARINGS[:4], BEARINGS[-4:]
        for typ, r in cat.TYPES.items():
            missing = []
            if typ.startswith(('BGBWF', 'BGBWT')) or typ.endswith('S') or typ.endswith('SA'):
                missing += first
            if typ.endswith('A'):
                missing += last
            if typ.endswith('S'):
                missing += last
            self.assertEqual(r['bearings'].split('|'), [b for b in BEARINGS if b not in missing], typ)
        self.assertEqual(len(cat.TYPES), 30)

    def test_materials(self):
        p = cat.parse('BGBKS6000ZZ-30')
        self.assertEqual((p.housing_material, p.bearing_material), ('304 stainless steel or equivalent', 'stainless steel'))
        self.assertEqual(cat.parse('BGBKS6000DD-30').bearing_material, 'steel')     # rubber seals: always steel
        p = cat.parse('BGBK6000ZZ-30')
        self.assertEqual((p.surface, p.ring_material), ('electroless nickel plating', '304 stainless steel or equivalent'))
        self.assertEqual(cat.parse('BGBKB6000ZZ-30').ring_material, 'spring steel')

    def test_kkc(self):
        for code, want in (('BGBF608ZZ-25-KKC', 5), ('BGBF6000ZZ-30-KKC', 10), ('BGBF6204ZZ-50-KKC', 10), ('BGBF6005ZZ-50-KKC', 12)):
            self.assertEqual(cat.parse(code).kkc, want, code)

    def test_every_row_cites_a_known_source(self):
        known = {s['id'] for s in tomllib.loads((GEN / 'sources.toml').read_text())['source']}
        pages = {'block-single': ('S1', '1004'), 'block-double': ('S1', '1005'), 'l-shape': ('S2', '991')}
        for name, want in pages.items():
            self.assertEqual({(r['source'], r['page']) for r in data(name).values()}, {want})
        for file in (GEN / 'data').glob('*.csv'):
            for r in csv.DictReader(file.open()):
                self.assertTrue(set(re.split(r'[,; ]+', r['source'])) <= known or r['status'] == 'approximate', (file.name, r))


class Codes(unittest.TestCase):
    def test_accepted_codes_are_the_printed_ones(self):
        """Every type, bearing and seal; h swept at a listed T and T swept at a listed h: accepted exactly where the page prints it."""
        for typ, kind in data('types').items():
            for key, r in data(kind['design']).items():
                hs = {int(x) for x in r['h_select'].split('|')} if kind['h_mode'] == 'select' else set(range(int(r['h_min']), int(r['h_max']) + 1))
                ts = {None}
                if kind['design'] == 'block-double':
                    ranges = [range(int(a), int(b) + 1) for a, b in (r[c].split(':') for c in ('T_range_1', 'T_range_2'))]
                    ts = {int(x) for x in r['T_select'].split('|')} if kind['T_mode'] == 'select' else {t for span in ranges for t in span}
                for seal in ('ZZ', 'VV', 'DD'):
                    sold = key in kind['bearings'].split('|') and not (seal == 'VV' and key in ('623', '624', '605', '606'))
                    t0 = min(ts, key=lambda t: t or 0)
                    tried = [(t0, h) for h in range(0, 95)] + ([(t, min(hs)) for t in range(0, 115)] if t0 else [])
                    for t, h in tried:
                        ok = cat.problem(typ, key, seal, t, h, '', '') == ''
                        self.assertEqual(ok, sold and t in ts and h in hs, (typ, key, seal, t, h))

    def test_alterations(self):
        for typ, kind in cat.TYPES.items():
            r = cat.SIZES[kind['design']]['6000']
            t = '-25' if kind['design'] == 'block-double' else ''
            for alteration in ('KKC', 'NA', 'KCC'):
                part, why = python(f"{typ}6000ZZ{t}-{r['h_min']}-{alteration}")
                ok = alteration == 'NA' or alteration == 'KKC' and (kind['h_mode'], kind['T_mode'] == 'configure') == ('configure', False)
                self.assertEqual(part is not None, ok, (typ, alteration, why))

    def test_codes_file(self):
        good, bad = codes(True), codes(False)
        for code, _ in good:
            part, why = python(code)
            self.assertIsNone(why)
            self.assertEqual(part.code, code)
            self.assertEqual(rhai_reader.read(GEN, code), (part.design, None))
            self.assertEqual(registry.find(code).id, GENERATOR.id)
        for code, message in bad:
            self.assertEqual(python(code)[1], message)
            self.assertEqual(rhai_reader.read(GEN, code), (None, message))
        parts = [cat.parse(c) for c, _ in good]
        self.assertEqual({p.part_type for p in parts}, set(cat.TYPES))
        self.assertEqual({(p.design, p.bearing) for p in parts}, set(itertools.product(DESIGNS, BEARINGS)))
        self.assertEqual({(p.design, p.alteration) for p in parts}, set(itertools.product(DESIGNS, ('', 'KKC', 'NA'))))


class Reader(unittest.TestCase):
    def same(self, code):
        part, why = python(code)
        design, message = rhai_reader.read(GEN, code)
        if message == 'no template':
            message = why if 'ordering code' in why else message        # SolidCraft's own answer, checked below
        self.assertEqual((design, message), (part and part.design, why), code)
        if part:
            reply = READERS[design].parse(code)[0]
            self.assertEqual((reply['properties']['part_number'], reply['configuration']), (part.code, 'B' + part.bearing), code)
        return part

    def test_reader_matches_parser(self):
        """Every type and bearing with values at, inside and just outside the printed limits, and every alteration."""
        n = 0
        for typ, kind in cat.TYPES.items():
            for i, key in enumerate(BEARINGS):
                r = cat.SIZES[kind['design']][key]
                hs = [int(r['h_min']) - 1, int(r['h_min']), int(r['h_min']) + 1, int(r['h_max']), int(r['h_max']) + 1]
                ts = [None]
                if kind['design'] == 'block-double':
                    a, b = r['T_range_1'].split(':')
                    c, d = r['T_range_2'].split(':')
                    ts = [int(a) - 1, int(a), int(b), int(b) + 1, int(c), int(d), int(d) + 1, int(r['T_select'].split('|')[0])]
                pairs = [(t, hs[1]) for t in ts] + [(ts[-1], h) for h in hs]
                for j, (t, h) in enumerate(pairs):
                    seal = ('ZZ', 'VV', 'DD')[(i + j) % 3]
                    alteration = ('', '', '-KKC', '-NA', '-KCC')[(i + j) % 5]
                    n += self.same(f'{typ}{key}{seal}' + (f'-{t}' if t is not None else '') + f'-{h}{alteration}') is not None
        self.assertGreater(n, 1000)

    def test_spellings(self):
        """Case, separators, leading zeros, decimals and missing hyphens get one answer from both sides."""
        for code in ('bgbk6000zz-30', 'BGBK 6000ZZ-30', 'BGBK6000 ZZ-30', 'BGBK-6000-ZZ-30', 'BGBK  6000ZZ-30', 'BGBK6000ZZ--30', 'BGBK6000ZZ-030',
                     'BGBK6000ZZ-30-', 'BGBK6000ZZ_30', 'BGBF6000ZZ-30-kkc', 'BGBK6000ZZ-30.0', 'BGBK6000ZZ-30-XX', 'BGBK6000ZZ-1000',
                     'BGBW6000ZZ-25', 'BGLK6000ZZ-25-30', 'BGBW6000ZZ2530', 'BGBK6000ZZ30', 'BGLF6000ZZ30-KKC', 'BGBK', 'BGXK6000ZZ-30', 'BGHK6000ZZ-30'):
            self.same(code)
        for code in ('BGBK6000ZZ-30', 'BGBWF6000ZZ-25-35-KKC', 'BGLF6000DD-30-NA'):
            for i in (i for i, x in enumerate(code) if x == '-'):
                loose = code[:i] + code[i + 1:]
                self.same(loose)
                self.assertEqual(python(loose)[1], f'{loose}: did you mean {code}?')

    def test_first_design_names_the_default_refusal(self):
        first = sorted(p.parent for p in GEN.glob('parametric/*/generator.toml'))[0]
        self.assertEqual(tomllib.loads((first / 'generator.toml').read_text())['name'], cat.FIRST_NAME)

    def test_static_rules(self):
        for design in DESIGNS:
            folder = GEN / 'parametric' / design
            self.assertEqual(rhai_static.check((folder / 'generator.rhai').read_text()), [])
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual(recipe_units.check(commands(design))[0], [])
            names = [c['params']['name'] for c in commands(design) if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)


class Recipe(unittest.TestCase):
    COLUMNS = {'bore_d': 'd', 'outer_d': 'D', 'relief_d': 'dh', 'bearing_b': 'B', 'top_h': 'top', 'housing_l': 'L', 'hole_pitch': 'L1', 'thickness': 'T',
               'hole_inset': 'G', 'tap_d': 'M', 'foot_w': 'W', 'hole_from_back': 'W1', 'foot_h': 'S', 'mount_d': 'd1'}

    def test_rows_match_data(self):
        for design in DESIGNS:
            table, rows = data(design), recipe_rows(design)
            self.assertEqual(set(rows), {'B' + k for k in table})
            for key, r in table.items():
                got = {k: float(x) for k, x in rows['B' + key].items()}
                want = {p: float(r[c].lstrip('M')) for p, c in self.COLUMNS.items() if c in r}
                want['kkc_c'] = cat.kkc_of(float(r['d']))
                if design != 'block-double':
                    want['ring_t'] = cat.ring_thickness(float(r['D']))
                self.assertEqual(got, want, (design, key))

    def test_built_parts_pass(self):
        """The recipe's features, sized by the reader's reply, measure as the page prints them: every code of codes.txt."""
        for code, _ in codes(True):
            self.assertEqual(failures(cat.parse(code), build(code)), [], code)

    def test_each_value_drives_its_feature(self):
        """A wrong recipe value fails the row of the printed letter it stands for."""
        rows = {'bore_d': 'bore d 10', 'outer_d': 'D bearing seat: one cylinder', 'relief_d': 'dh bore: one cylinder', 'bearing_b': 'B ', 'top_h': 'H overall height',
                'height': 'D bearing seat: h above the mounting face', 'housing_l': 'L housing width', 'hole_pitch': 'hole 1: L1/2 from the center',
                'thickness': 'T housing thickness', 'hole_inset': 'hole 1: G from the end face', 'tap_d': 'hole 1: M5 tapped hole',
                'foot_w': 'W overall depth', 'hole_from_back': 'hole 1: W1 from the back face', 'foot_h': 'S foot thickness', 'mount_d': 'hole 1: d1 mounting hole',
                'shoulder': '2 shoulder: seat face', 'tap_ratio': 'hole 1: M x 1.5 threaded depth'}
        for design, code in EXAMPLES.items():
            part = cat.parse(code)
            if design == 'l-shape':
                rows['thickness'] = 'retaining ring face at x = T'        # x = 0 is the front of the upright
            names = {c['params']['name'] for c in commands(design) if c['command'] == 'parameters.add'}
            for name, letter in rows.items():
                if name not in names:
                    continue
                right = next(c['params']['expression'] for c in commands(design) if c['command'] == 'parameters.add' and c['params']['name'] == name)
                bad = [r[1] for r in failures(part, build(code, **{name: float(right) + .5}))]
                self.assertTrue([b for b in bad if letter in b if letter != 'B ' or b.startswith('B ')], (design, name, bad))

    def test_appearance_is_not_checked(self):
        for code in ('BGBK6000ZZ-30-NA', 'BGLK6000ZZ-30-NA', 'BGBW6000ZZ-25-30-NA'):
            self.assertEqual(failures(cat.parse(code), build(code, na_gap=9)), [])
        self.assertEqual(failures(cat.parse('BGBK6000ZZ-30'), build('BGBK6000ZZ-30', ring_t=1.2)), [])

    def test_wrong_state_fails(self):
        for code, change in (('BGBF6000ZZ-30-KKC', {'chamfered': 0}), ('BGBF6000ZZ-30', {'chamfered': 1}), ('BGBF6000ZZ-30-KKC', {'kkc_c': 5}),
                             ('BGLF6000ZZ-30-NA', {'loose': 0}), ('BGBWF6000ZZ-25-30', {'loose': 1})):
            self.assertTrue(failures(cat.parse(code), build(code, **change)), (code, change))
        measured, faces = build('BGLK6000ZZ-30')
        faces['Housing'].append({'plane_normal': [0, 0, 1], 'centroid': [15 - 21, 13, 9]})       # a mounting hole that ends inside the foot
        self.assertEqual([r[1] for r in failures(cat.parse('BGLK6000ZZ-30'), (measured, faces))], ['hole 2: through hole, flat ends inside the foot'])
        measured, faces = build('BGBK6000ZZ-30')
        measured['bodies'].pop()
        self.assertTrue(failures(cat.parse('BGBK6000ZZ-30'), (measured, faces)))

    def test_the_draft_values_fail(self):
        """Values of the first reading that the 2019 US page corrected."""
        for code, wrong in (('BGBK6202ZZ-40', {'housing_l': 50}), ('BGBK6202ZZ-40', {'hole_pitch': 44}), ('BGBW6202ZZ-35-40', {'housing_l': 50}),
                            ('BGLK625ZZ-20', {'foot_h': 5}), ('BGLK6902ZZ-40', {'foot_h': 10})):
            self.assertEqual(failures(cat.parse(code), build(code)), [])
            self.assertTrue(failures(cat.parse(code), build(code, **wrong)), (code, wrong))

    def test_walls_stay_solid(self):
        """The smallest h and T of every size: holes, seats, groove and chamfer keep material between them."""
        for typ in ('BGBF', 'BGLF', 'BGBWF', 'BGBWT'):
            kind = cat.TYPES[typ]
            for key in kind['bearings'].split('|'):
                r = cat.SIZES[kind['design']][key]
                t = '-' + (r['T_range_1'].split(':')[0] if typ == 'BGBWT' else r['T_select'].split('|')[0]) if kind['design'] == 'block-double' else ''
                p = cat.parse(f"{typ}{key}ZZ{t}-{r['h_min']}")
                outer = p.D / 2 + (p.ring_t or 0) / 2
                self.assertGreater(min(p.top, p.L / 2) - outer, 1.5, p.code)
                self.assertGreater((p.L / 2 + p.top - p.kkc) / 2 ** .5 - outer, 1.5, p.code)
                self.assertTrue(p.d < p.dh < p.D, p.code)
                if p.M:
                    self.assertGreater(p.h - outer - p.tap_depth if p.L1 / 2 - p.M / 2 < outer else 9, 0, p.code)
                    self.assertGreater((p.L - p.L1 - p.M) / 2, 1, p.code)
                if p.double:
                    self.assertGreaterEqual(p.T - 2 * p.B, 2, p.code)
                    self.assertGreater(p.T - 2 * p.G - p.M, 1, p.code)
                else:
                    self.assertGreater(p.T - p.shoulder - p.B - p.ring_t, 1, p.code)
                if p.W:
                    self.assertGreater(p.h - p.dh / 2 - p.S, 0, p.code)
                    self.assertTrue(p.T < p.W1 - p.d1 / 2 and p.W1 + p.d1 / 2 < p.W, p.code)

    def test_tables_follow_data(self):
        done = subprocess.run([sys.executable, str(ROOT / 'tools/tables'), '--check', str(GEN)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


if __name__ == '__main__':
    unittest.main()
