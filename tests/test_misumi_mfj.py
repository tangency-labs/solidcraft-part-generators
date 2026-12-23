"""MISUMI large bore Oldham couplings: the printed values, the scaled values, the check, the recipes and the two code readers."""
import copy
import json
import math
from pathlib import Path
import random
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

ID = 'misumi.mfj.oldham-coupling'
GEN = next(g for g in registry.generators() if g.id == ID)
DESIGNS = ('set-screw', 'set-screw-keyed', 'clamp', 'clamp-rigid')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)

# 2019 US pp.1110 and 1111, typed from the page: bores, d3, L, l, F, M, A, LDC range.
SIZES = {
    'set44': ([14, 15, 16, 18, 20, 22], 22.5, 46, 15, 7.5, 6, None, (14, 22)),
    'set55': ([18, 20, 22, 25, 26], 28, 57, 19, 9.5, 8, None, (18, 26)),
    'set70': ([22, 25, 28, 30, 35, 38], 39, 77, 25, 12.5, 10, None, (22, 38)),
    'clamp44': ([14, 15, 16, 18, 20], 22.5, 46, 15, 7.5, 5, 14.5, (14, 20)),
    'clamp55': ([18, 20, 22, 25], 28, 57, 19, 9.5, 6, 17, (18, 25)),
    'clamp70': ([22, 25, 28, 30, 35], 39, 77, 25, 12.5, 8, 24, (22, 35)),
    'rigid45': ([15, 16, 18, 20], 22.5, 43.6, 15, 7.5, 5, None, (15, 20)),
    'rigid55': ([20, 22, 24, 25], 29, 49.4, 17, 8.5, 6, None, (20, 25)),
    'rigid70': ([25, 28, 30, 35], 36, 57.0, 20, 10, 8, None, (25, 35)),
    'rigidclamp45': ([15, 16, 18, 20], 22.5, 46, 16.2, 6, 5, 14.5, (15, 20)),
    'rigidclamp55': ([20, 22, 24, 25], 29, 57, 20.8, 7, 6, 18.5, (20, 25)),
}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


def design_of(part):
    if part.family == 'rigidclamp':
        return 'clamp-rigid'
    if part.family == 'clamp':
        return 'clamp'
    return 'set-screw-keyed' if part.part_type in ('MFJWK', 'MFJGWK') else 'set-screw'


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def values(code):
    """The recipe's parameter values for `code` (its configuration row and what the reader sends) and the features the row suppresses."""
    design = design_of(GEN.parse(code))
    reply = READERS[design].parse(code)[0]
    row = next(c['params'] for c in recipe(design) if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    out = {k.removeprefix('param:'): float(v) for k, v in row['values'].items() if k.startswith('param:')}
    out.update({k: float(v) for k, v in reply['parameters'].items() if k in ('d1', 'd2', 'b1', 't1', 'b2', 't2')})
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    return design, out, off


def solids(code):
    """The recipe's cylinders, boxes and extruded sketches with every expression worked out."""
    design, numbers, off = values(code)
    at = lambda v: float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)
    out, sketch = [], {}
    for command in recipe(design):
        kind, p = command['command'], dict(command['params'])
        if kind == 'sketch.create':
            sketch = {'offset': at(p['offset'])}
        elif kind == 'sketch.line':
            sketch['points'] = [[at(v) for v in q] for q in p['points']]
        if kind not in ('solid.cylinder', 'solid.box', 'solid.extrude') or p['name'] in off:
            continue
        p['kind'] = kind.split('.')[1]
        if kind == 'solid.extrude':
            p.update(offset=sketch['offset'], points=sketch['points'], distance=at(p['distance']))
        for key in ('diameter', 'height', 'length', 'width'):
            if key in p:
                p[key] = at(p[key])
        for key in ('base', 'corner'):
            if key in p:
                p[key] = [at(v) for v in p[key]]
        p['body'] = p.get('body_name') or p['targets'][0]
        out.append(p)
    return out


