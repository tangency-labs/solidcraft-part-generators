"""MISUMI angular contact bearings with housings: the printed values, the check, the recipe and the two code readers."""
import csv
import json
import math
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.abg.angular-housing'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/angular-housing'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['angular-housing']
NUMBERS = [str(n) for n in range(7002, 7011)]
RECIPE = json.loads((PKG / 'angular-housing.recipe.json').read_text())['commands']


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


# The recipe, run far enough to know every circle of every body: revolved profiles and cylinders along X.

def parameters(code):
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})
    values.update(reply['parameters'])
    out = {}
    for name, value in values.items():
        try:
            out[name] = float(value)
        except ValueError:
            out[name] = value
    return out


def suppressed(values):
    off = set()
    for rule in next(c['params']['rules'] for c in RECIPE if c['command'] == 'config.rule'):
        condition, holds = rule['condition'], True
        if condition['type'] == 'not':
            condition, holds = condition['condition'], False
        if (values[condition['parameter']] == float(condition['expression'])) == holds and rule['effect']['value']:
            off.add(rule['effect']['feature'])
    return off


def intervals(polygon, rho):
    """The x intervals of a profile [(x, r)] at the distance rho from the axis."""
    xs = sorted(a[0] + (rho - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                for a, b in zip(polygon, polygon[1:] + polygon[:1]) if (a[1] - rho) * (b[1] - rho) < 0)
    return list(zip(xs[::2], xs[1::2]))


def build(code, **changed):
    """body -> [(x, radius, y, z)] of the model the recipe makes for `code`; `changed` overrides parameters."""
    values = parameters(code)
    values.update(changed)
    at = lambda v: float(eval(v, {'__builtins__': {}}, values)) if isinstance(v, str) else float(v)
    off = suppressed(values)
    sketches, profiles, holes, out, current = {}, {}, {}, {}, None
    for command in RECIPE:
        name, p = command['command'], command['params']
        if name == 'sketch.create':
            current = sketches.setdefault(p['name'], [])
        elif name == 'sketch.line':
            current.extend((at(q[0]), at(q[1])) for q in p['points'] if isinstance(q, list))   # a text is the end of the segment before
        elif name == 'sketch.arc.three_point':
            current.append((at(p['end'][0]), at(p['end'][1])))
        elif p.get('name') in off:
            continue
        elif name == 'solid.revolve':
            polygon = [q for i, q in enumerate(sketches[p['sketch']]) if math.dist(q, sketches[p['sketch']][i - 1]) > 1e-9]
            profiles[p['body_name']] = polygon
            out[p['body_name']] = [(x, r, 0.0, 0.0) for x, r in polygon]
        elif name == 'solid.cylinder':
            x, y, z = (at(v) for v in p['base'])
            radius, length = at(p['diameter']) / 2, at(p['height'])
            if p['operation'] == 'new':
                profiles[p['body_name']] = [(x, 0), (x, radius), (x + length, radius), (x + length, 0)]
                out[p['body_name']] = [(x, radius, y, z), (x + length, radius, y, z)]
                continue
            body = p['targets'][0]
            if y == 0 and z == 0:
                outer = max(r for _, r in profiles[body])
                left, right = min(q[0] for q in profiles[body]), max(q[0] for q in profiles[body])
                assert x < left and x + length > right and radius < outer
                out[body] += [(left, radius, 0.0, 0.0), (right, radius, 0.0, 0.0)]
                continue
            holes.setdefault((body, round(y, 6), round(z, 6)), []).append((radius, x, x + length))
    for (body, y, z), cuts in holes.items():
        taken = []
        for radius, start, end in sorted(cuts, reverse=True):          # a counterbore takes the wall of the hole inside it
            for low, high in intervals(profiles[body], math.hypot(y, z)):
                a, b = max(low, start), min(high, end)
                for u, v in taken:
                    if u <= a < v:
                        a = v
                    if u < b <= v:
                        b = u
                if b - a > 1e-9:
                    out[body] += [(a, radius, y, z), (b, radius, y, z)]
                    taken.append((a, b))
    return out


def edges(model):
    """model.edges of those circles: start = end for a whole circle, the middle point opposite."""
    return {body: [{'start': [x, y + r, z], 'mid': [x, y - r, z], 'end': [x, y + r, z]} for x, r, y, z in circles]
            for body, circles in model.items()}


def failures(code, model=None, part=None):
    model = model or build(code)
    measurement = {'bodies': [{'closed': True} for _ in model]}
    rows = checker.evaluate(part or GEN.parse(code), measurement, edges(model))
    return [r[1] for r in rows.rows if not r[0]]


class Printed(unittest.TestCase):
    def test_the_main_table(self):
        """2019 US p.1014, typed from the page."""
        printed = {'7002': (60, 75, 15, 32, 9, 13, 20, 75, 48, 12, 28, 18, 50, 62, 11, 6.6, 6.5),
                   '7003': (70, 85, 17, 35, 10, 14, 22, 75, 48, 12, 31, 18, 50, 62, 11, 6.6, 6.5),
                   '7004': (80, 100, 20, 42, 12, 16, 26, 92, 58, 15, 36, 22, 60, 75, 14, 9, 8.5),
                   '7005': (100, 125, 25, 47, 12, 16, 26, 98, 63, 15, 41, 22, 65, 80, 14, 9, 8.5),
                   '7006': (120, 150, 30, 55, 13, 17, 28, 120, 78, 18, 48, 27, 80, 98, 17.5, 11, 10.5),
                   '7007': (140, 175, 35, 62, 14, 18, 30, 126, 84, 18, 55, 27, 86, 106, 17.5, 11, 10.5),
                   '7008': (160, 200, 40, 68, 15, 19, 32, 140, 92, 20, 60, 30, 95, 116, 17.5, 11, 10.5),
                   '7009': (180, 225, 45, 75, 16, 20, 34, 145, 98, 20, 69, 30, 100, 122, 17.5, 11, 10.5),
                   '7010': (200, 250, 50, 80, 16, 20, 34, 147, 101, 20, 74, 30, 105, 124, 17.5, 11, 10.5)}
        columns = 'L_short L_long d D B b1 b2 H D2 T dh E D1 PCD d1 d2 H1'.split()
        self.assertEqual({k: tuple(r[c] for c in columns) for k, r in cat.SIZES.items()}, printed)

    def test_the_tables_agree_with_each_other(self):
        for n in NUMBERS:
            s, c, i = cat.SIZES[n], cat.COVERS[n], cat.INNER[n]
            with self.subTest(n=n):
                self.assertEqual((s['D'], s['D2'], s['dh']), (c['D'], c['D2'], c['dh']))
                spigot = c['T2'] - c['T1']
                self.assertEqual(s['b1'], spigot + 1 + s['B'] + 1)
                self.assertEqual(s['b2'], 2 * s['B'] + spigot)
                self.assertEqual((i['collar_id'], i['spacer_id'], i['spacer_od']), (s['d'], s['d'], i['collar_od']))
                # the spacer fills L between the deep groove bearing and the angular pair
                self.assertEqual(i['spacer_less'], c['T1'] + s['b2'] + spigot + 1 + s['B'])
                self.assertEqual((c['d5'], c['S2']), (i['collar_od'] + 1, i['collar_od'] + 2))
                self.assertEqual(c['seal'][1:3], f"{i['collar_od']}")

    def test_only_7006_to_7009_lack_the_angular_collar_with_the_o_ring_cover(self):
        without = {(n, c) for n in NUMBERS for c in 'NSR' if not cat.collar_fits(n, c)}
        self.assertEqual(without, {(n, 'R') for n in ('7006', '7007', '7008', '7009')})
        for code in (c.code for c in GEN.codes() if c.valid):
            part = GEN.parse(code)
            if part.cover == 'R' and part.angular_collar:
                self.assertLessEqual(part.inner['collar_od'], part.covers['Rb'], code)
            self.assertEqual('Angular collar' in build(code), part.angular_collar, code)
            self.assertEqual(READER.parse(code)[0]['parameters']['angular_collar'], int(part.angular_collar), code)

    def test_the_scaled_values_follow_the_figures(self):
        with (GEN.dir / 'data/figures.csv').open() as f:
            figures = {}
            for r in csv.DictReader(f):
                figures.setdefault(r['feature'], {})[r['key'].split('-', 1)[1]] = float(r['points'])

        def scaled(feature, printed):
            points = dict(figures[feature])
            wanted = points.pop('wanted')
            self.assertEqual(set(points), set(printed))
            return math.floor(wanted * min(printed[k] / points[k] for k in points) * 10 + 1e-6) / 10

        for n in NUMBERS:
            c = cat.COVERS[n]
            self.assertEqual(cat.SCALED[n]['r_wall'], scaled('r_wall', dict(T1=c['T1'], T2=c['T2'], t2=c['t2'], Rt=c['Rt'], one=1)), n)
            self.assertEqual(cat.SCALED[n]['s_recess'], scaled('s_recess', dict(T1=c['T1'], T2=c['T2'], t2=c['t2'], St=c['St'])), n)


class Check(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        codes = [c.code for c in GEN.codes() if c.valid]
        self.assertEqual(len(codes), 108)
        for code in codes:
            with self.subTest(code=code):
                self.assertEqual(failures(code), [])

    def test_codes_txt_holds_every_offered_code(self):
        offered = {f'{t}{n}-{c}-{int(L)}' for t in ('ABGC', 'ABGCB') for n in NUMBERS for c in 'NSR'
                   for L in (cat.SIZES[n]['L_short'], cat.SIZES[n]['L_long'])}
        self.assertEqual({c.code for c in GEN.codes() if c.valid}, offered)

    def test_the_mirror_image_fails(self):
        for code in ('ABGC7002-N-60', 'ABGC7005-S-100', 'ABGC7010-R-250'):
            L = GEN.parse(code).length
            mirrored = {b: [(L - x, r, y, z) for x, r, y, z in c] for b, c in build(code).items()}
            self.assertTrue(failures(code, mirrored), code)

    def test_swapped_letters_fail(self):
        code = 'ABGC7006-S-120'
        now = parameters(code)
        for a, b in (('b1', 'b2'), ('cover_t1', 'cover_t2'), ('cbore_d', 'hole_d'), ('pcd', 'screw_pcd'), ('recess_d', 'body_d'),
                     ('s1', 's2'), ('st', 's_recess'), ('d3', 'd4'), ('collar_t', 'bearing_b'), ('flange_t', 'cbore_h'), ('outer_d', 'bore_dh')):
            with self.subTest(a=a, b=b):
                self.assertTrue(failures(code, build(code, **{a: now[b], b: now[a]})))
        code = 'ABGC7005-R-100'
        now = parameters(code)
        for a, b in (('ra', 'rb'), ('rt', 'r_wall'), ('recess_r', 'chamfer'), ('groove_r', 'chamfer')):
            with self.subTest(a=a, b=b):
                self.assertTrue(failures(code, build(code, **{a: now[b], b: now[a]})))

    def test_one_sided_features_on_the_wrong_side_fail(self):
        """The counterbore on the inner face of the flange."""
        code = 'ABGC7005-N-100'
        model, L, T = build(code), 100, 15
        model['Housing'] = [(2 * L - T - x, r, y, z) if y and z else (x, r, y, z) for x, r, y, z in model['Housing']]
        self.assertIn('Housing: d1 counterbore mouth at x = L, at 45 degrees (+Y +Z) (x 100, diameter 14)', failures(code, model))

    def test_the_unprinted_positions_are_not_checked(self):
        for code, name, value in (('ABGC7006-S-120', 's_recess', 1.5), ('ABGC7005-R-100', 'r_wall', 2.5)):
            self.assertEqual(failures(code, build(code, **{name: value})), [], code)
            rows = checker.evaluate(GEN.parse(code), {'bodies': [{'closed': True}] * 9}, edges(build(code))).rows
            self.assertEqual(len([r for r in rows if r[0] is checker.GAP]), 2, code)

    def test_a_screw_hole_in_the_housing_fails(self):
        model = build('ABGC7005-N-100')
        model['Housing'] += [(0, 2.0, 26.5, 0.0), (4, 2.0, 26.5, 0.0)]
        self.assertTrue(failures('ABGC7005-N-100', model))

    def test_a_collar_where_none_fits_fails(self):
        model = build('ABGC7006-R-120')
        model['Angular collar'] = build('ABGC7006-N-120')['Angular collar']
        self.assertTrue(failures('ABGC7006-R-120', model))

    def test_the_wrong_cover_fails(self):
        self.assertTrue(failures('ABGC7005-N-100', build('ABGC7005-S-100')))


class Codes(unittest.TestCase):
    def same(self, code):
        theirs, ours = solidcraft(code), python(code)
        self.assertEqual(theirs, ours, code)
        return ours

    def refused(self, code, message):
        self.assertEqual(self.same(code), (None, message))

    def test_the_page_example(self):
        self.assertEqual(self.same('ABGC7005-R-100'), ('ABGC7005-R-100', None))
        for code in ('abgc7005-r-100', 'ABGC 7005-R-100'):
            self.assertEqual(self.same(code), ('ABGC7005-R-100', None))

    def test_refusals_state_their_reason(self):
        self.refused('ABGC7005-N-120', 'ABGC7005-N-120: L 120 mm is not offered for No. 7005 (2019 US catalog p.1014); offered: 100 or '
                     '125; did you mean ABGC7005-N-125?')
        self.refused('ABGC7005R-100', 'ABGC7005R-100: did you mean ABGC7005-R-100?')
        self.refused('ABGCB7002N-60', 'ABGCB7002N-60: did you mean ABGCB7002-N-60?')
        self.refused('ABGC7011-N-100', 'ABGC7011-N-100: bearing No. 7011 is not listed (2019 US catalog p.1014); listed: '
                     + ', '.join(NUMBERS))
        self.refused('ABGC7005-X-100', 'ABGC7005-X-100: cover selection X is not printed (2019 US catalog p.1014); printed: N, S, R')
        for code in ('ABGC7005-100', 'ABGC7005-N', 'ABGC7005-N-0100', 'ABGC7005-N-100-X'):
            self.assertIsNone(self.same(code)[0])

    def test_both_readers_agree_on_every_size_cover_and_length(self):
        for typ in ('ABGC', 'ABGCB'):
            for n in [*NUMBERS, '7001', '7011']:
                for c in 'NSRX':
                    for length in (59, 60, 75, 76, 100, 120, 250, 251):
                        self.same(f'{typ}{n}-{c}-{length}')

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('ABGC7005-R-100', 'ABGCB7010-S-250'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('angular-housing').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        names = [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add']
        self.assertNotIn('g', names)
        self.assertLessEqual(len(names), 64)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('ABGC7005-R-100', 'ABGCB7010-S-250'):
            reply = READER.parse(code)[0]
            values = READER.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(f"{values['part_type']}{values['number']}-{values['cover']}-{values['length']}", code)


if __name__ == '__main__':
    unittest.main()
