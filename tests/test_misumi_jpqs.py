"""MISUMI locating pins: the printed tables, the check against what the recipe's commands draw, the two code readers."""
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
from runtime import model, recipe_static, registry
from tests import rhai_reader

ID = 'misumi.jpqs.locating-pin'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['locating-pin']
RECIPE = json.loads((GEN.dir / 'parametric/locating-pin/locating-pin.recipe.json').read_text())['commands']
VALID = [line.code for line in GEN.codes() if line.valid]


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


class Drawn:
    """What the recipe's commands draw with the row and parameters the reader gives for `code`."""

    def __init__(self, code, change=None):
        reply = READER.parse(code)[0]
        values = {'sqrt': math.sqrt}

        def at(e):
            if isinstance(e, list):
                return [at(v) for v in e]
            return eval(e.replace('^', '**'), {'__builtins__': {}}, values) if isinstance(e, str) else float(e)
        for c in RECIPE:
            p = c['params']
            if c['command'] == 'parameters.add' and p['unit'] != 'text':
                given = (change or {}).get(p['name'], reply['parameters'].get(p['name']))
                values[p['name']] = float(given) if given is not None else at(p['expression'])
        row = next(c['params']['values'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
        off = {k.removeprefix('suppress:') for k, v in row.items() if v}
        self.cuts, self.thread, self.wrench = {}, None, None
        sketches, points = {}, []
        for c in RECIPE:
            command, p = c['command'], c['params']
            if command == 'sketch.create':
                name, points = p['name'], []
            elif command == 'sketch.line':
                points += [at(q) for q in p['points'] if isinstance(q, list)]
            elif command == 'sketch.arc.three_point':
                if isinstance(p['start'], list):
                    points.append(at(p['start']))
                points.append(('through', at(p['through'])))
                if isinstance(p['end'], list):
                    points.append(at(p['end']))
            elif command == 'sketch.finish':
                sketches[name] = points
            elif p.get('name') in off:
                continue
            elif command == 'solid.cylinder':
                if p['name'] == 'Shank':
                    self.d, self.l = at(p['diameter']) / 2, at(p['height'])
                elif p['name'] == 'TapHole':
                    self.pilot, self.depth = at(p['diameter']) / 2, at(p['height'])
                else:
                    self.wrench = (at(p['base'])[0], at(p['diameter']) / 2)
            elif command in ('solid.revolve', 'solid.extrude'):
                self.cuts[p['name']] = self.outline(sketches[p['sketch']])
            elif command == 'solid.thread':
                self.thread = (p['designation'], p['length'])

    @staticmethod
    def outline(points):
        """The sketch as a polygon; an arc (marked by its middle point) is cut into chords."""
        out = []
        for i, point in enumerate(points):
            if point[0] != 'through':
                out.append(tuple(point))
                continue
            a, m, b = out[-1], point[1], next(q for q in points[i + 1:] + points[:1] if q[0] != 'through')
            d = 2 * (a[0] * (m[1] - b[1]) + m[0] * (b[1] - a[1]) + b[0] * (a[1] - m[1]))
            sq = [v[0] ** 2 + v[1] ** 2 for v in (a, m, b)]
            cx = (sq[0] * (m[1] - b[1]) + sq[1] * (b[1] - a[1]) + sq[2] * (a[1] - m[1])) / d
            cy = (sq[0] * (b[0] - m[0]) + sq[1] * (a[0] - b[0]) + sq[2] * (m[0] - a[0])) / d
            radius = math.hypot(a[0] - cx, a[1] - cy)
            t0, tm, t1 = (math.atan2(v[1] - cy, v[0] - cx) for v in (a, m, b))
            sweep = (t1 - t0) % (2 * math.pi)
            if (tm - t0) % (2 * math.pi) > sweep:
                sweep -= 2 * math.pi
            out += [(cx + radius * math.cos(t0 + sweep * k / 400), cy + radius * math.sin(t0 + sweep * k / 400)) for k in range(1, 400)]
        return out

    @staticmethod
    def span(polygon, x):
        """(low, high) of the polygon on the vertical line at x, or None."""
        ys = []
        for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
            if (x0 <= x < x1) or (x1 <= x < x0):
                ys.append(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
        return (min(ys), max(ys)) if ys else None

    def radius(self, x):
        r = self.d if x < self.l else 0
        for name in ('Head', 'ReliefRadius'):
            found = name in self.cuts and self.span(self.cuts[name], x)
            if found and x >= self.l:
                r = max(r, found[1])
        for name in ('EndChamfer', 'Relief'):
            found = name in self.cuts and self.span(self.cuts[name], x)
            if found and found[0] < r <= found[1]:
                r = found[0]
        return r

    def half(self, radius, z):
        """Half width along Y at height z: the circle, then what the flats' outline leaves."""
        y = math.sqrt(max(radius * radius - z * z, 0))
        flats = self.cuts.get('FlatsPlus')
        if flats:                                            # the +Y cutter, its outline in (y, z)
            turned = [(v, u) for u, v in flats]              # as (z, y), so a line at z gives the y it starts at
            found = self.span(turned, z)
            if found:
                y = min(y, found[0])
        return y

    def volume(self, nz=360):
        def area(x):
            r = self.radius(x)
            total = 0
            for i in range(nz):
                a = -math.pi / 2 + math.pi * (i + .5) / nz
                z = r * math.sin(a)
                y = self.half(r, z) if x >= self.l else r * math.cos(a)
                total += 2 * y * r * math.cos(a) * math.pi / nz
            if self.wrench and abs(x - self.wrench[0]) < self.wrench[1]:   # the hole along Y takes its own strip of heights
                half = min(math.sqrt(self.wrench[1] ** 2 - (x - self.wrench[0]) ** 2), r)
                total -= sum(2 * self.half(r, -half + 2 * half * (i + .5) / 120) * 2 * half / 120 for i in range(120))
            return total - (math.pi * self.pilot ** 2 if x < self.depth else 0)
        tip = max(x for x, _ in self.cuts['Head'])
        breaks = {0, self.depth, self.l, tip}
        for name, polygon in self.cuts.items():
            if not name.startswith('Flats'):
                breaks |= {x for x, _ in polygon[:2]} if name != 'Head' else {max(x for x, y in polygon if abs(y - self.radius_top()) < 1e-6)}
        if 'EndChamfer' in self.cuts:
            breaks.add(.5)
        if 'ReliefRadius' in self.cuts:
            breaks.add(self.l + .5)
        if self.wrench:
            breaks |= {self.wrench[0] - self.wrench[1], self.wrench[0] + self.wrench[1]}
        breaks = sorted(b for b in breaks if 0 <= b <= tip)
        total = 0
        for a, b in zip(breaks, breaks[1:]):
            for t, w in checker.GAUSS[::1]:                     # only the rule's nodes are shared, not a formula of the part
                total += w * area(a + (b - a) * t * t * (3 - 2 * t)) * (b - a) * 6 * t * (1 - t)
        return total

    def radius_top(self):
        return max(y for _, y in self.cuts['Head'])

    def measured(self):
        def line(*points):
            return dict(zip(('start', 'mid', 'end'), map(list, points)))

        def ring(x, r):
            return line((x, r, 0), (x, 0, r), (x, -r, 0))
        head, top = self.cuts['Head'], self.radius_top()
        sphere = max(x for x, y in head if abs(y - top) < 1e-6)
        tip = max(x for x, _ in head)
        edges = [ring(0, self.radius(1e-9)), ring(.5, self.d), ring(self.l, self.d), ring(self.depth, self.pilot)]
        diamond = 'FlatsPlus' in self.cuts
        if diamond:
            flats = self.cuts['FlatsPlus']
            waist = flats[1][0]                              # the corner on the middle plane
            land = math.sqrt(top ** 2 - (self.half_land()) ** 2)
            for y in (self.half_land(), -self.half_land()):
                for z in (land, -land):
                    edges.append(line((self.l + 1, y, z), ((self.l + 1 + sphere) / 2, y, z), (sphere, y, z)))
            end = sphere + math.sqrt(top ** 2 - waist ** 2)
            for y in (waist, -waist):
                edges.append(line((self.l, y, 0), ((self.l + end) / 2, y, 0), (end, y, 0)))
        else:
            edges.append(ring(sphere, top))
            if 'Relief' in self.cuts:
                x0, r0 = self.cuts['Relief'][0]
                x1 = self.cuts['Relief'][1][0]
                edges += [ring(x0, r0), ring(x1, top)]
            if 'ReliefRadius' in self.cuts:
                arc = self.cuts['ReliefRadius']
                edges += [ring(self.l, arc[1][1]), ring(self.l + .5, top)]
        if self.wrench:
            x, q = self.wrench
            for sign in (1, -1):
                edges.append(line(*[(x + q * math.cos(t), sign * self.half(top, q * math.sin(t)), q * math.sin(t)) for t in (0, 2, 4)]))
        body = {'closed': True, 'bbox': {'min': [0, -self.d, -self.d], 'max': [tip, self.d, self.d]}, 'volume_mm3': self.volume()}
        threads = [{'designation': self.thread[0], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': 0, 'end': self.thread[1]}]
        return {'bodies': [body]}, edges, threads

    def half_land(self):
        flats = self.cuts['FlatsPlus']
        (y0, z0), (y1, z1) = flats[0], flats[1]
        slope = (y1 - y0) / (z1 - z0)
        top = self.radius_top()
        lo, hi = 0.0, top
        for _ in range(60):                                  # where the flat meets the circle
            z = (lo + hi) / 2
            y = y1 + slope * (z - z1)
            lo, hi = (z, hi) if y * y + z * z < top * top else (lo, z)
        return y1 + slope * (lo - z1)


def failed(code, shape=None, part=None):
    measurement, edges, threads = shape or Drawn(code).measured()
    return {r[1] for r in checker.evaluate(part or GEN.parse(code), measurement, edges, threads).rows if not r[0]}


def moved(shape, turn):
    measurement, edges, threads = json.loads(json.dumps(shape))
    box = measurement['bodies'][0]['bbox']
    a, b = turn(box['min']), turn(box['max'])
    box['min'], box['max'] = [min(v) for v in zip(a, b)], [max(v) for v in zip(a, b)]
    return measurement, [{k: turn(v) for k, v in e.items()} for e in edges], threads


class Printed(unittest.TestCase):
    def test_types_and_tables(self):
        self.assertEqual({k for k, r in cat.TYPES.items() if r['kind'] == 'free'}, {'FPQS', 'GFPQS', 'SFPQS', 'CFPQS'})
        self.assertEqual({k: str(r['p']) for k, r in cat.SELECTABLE.items()}, {'6': '4|5', '8': '6|7', '10': '7|8', '13': '8|10', '16': '10'})
        self.assertEqual(sorted(cat.CONFIGURABLE), sorted('5 6 6T 8 8T 10 12 13 16 20'.split()))
        self.assertEqual(sorted(cat.FREE), sorted('5 6 6T 8 8T 10 10T 12 12T 13 13T 16 16T 20 20T'.split()))

    def test_every_range_at_both_ends(self):
        for d, row in cat.FREE.items():
            low, high, b_low = float(row['p_min']), float(row['p_max']), float(row['b_min'])
            for shape, l_low, b_high in (('TA', row['l_min'], row['b_max']), ('TD', row['l_min_diamond'], row['b_max_diamond'])):
                for p, l, b in ((low, l_low, b_low), (high, row['l_max'], b_high)):
                    self.assertIsNone(python(f'FPQS{shape}{d}-P{p:.2f}-L{int(l)}-B{float(b)}')[1], (d, shape))
                base = f'FPQS{shape}{d}-P{low:.2f}'
                for code in (f'{base}-L{int(l_low) - 1}-B{b_low}', f'{base}-L{int(row["l_max"]) + 1}-B{b_low}',
                             f'{base}-L{int(l_low)}-B{b_low - .1:.1f}', f'{base}-L{int(l_low)}-B{float(b_high) + .1:.1f}',
                             f'FPQS{shape}{d}-P{low - .01:.2f}-L{int(l_low)}-B{b_low}', f'FPQS{shape}{d}-P{high + .01:.2f}-L{int(l_low)}-B{b_low}'):
                    self.assertIsNotNone(python(code)[1], code)

    def test_the_thread_end_stays_inside_the_shank(self):
        for code in VALID:
            part = GEN.parse(code)
            self.assertLess(part.depth, part.l, code)
            self.assertLess(part.pilot, part.d, code)

    def test_alteration_limits(self):
        for code, ok in [('JPQSTA8-6.00-RC', True), ('JPQSTA8-6.01-RC', False), ('JPQSTA8-6.00-LAC', True), ('JPQSTD8-6.00-LAC', False),
                         ('JPQSTD10-8.00-LAC', True), ('JPQSTD10-7.99-LAC', False), ('FPQSTA20-P13.00-L20-B10-LAC', True)]:
            self.assertEqual(python(code)[1] is None, ok, code)
        self.assertEqual([GEN.parse(f'JPQSTA{c}-LAC').q for c in ('12-9.99', '12-10.00', '20-16.00', '20-15.99')], [2, 3.5, 5, 3.5])


class Shape(unittest.TestCase):
    def test_codes_of_codes_txt_pass(self):
        rows, seen = set(), []
        for code in VALID:
            row = READER.parse(code)[0]['configuration']
            if row not in rows:
                rows.add(row)
                seen.append(code)
        self.assertEqual(rows, {c['params']['name'] for c in RECIPE if c['command'] == 'config.row'})
        for code in seen + ['JPQSTD20-16.00-LAC', 'FPQSTA16-P16.00-L16-B5-LAC', 'JPQSTA6-6.00', 'JPQSTD5-3.00']:
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_mirrored_and_turned_parts_fail(self):
        for code in ('JPQSTA12-8.00', 'JPQSTD12-8.00'):
            tip = GEN.parse(code)
            end = tip.l + tip.b + tip.p / 2
            self.assertTrue(failed(code, moved(Drawn(code).measured(), lambda p: [end - p[0], p[1], p[2]])), code)
        self.assertTrue(failed('JPQSTD12-8.00', moved(Drawn('JPQSTD12-8.00').measured(), lambda p: [p[0], -p[2], p[1]])))

    def test_swapped_letters_fail(self):
        for code, a, b in [('FPQSTA12-P8.00-L14-B9', 'l', 'b'), ('FPQSTA12-P8.00-L14-B9', 'd', 'p'), ('JPQSTD12-8.00', 'p', 'w'),
                           ('FPQSTA6-P4.00-L10-B5.5', 'l', 'depth')]:
            part = GEN.parse(code)
            x, y = getattr(part, a), getattr(part, b)
            setattr(part, a, y)
            setattr(part, b, x)
            try:
                bad = failed(code, part=part)
            except ValueError:
                continue
            self.assertTrue(bad, f'{code} {a} <-> {b}')

    def test_wrong_recipe_values_fail(self):
        for code, name, value in [('JPQSTA8-6.00', 'shank_d', 7.9), ('JPQSTA8-6.00', 'head_d', 6.1), ('JPQSTA8-6.00', 'shank_l', 14.5),
                                  ('JPQSTA8-6.00', 'head_b', 6.2), ('JPQSTD12-8.00', 'land_w', 2.2), ('JPQSTD12-8.00', 'flare', .3639702343),
                                  ('JPQSTA8-6.00-LAC', 'wrench_q', 2.2)]:
            self.assertTrue(failed(code, Drawn(code, {name: value}).measured()), f'{code} {name}={value}')

    def test_the_tap_drill_is_never_compared(self):
        code = 'JPQSTA8-6.00'
        self.assertEqual(failed(code, Drawn(code, {'pilot_d': 4.4}).measured()), set())
        measurement, edges, threads = Drawn(code).measured()
        rows = checker.evaluate(GEN.parse(code), measurement, edges, threads).rows
        self.assertIn(('bore of the tapped hole (tap drill)', 'not printed'), [(r[1], r[2]) for r in rows])

    def test_the_m26_thread_is_read_with_its_pitch(self):
        code = 'SJPQSTA6T-4.00'
        measurement, edges, threads = Drawn(code).measured()
        self.assertEqual(threads[0]['designation'], 'M2.6x0.45')
        for designation in ('M2.6', 'M2.6x0.35', 'M3'):
            with self.subTest(designation=designation):
                wrong = (measurement, edges, [dict(threads[0], designation=designation)])
                self.assertIn('thread size', failed(code, wrong))

    def test_one_alteration_is_not_another(self):
        for a, b in [('JPQSTA8-6.00', 'JPQSTA8-6.00-RC'), ('JPQSTA8-6.00', 'JPQSTA8-6.00-LAC'), ('JPQSTD12-8.00', 'JPQSTA12-8.00'),
                     ('FPQSTA10-P7.00-L11-B5', 'FPQSTA10T-P7.00-L11-B5')]:
            self.assertTrue(failed(a, Drawn(b).measured()), (a, b))
            self.assertTrue(failed(b, Drawn(a).measured()), (b, a))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        self.assertEqual(self.same('JPQSTA6-4.00'), ('JPQSTA6-4.00', None))
        self.assertEqual(self.same('FPQSTA6-P4.00-L10-B5.5'), ('FPQSTA6-P4.00-L10-B5.5', None))
        self.assertEqual(self.same('FPQSTA6-4.00-10-B5.5-RC'), ('FPQSTA6-P4.00-L10-B5.5-RC', None))

    def test_codes_txt(self):
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
                self.assertEqual(self.same(code), (None, message))
            elif line and not line.startswith('#'):
                self.assertIsNone(self.same(line)[1], line)

    def test_both_readers_agree_on_random_codes(self):
        rng = random.Random(1580)
        ds = '4 5 6 6T 7 8 8T 10 10T 12 12T 13 13T 16 16T 20 20T 25 06'.split()
        ps = '3 3.00 4 4.00 4.5 5 6 6.00 7 8 8.00 10 10.00 13 16 20 20.01 2.99 4.005 4.000 4. .4 P4 P4.00 P8 P10.00'.split()
        ls = [None, '8', '10', 'L10', 'L11', 'L14', 'L20', '17', 'L8.5', 'L10.0', 'L']
        bs = ['2', '2.0', '5', '5.5', '5.55', '10', '15', '30', '30.1', '1.9']
        alts = ['', '', '', 'RC', 'LAC', 'XX', 'rc', 'RCLAC']
        for _ in range(5000):
            code = f'{rng.choice([*cat.TYPES, "jpqs", "JPQ"])}{rng.choice(["TA", "TB", "TD", "ta", "TC"])}{rng.choice(ds)}-{rng.choice(ps)}'
            length = rng.choice(ls)
            if length:
                code += f'-{length}-B{rng.choice(bs)}'
            alt = rng.choice(alts)
            code += f'-{alt}' if alt else ''
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertEqual(ours[1], cat.NOT_A_CODE, code)
            else:
                self.assertEqual(theirs, ours, repr(code))

    def test_no_code_of_another_generator(self):
        for code in ('JPQSTA6-4.00', 'CFPQSTD20T-P13.00-L18-B5'):
            self.assertEqual(registry.find(code).id, ID)

class Spelling(unittest.TestCase):
    def test_the_check_reaches_the_body_under_another_spelling_of_the_code(self):
        # the inserted body keeps the recipe's name; the check once asked for one named after the canonical code
        asked, real = [], checker.run_measure

        def measure(sc_path, commands, out, name):
            asked.extend(c['params']['body'] for c in commands if 'body' in c['params'])
            raise SystemExit('stop before measuring')

        checker.run_measure = measure
        try:
            for code in ('FPQSTA6-4.00-10-B5.5-RC', 'FPQSTA6-P4.00-L10-B5.5-RC'):
                with self.assertRaises(SystemExit):
                    model.spec_check(GEN, GEN.parse(code), Path('x.sc'), Path('.'), 'Pin', code)
        finally:
            checker.run_measure = real
        self.assertEqual(asked, ['Pin'] * 2)
        self.assertEqual(GEN.parse('FPQSTA6-4.00-10-B5.5-RC').code, 'FPQSTA6-P4.00-L10-B5.5-RC')


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('locating-pin').items():
            with (GEN.dir / 'parametric/locating-pin/tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(GEN.dir / 'parametric/locating-pin'), [])


if __name__ == '__main__':
    unittest.main()