def measured(shapes, part):
    """inspect.measure and model.faces as the built bodies show the primitives: every flat side of a box and end of a cylinder, and the
    wall of every cylinder, at a point on the side of the shaft axis where it is."""
    faces = {'Hub1': [], 'Hub2': [], 'Spacer': []}
    boxes = {}
    for s in shapes:
        body = faces[s['body']]
        if s['kind'] == 'extrude':                          # the walls of a profile in (Y, Z) pushed along X
            middle = s['offset'] + s['distance'] / 2
            for (y0, z0), (y1, z1) in zip(s['points'], s['points'][1:] + s['points'][:1]):
                length = math.hypot(y1 - y0, z1 - z0)
                body.append({'plane_normal': [0, (z1 - z0) / length, (y0 - y1) / length], 'centroid': [middle, (y0 + y1) / 2, (z0 + z1) / 2]})
            continue
        if s['kind'] == 'box':
            low = s['corner']
            high = [low[0] + s['length'], low[1] + s['width'], low[2] + s['height']]
            for i in range(3):
                for value in (low[i], high[i]):
                    j, k = [n for n in range(3) if n != i]
                    # A face of a cutting box as it is left in the part: a point inside the part, off the axis on each side.
                    for pj in (low[j], high[j], (low[j] + high[j]) / 2):
                        for pk in (low[k], high[k], (low[k] + high[k]) / 2):
                            if s['name'].endswith(('Keyway', 'Slit')) and i and j == 0:
                                pj = (low[j] + high[j]) / 2
                            centroid = [0, 0, 0]
                            centroid[i], centroid[j], centroid[k] = value, (pj + (low[j] + high[j]) / 2) / 2, (pk + (low[k] + high[k]) / 2) / 2
                            body.append({'plane_normal': [int(n == i) for n in range(3)], 'centroid': centroid})
            continue
        i = 'XYZ'.index(s['axis'])
        start, end = s['base'][i], s['base'][i] + s['height']
        axis = [int(n == i) for n in range(3)]
        centers = [(start + end) / 2]
        if i:                                               # a cross hole: what is left of it, inside the outer diameter
            mid = (max(start, -part.D / 2) + min(end, part.D / 2)) / 2
            if s['name'].endswith(('ScrewY', 'ScrewZ')):
                mid = math.copysign(part.D / 2 - 2, start + end)
            centers = [mid]
        for c in centers:
            centroid = list(s['base'])
            centroid[i] = c
            body.append({'cylinder': {'axis': axis, 'origin': s['base'], 'radius': s['diameter'] / 2}, 'centroid': centroid})
        for value in (start, end):
            centroid = list(s['base'])
            centroid[i] = value
            body.append({'plane_normal': axis, 'centroid': centroid})
        if s['name'].endswith(('Body', 'Flange')):
            box = boxes.setdefault(s['body'], {'min': [start, 0, 0], 'max': [end, 0, 0]})
            for n in (1, 2):
                box['min'][n], box['max'][n] = -s['diameter'] / 2, s['diameter'] / 2
            box['min'][0], box['max'][0] = min(box['min'][0], start), max(box['max'][0], end)
    if part.family == 'clamp':
        r = part.D / 2
        low = math.sqrt(r * r - (part.slit / 2) ** 2)
        boxes['Hub1']['max'][2] = low
        boxes['Hub2']['min'][1] = -low
    bodies = [{'name': n, 'closed': True, 'bbox': b} for n, b in boxes.items()]
    return {'bodies': bodies}, faces


def failed(code, change=None):
    part = GEN.parse(code)
    shapes = copy.deepcopy(solids(code))
    if change:
        change(shapes, part)
    return {r[1] for r in checker.evaluate(part, *measured(shapes, part)).rows if r[0] is False}


def mirror(axis):
    """The whole model mirrored across the plane normal to `axis` (x: inside its own length)."""
    def change(shapes, part):
        i = 'XYZ'.index(axis)
        total = part.L if axis == 'X' else 0
        for s in shapes:
            if s['kind'] == 'extrude':
                if i:
                    for q in s['points']:
                        q[i - 1] = -q[i - 1]
                else:
                    s['offset'] = total - s['offset'] - s['distance']
            elif s['kind'] == 'box':
                s['corner'][i] = total - s['corner'][i] - [s['length'], s['width'], s['height']][i]
            else:
                along = s['height'] if 'XYZ'.index(s['axis']) == i else 0
                s['base'][i] = total - s['base'][i] - along
    return change


class Printed(unittest.TestCase):
    def test_dimension_tables(self):
        got = {k: ([float(v) for v in r['bores'].split('|')], float(r['d3']), float(r['L']), float(r['l']), float(r['F']), int(r['M']),
                   float(r['A']) if r['A'] else None, (float(r['ldc_min']), float(r['ldc_max']))) for k, r in cat.SIZES.items()}
        self.assertEqual(got, SIZES)
        for key, row in cat.SIZES.items():
            self.assertEqual(row['step'], '1' if key.startswith('rigid') else '0.1')
            self.assertEqual(key, row['family'] + row['D'])

    def test_spacer_and_keyway_tables(self):
        got = {k: tuple(float(r[c]) for c in ('D1', 'T', 'd3', 'W', 'G')) for k, r in cat.SPACERS.items()}
        self.assertEqual(got, {'44': (44.3, 14, 22.5, 10.4, 9), '55': (55, 17, 28, 13, 11), '70': (69, 25, 39, 15, 16.5)})
        got = [tuple(float(r[c]) for c in ('d_min', 'd_max', 'b', 't')) for r in cat.KEYWAYS.values()]
        self.assertEqual(got, [(14, 17, 5, 2.3), (17.1, 22, 6, 2.8), (22.1, 30, 8, 3.3), (30.1, 38, 10, 3.3)])
        self.assertEqual({k: (r['b'], r['t']) for k, r in cat.KLH.items()}, {'22': ('8', '3.3'), '30': ('10', '3.3')})

    def test_scaled_values_are_the_smallest_over_every_printed_length(self):
        figure = {r['key']: float(r['points']) for r in cat.read_csv(cat.DATA / 'figure.csv')}

        def scaled(group, item, printed):
            return math.floor(min(figure[f'{group}_{item}'] * v / figure[f'{group}_{k}'] for k, v in printed.items()) * 10 + 1e-9) / 10

        for key, row in cat.SIZES.items():
            group = row['family']
            D, d3, L, l, F = (float(row[c]) for c in ('D', 'd3', 'L', 'l', 'F'))
            have = cat.SCALED[key]
            if group == 'rigidclamp':
                self.check_rigid_clamp(key, row, have, scaled)
                continue
            width = scaled(group, 'tongue_w', {'D': D, 'd3': d3})
            if group != 'rigid':
                width = min(width, float(cat.SPACERS[row['D']]['W']))
            self.assertEqual(float(have['tongue_w']), width, key)
            self.assertEqual(float(have['tongue_l']), scaled(group, 'tongue_l', {'L': L, 'l': l, 'F': F}), key)
            if group == 'clamp':
                self.assertEqual(float(have['slit_w']), scaled('clamp', 'slit_w', {'D': D, 'd3': d3}), key)
                for name in ('clear_d', 'cbore_d', 'cbore_seat'):
                    self.assertEqual(float(have[name]), scaled('end', name, {'D': D, 'A': float(row['A'])}), f'{key} {name}')

    def check_rigid_clamp(self, key, row, have, scaled):
        """MFJCGWK: its own drawing (cg the side view, cgend the d1 end view)."""
        D, d3, L, l, F, A = (float(row[c]) for c in ('D', 'd3', 'L', 'l', 'F', 'A'))
        across, along = {'D': D, 'd3': d3}, {'L': L, 'l': l, 'F': F}
        for name, printed in (('tongue_w', across), ('slit_w', across), ('tongue_l', along),
                              ('relief_x', along), ('groove_x', along), ('groove_w', along), ('relief_d', {**across, **along})):
            self.assertEqual(float(have[name]), scaled('cg', name, printed), f'{key} {name}')
        for name in ('clear_d', 'cbore_d', 'cbore_seat'):
            self.assertEqual(float(have[name]), scaled('cgend', name, {'D': D, 'A': A}), f'{key} {name}')
        # The ring groove is a cut: its depth is what is scaled smallest, so the diameter left is D less twice that.
        figure = {r['key']: float(r['points']) for r in cat.read_csv(cat.DATA / 'figure.csv')}
        deep = (figure['cg_D'] - figure['cg_groove_d']) / 2
        depth = math.floor(min(deep * D / figure['cg_D'], deep * d3 / figure['cg_d3']) * 10 + 1e-9) / 10
        self.assertEqual(float(have['groove_d']), round(D - 2 * depth, 1), f'{key} groove_d')


class Codes(unittest.TestCase):
    GOOD = ['MFJ44-15-20', 'mfj-44-15-20', 'MFJ55-LDC19.5-RDC21', 'MFJWK55-22-26-KLH8', 'MFJWK70-22-30-KLH8-KRH10',
            'MFJC70-22-35', 'MFJC44-LDC14.5-20', 'MFJGWK45-LDC17-RDC19', 'MFJGWK55-22-25-KLH8', 'MFJ44-15-20-LK5', 'MFJ44-15-20-RK6',
            'MFJ44-15-20-LK5-RK6', 'MFJ55-LDC19.5-25-LK6-RK8', 'MFJC70-22-35-LK6-RK10', 'MFJCLK44-15-20', 'MFJCRK55-20-22',
            'MFJCWK70-22-30-KLH8-KRH10', 'MFJCLK55-22-25-KLH8', 'MFJCRK55-20-22-KRH8', 'MFJCGWK45-15-20', 'MFJCGWK55-22-25-KLH8']
    REFUSED = {
        'MFJ50-15-20': 'D 50 is not offered for MFJ',
        'MFJGWK44-15-20': 'D 44 is not offered for MFJGWK',
        'MFJ44-19-20': 'L bore 19 mm is not a listed bore of MFJ44',
        'MFJC44-22-22': 'L bore 22 mm is not a listed bore of MFJC44',
        'MFJ44-15-24': 'R bore 24 mm is not a listed bore of MFJ44',
        'MFJ44-20-15': 'did you mean MFJ44-15-20?',
        'MFJ44-LDC13.9-20': 'LDC takes 14 to 22 mm in 0.1 mm steps',
        'MFJ44-RDC15-20': 'RDC15 is not a bore',
        'MFJGWK45-LDC19.5-20': 'LDC takes 15 to 20 mm in 1 mm steps',
        'MFJWK44-LDC20-22-KLH8': 'cannot be combined with LDC or RDC',
        'MFJ44-15-20-KLH8': 'for keyed bores only',
        'MFJWK55-20-26-KLH8': 'printed for a 22 or 30 mm bore only',
        'MFJWK55-22-22-KRH10': 'did you mean KRH8?',
        'MFJWK55-22-26-KLH8-KLH8': 'write each of KLH and KRH once',
        'MFJ44-15-20-LK6': 'mm bore is 5; did you mean LK5?',
        'MFJ44-15-20-RK5': 'mm bore is 6; did you mean RK6?',
        'MFJ44-15-20-RK6-LK5': 'write each of LK and RK once',
        'MFJ44-15-20-LK5-LK5': 'write each of LK and RK once',
        'MFJ44-15-20-LK5-KLH8': 'for keyed bores only',
        'MFJWK44-15-20-LK5': 'for MFJ and MFJC only',
        'MFJCLK44-15-20-RK6': 'for MFJ and MFJC only',
        'MFJCGWK45-15-20-LK5': 'for MFJ and MFJC only',
        'MFJCLK55-20-22-KRH8': 'MFJCLK has none on d2',
        'MFJCRK55-22-25-KLH8': 'MFJCRK has none on d1',
        'MFJCGWK70-25-28': 'D 70 is not offered for MFJCGWK',
        'MFJ44-15-20-XYZ': 'is not a printed alteration',
        'MFJS70': 'MFJS: not modeled',
        'MFJ44-1520': 'did you mean MFJ44-15-20?',
    }

    def test_good_codes(self):
        for code in self.GOOD:
            self.assertIsNone(python(code)[1], code)
            self.assertEqual(python(code), solidcraft(code), code)

    def test_refused_codes_say_why_in_both_readers(self):
        for code, reason in self.REFUSED.items():
            number, message = python(code)
            self.assertIsNone(number, code)
            self.assertIn(reason, message, code)
            self.assertEqual(solidcraft(code), (None, message), code)

    def test_the_two_readers_agree_on_mangled_codes(self):
        rng = random.Random(1110)
        types = ['MFJ', 'MFJWK', 'MFJC', 'MFJGWK', 'MFJS', 'MFJCWK', 'MFJCLK', 'MFJCRK', 'MFJCGWK']
        bores = ['14', '15', '18', '20', '22', '25', '30', '35', '38', '39', '19.5', 'LDC19.5', 'RDC21', 'LDC22', 'RDC30', '22.0', '015', '', 'K']
        alts = ['', '', '', 'KLH8', 'KRH8', 'KLH10', 'KRH10', 'LK5', 'RK6', 'LK6-RK8', 'RK8-LK6', 'KLH', 'KLH8-KRH10', 'KRH8-KLH8', 'S']
        for _ in range(1500):
            code = rng.choice(types) + rng.choice(['44', '45', '55', '70', '7', '440']) + '-' + rng.choice(bores)
            code += rng.choice(['-', '-', '-', '', '--']) + rng.choice(bores)
            tail = rng.choice(alts)
            code += ('-' + tail) if tail else ''
            number, message = python(code)
            other = solidcraft(code)
            self.assertEqual(number, other[0], code)

    def test_every_size_row_has_a_code(self):
        built = set()
        for line in (GEN.dir / 'codes.txt').read_text().split():
            part = GEN.parse(line)
            self.assertEqual(python(line), solidcraft(line), line)
            built.add((design_of(part), READERS[design_of(part)].parse(line)[0]['configuration']))
        rows = {(d, c['params']['name']) for d in DESIGNS for c in recipe(d) if c['command'] == 'config.row'}
        self.assertEqual(built, rows)


class Recipes(unittest.TestCase):
    def test_recipes_pass_the_static_check(self):
        for design in DESIGNS:
            commands = recipe(design)
            self.assertLessEqual(sum(c['command'] == 'parameters.add' for c in commands), 64)
            self.assertEqual(list(recipe_static.check(GEN.dir / 'parametric' / design) or []), [])


class Check(unittest.TestCase):
    CODES = ['MFJ55-20-22', 'MFJWK70-22-35', 'MFJGWK45-15-20', 'MFJC55-20-25', 'MFJ55-20-22-LK6', 'MFJC55-20-25-RK8', 'MFJCGWK55-22-25']

    def test_the_recipe_passes(self):
        for code in (GEN.dir / 'codes.txt').read_text().split():
            self.assertEqual(failed(code), set(), code)

    def test_mirrored_parts_fail(self):
        for code in self.CODES:
            for axis in 'XYZ':
                self.assertTrue(failed(code, mirror(axis)), f'{code} mirrored in {axis}')

    def test_swapped_values_fail(self):
        def swap(a, b, key):
            def change(shapes, part):
                by = {s['name']: s for s in shapes}
                by[a][key], by[b][key] = by[b][key], by[a][key]
            return change

        self.assertIn('Hub1: D, d1 bore and d3 about the shaft axis', failed('MFJ55-20-22', swap('Hub1Bore', 'Hub2Bore', 'diameter')))
        self.assertTrue(failed('MFJWK70-22-35', swap('Hub1Keyway', 'Hub2Keyway', 'body')))

        def one_bore(shapes, part):
            by = {s['name']: s for s in shapes}
            by['Hub1HeadBore']['diameter'] = by['Hub1Clearance']['diameter']
        self.assertIn('Hub1: clearance and head bore on the other side', failed('MFJC55-20-25', one_bore))

    def test_a_scaled_size_is_never_compared(self):
        for code in ('MFJ55-20-22', 'MFJC55-20-25', 'MFJCGWK55-22-25'):
            part = GEN.parse(code)
            for name in ('th', 'tw', 'slit', 'clear_d', 'seat'):
                if getattr(part, name):
                    other = copy.deepcopy(part)
                    setattr(other, name, getattr(part, name) * 1.1)
                    self.assertEqual([r for r in checker.evaluate(other, *measured(solids(code), part)).rows if r[0] is False], [], (code, name))


class Sides(unittest.TestCase):
    """LK and MFJCLK are the d1 (Left Shaft) side, RK and MFJCRK the d2 (Right Shaft) side."""
    PAIRS = (('MFJ55-20-22-LK6', 'MFJ55-20-22-RK6'), ('MFJC55-20-22-LK6', 'MFJC55-20-22-RK6'), ('MFJCLK55-20-22', 'MFJCRK55-20-22'))

    def test_each_letter_keys_its_own_bore(self):
        for left, right in self.PAIRS:
            self.assertEqual((GEN.parse(left).k1, GEN.parse(left).k2), (True, False), left)
            self.assertEqual((GEN.parse(right).k1, GEN.parse(right).k2), (False, True), right)

    def test_the_part_built_for_the_other_letter_fails(self):
        for left, right in self.PAIRS:
            for code, other in ((left, right), (right, left)):
                self.assertEqual(failed(code), set(), code)
                bad = {r[1] for r in checker.evaluate(GEN.parse(code), *measured(solids(other), GEN.parse(other))).rows if r[0] is False}
                self.assertTrue(any('keyway depth' in n for n in bad), f'{code} built as {other}: {bad}')
                self.assertTrue(any('no keyway' in n for n in bad), f'{code} built as {other}: {bad}')

    def test_swapped_alteration_widths_are_refused(self):
        self.assertIsNone(python('MFJ44-15-20-LK5-RK6')[1])
        for reader in (python, solidcraft):
            self.assertIn('did you mean LK5?', reader('MFJ44-15-20-LK6-RK5')[1])


class Clearances(unittest.TestCase):
    def test_no_clamp_screw_bore_breaks_into_a_shaft_bore(self):
        """The nearest point of each screw bore to the shaft axis, for the largest bore of every clamping size."""
        for key in ('clamp44', 'clamp55', 'clamp70', 'rigidclamp45', 'rigidclamp55'):
            row, scaled, size = cat.SIZES[key], cat.SCALED[key], key
            radius, offset = float(row['ldc_max']) / 2, float(row['A'])
            head = math.hypot(float(scaled['cbore_seat']), offset - float(scaled['cbore_d']) / 2)
            self.assertGreater(head, radius, size)
            self.assertGreater(offset - float(scaled['clear_d']) / 2, radius, size)
            self.assertGreater(offset - float(row['M']) / 2, radius, size)

    def test_the_stated_limits(self):
        limits = ' '.join(tomllib.loads((GEN.dir / 'generator.toml').read_text())['guarantee']['not_guaranteed'])
        self.assertIn('its position is assumed', limits)
        self.assertNotIn('head bore reaches', limits)

    def test_the_keyway_reading_stays_inside_the_parser_nesting(self):
        # SolidCraft refused the whole script for parse_float(cell()) in a list inside a loop and an if
        for path in sorted(GEN.dir.glob('parametric/*/generator.rhai')):
            depth = {name: deep for name, deep, _ in rhai_static.nesting(path.read_text())}
            self.assertLess(depth['keyway'], rhai_static.NESTING_LIMIT, path.parent.name)


if __name__ == '__main__':
    unittest.main()
