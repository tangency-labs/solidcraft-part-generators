"""MISUMI flat head locating pins, press fit: the printed tables, the check against what the recipe's commands draw, the two code readers."""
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

ID, DESIGN = 'misumi.jpflat.locating-pin', 'jpflat-locating-pin'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)[DESIGN]
RECIPE = json.loads((GEN.dir / f'parametric/{DESIGN}/{DESIGN}.recipe.json').read_text())['commands']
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
    """What the recipe's commands draw with the row and parameters the reader gives for `code`: a round part, so one outline in (x, radius)."""

    def __init__(self, code, change=None):
        reply = READER.parse(code)[0]
        values = {'sqrt': math.sqrt}

        def at(e):
            if isinstance(e, list):
                return [at(v) for v in e]
            return eval(e, {'__builtins__': {}}, values) if isinstance(e, str) else float(e)
        for c in RECIPE:
            p = c['params']
            if c['command'] == 'parameters.add' and p['unit'] != 'text':
                given = (change or {}).get(p['name'], reply['parameters'].get(p['name']))
                values[p['name']] = float(given) if given is not None else at(p['expression'])
        row = next(c['params']['values'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
        off = {k.removeprefix('suppress:') for k, v in row.items() if v is True}
        self.arc, self.hole, self.threads, outlines, arcs = None, None, [], {}, {}
        for c in RECIPE:
            command, p = c['command'], c['params']
            if command == 'sketch.create':
                name = p['name']
                outlines[name] = []
            elif command == 'sketch.line':
                outlines[name] += [tuple(at(q)) for q in p['points'] if isinstance(q, list)]
            elif command == 'sketch.arc.three_point':
                arcs[name] = (outlines[name][-1], tuple(at(p['through'])), tuple(at(p['end'])))
            elif p.get('name') in off:
                continue
            elif command == 'solid.revolve' and p['operation'] == 'new':
                self.outline = outlines[p['sketch']]
            elif command == 'solid.revolve':
                self.arc = arcs[p['sketch']]
            elif command == 'solid.cylinder':
                self.hole = (at(p['base'])[0], at(p['height']), at(p['diameter']) / 2)
            elif command == 'solid.thread':
                self.threads.append((p['designation'], p['length']))

    def volume(self):
        """Cones between the corners of the outline, the arc's own area by slices, less the hole."""
        total = 0
        for (x0, r0), (x1, r1) in zip(self.outline, self.outline[1:]):
            total += math.pi * (x1 - x0) * (r0 * r0 + r0 * r1 + r1 * r1) / 3
        if self.arc:
            (x1, r1), _, (x0, r0) = self.arc                    # from the shoulder down to the shank
            size, n = x1 - x0, 4000
            for i in range(n):
                a = math.pi / 2 * (i + .5) / n                  # the arc is a quarter circle about (x0, r1)
                x_step = size * math.cos(a) * math.pi / 2 / n
                total += math.pi * ((r1 - size * math.cos(a)) ** 2 - r0 * r0) * x_step
        return total - (math.pi * self.hole[2] ** 2 * self.hole[1] if self.hole else 0)

    def measured(self):
        def ring(x, r):
            return {'start': [x, r, 0], 'mid': [x, 0, r], 'end': [x, -r, 0]}
        corners = [q for q in self.outline if q[1] > 0]
        if self.arc:
            corners.remove(corners[2])                          # the corner between shank and shoulder is gone
            corners += [self.arc[0], self.arc[2]]
        if self.hole:
            corners += [(self.hole[0], self.hole[2]), (self.hole[0] + self.hole[1], self.hole[2])]
        end, wide = max(x for x, _ in self.outline), max(r for _, r in self.outline)
        body = {'closed': True, 'bbox': {'min': [0, -wide, -wide], 'max': [end, wide, wide]}, 'volume_mm3': self.volume()}
        threads = [{'designation': m, 'axis': [-1, 0, 0], 'axis_point': [end, 0, 0], 'start': 0, 'end': depth} for m, depth in self.threads]
        return {'bodies': [body]}, [ring(*q) for q in corners], threads


def failed(code, shape=None, part=None):
    measurement, edges, threads = shape or Drawn(code).measured()
    return {r[1] for r in checker.evaluate(part or GEN.parse(code), measurement, edges, threads).rows if not r[0]}


def turned_around(shape):
    measurement, edges, threads = json.loads(json.dumps(shape))
    end = measurement['bodies'][0]['bbox']['max'][0]
    return measurement, [{k: [end - v[0], v[1], v[2]] for k, v in e.items()} for e in edges], threads


class Printed(unittest.TestCase):
    def test_types_and_tables(self):
        self.assertEqual({k: r['no_d'] for k, r in cat.TYPES.items() if r['no_d'] != 'none'}, {'SJP': '13|20', 'CJP': '20'})
        self.assertEqual({k: (r['form'], r['fit']) for k, r in cat.FITS.items()},
                         {'DA': ('selectable', 'm6'), 'DPA': ('selectable', 'p6'), 'DC': ('configurable', 'm6'), 'DPC': ('configurable', 'p6')})
        for table in cat.TABLES.values():
            self.assertEqual(list(table), '1 2 3 4 5 6 8 10 12 13 16 20'.split())
        self.assertEqual({k: str(r['p']) for k, r in cat.SELECTABLE.items() if '|' in str(r['p'])}, {'4': '6|8', '6': '8|10', '10': '12|14'})

    def test_the_tables_agree_where_they_print_the_same_letter(self):
        for d, row in cat.CONFIGURABLE.items():
            for column in ('l', 'b', 'guide', 'c'):
                self.assertEqual(float(cat.SELECTABLE[d][column]), float(row[column]), (d, column))
            for column in ('guide', 'c'):
                self.assertEqual(float(cat.FREE[d][column]), float(row[column]), (d, column))

    def test_every_range_at_both_ends(self):
        for d, row in cat.FREE.items():
            p0, p1, b0, b1 = (float(row[k]) for k in ('p_min', 'p_max', 'b_min', 'b_max'))
            l0, l1 = int(row['l_min']), int(row['l_max'])

            def code(p=p0, l=l0, b=b0):
                return f'FPDC{d}-P{p:.2f}-L{l}-B{b:.1f}'
            for good in (code(), code(p=p1, l=l1, b=b1)):
                self.assertIsNone(python(good)[1], good)
            for bad in (code(p=p0 - .01), code(p=p1 + .01), code(l=l0 - 1), code(l=l1 + 1), code(b=b0 - .1), code(b=b1 + .1)):
                self.assertIsNotNone(python(bad)[1], bad)
        for d, row in cat.CONFIGURABLE.items():
            p0, p1 = float(row['p_min']), float(row['p_max'])
            for p, ok in ((p0, True), (p1, True), (p0 - .01, False), (p1 + .01, False)):
                self.assertEqual(python(f'JPDC{d}-{p:.2f}')[1] is None, ok, (d, p))

    def test_chamfers_and_holes_fit_inside_the_smallest_pins(self):
        for d, row in cat.FREE.items():
            c, p, d_mm = float(row['c']), float(row['p_min']), int(d)
            self.assertGreater(p, d_mm)
            self.assertLess(c, d_mm / 2)
            self.assertLess(c, float(row['b_min']))
            self.assertLessEqual(c + .5, float(row['l_min']))
        for code in VALID:
            part = GEN.parse(code)
            if part.m:
                self.assertLess(part.pilot, float(part.m[1:]))
                self.assertGreaterEqual(part.b, part.depth + 4)

    def test_alteration_limits(self):
        for code, ok in [('FPDC12-P15.00-L12-B10.0-MH', True), ('FPDC12-P15.00-L12-B9.9-MH', False), ('FPDC20-P25.00-L12-B13.0-MH', True),
                         ('FPDC20-P25.00-L12-B12.9-MH', False), ('JPDC10-12.00-RC', True), ('JPDC10-11.99-RC', False), ('JPDC3-3.50-CN', True),
                         ('JPDC2-2.50-CN', False)]:
            self.assertEqual(python(code)[1] is None, ok, code)
        self.assertEqual([(GEN.parse(f'HJPDA{c}-MH').m, GEN.parse(f'HJPDA{c}-MH').depth) for c in ('12-16', '13-18', '16-25', '20-30')],
                         [('M4', 6), ('M4', 6), ('M6', 9), ('M6', 9)])


class Shape(unittest.TestCase):
    def test_codes_of_codes_txt_pass(self):
        rows = {READER.parse(code)[0]['configuration'] for code in VALID}
        self.assertEqual(rows, {c['params']['name'] for c in RECIPE if c['command'] == 'config.row'})
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_turned_around_parts_fail(self):
        for code in ('JPDA12-16', 'JPDA12-16-MH', 'JPDA12-16-RC', 'JPDA12-16-CN'):
            self.assertTrue(failed(code, turned_around(Drawn(code).measured())), code)

    def test_a_thread_in_the_shank_end_fails(self):
        measurement, edges, threads = Drawn('JPDA12-16-MH').measured()
        wrong = [dict(threads[0], axis=[1, 0, 0], axis_point=[0, 0, 0])]
        self.assertEqual(failed('JPDA12-16-MH', (measurement, edges, wrong)), {'thread opens in the head end', 'thread ends at its depth from there'})

    def test_swapped_letters_fail(self):
        for code, a, b in [('FPDC12-P15.97-L12-B5.0', 'l', 'b'), ('FPDC12-P15.97-L12-B5.0', 'd', 'p'), ('FPDC12-P15.97-L12-B5.0', 'b', 'c'),
                           ('FPDC12-P15.97-L12-B11.0-MH', 'depth', 'b'), ('JPDC12-14.01-CN', 'c', 'head_c')]:
            part = GEN.parse(code)
            x, y = getattr(part, a), getattr(part, b)
            setattr(part, a, y)
            setattr(part, b, x)
            self.assertTrue(failed(code, part=part), f'{code} {a} <-> {b}')

    def test_wrong_recipe_values_fail(self):
        for code, name, value in [('JPDC12-14.01', 'shank_d', 11.9), ('JPDC12-14.01', 'head_d', 14.1), ('JPDC12-14.01', 'shank_l', 19.5),
                                  ('JPDC12-14.01', 'head_b', 20.2), ('JPDC12-14.01', 'shank_c', 1.5), ('JPDC12-14.01', 'head_c', 1.5),
                                  ('JPDC12-14.01-MH', 'tap_depth', 7), ('JPDC12-14.01-CN', 'head_c', .6), ('JPDC12-14.01-CN', 'shank_c', .5)]:
            self.assertTrue(failed(code, Drawn(code, {name: value}).measured()), f'{code} {name}={value}')

    def test_what_the_page_leaves_open_is_never_compared(self):
        self.assertEqual(failed('JPDA12-16-CN', Drawn('JPDA12-16-CN', {'head_c': .3}).measured()), set())
        self.assertEqual(failed('JPDA12-16-MH', Drawn('JPDA12-16-MH', {'pilot_d': 3.2}).measured()), set())

        def gaps(code):
            return [r[1] for r in checker.evaluate(GEN.parse(code), *Drawn(code).measured()).rows if r[0] == 'GAP']
        plain = 'center holes, identification groove, relief at the shoulder'
        self.assertEqual(gaps('JPDA12-16'), [plain])
        self.assertEqual(gaps('JPDPA12-16'), ['insertion guide of the p6 shank', plain])
        self.assertEqual(gaps('JPDPA1-2'), [plain])
        self.assertEqual(gaps('JPDA12-16-CN'), ['size of the CN chamfer', plain])
        self.assertEqual(gaps('JPDA12-16-MH'), ['bore of the tapped hole (tap drill)', plain])
        self.assertEqual(gaps('JPDA12-16-RC'), ['center holes, identification groove'])

    def test_one_alteration_is_not_another(self):
        codes = ['JPDA16-25', 'JPDA16-25-MH', 'JPDA16-25-RC', 'JPDA16-25-CN']
        for a in codes:
            for b in codes:
                if a != b:
                    self.assertTrue(failed(a, Drawn(b).measured()), (a, b))
        self.assertTrue(failed('JPDA12-16-MH', Drawn('FPDC16-P17.00-L20-B20.0-MH').measured()))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('JPDA8-12', 'SJPDPC10-14.01', 'CFPDC12-P15.97-L12-B3.5', 'JPDPC12-14.01-MH', 'BFPDC6-P8.00-L9-B5.0-CN'):
            self.assertEqual(self.same(code), (code, None))
        self.assertEqual(self.same('fpdc12-p16-l12-b4-rc'), ('FPDC12-P16.00-L12-B4.0-RC', None))
        self.assertEqual(self.same('JPDA8-12.00'), ('JPDA8-12', None))

    def test_codes_txt(self):
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
                self.assertEqual(self.same(code), (None, message))
            elif line and not line.startswith('#'):
                self.assertEqual(self.same(line), (line, None))

    def test_both_readers_agree_on_random_codes(self):
        rng = random.Random(1586)
        ds = '0 1 2 3 4 6 7 8 10 12 13 16 20 08'.split()
        ps = '1.50 2 2.51 3 3.50 5 6 8 8.00 10 12 12.005 12.000 14.01 16 18 25 30 30.01 6. 6..1 1234'.split()
        ls, bs = '1 2 3 5 5.0 5.5 12 20 24 40 41'.split(), '1.9 2 3.5 3.55 5 9.9 10 12.9 13 20 30.0 30.1'.split()
        alts = ['', '', '', 'MH', 'RC', 'CN', 'XX', 'mh', 'MH-RC', 'CN-CN', 'RC5', 'ABCDEF']
        for _ in range(6000):
            code = f'{rng.choice([*cat.TYPES, "jp", "JPX"])}{rng.choice(["DA", "DPA", "DC", "DPC", "dc", "DD"])}{rng.choice(ds)}-'
            if rng.random() < .5:
                code += rng.choice(['', '', 'P']) + rng.choice(ps)
            else:
                code += f'{rng.choice(["P", "P", "P", ""])}{rng.choice(ps)}-L{rng.choice(ls)}-B{rng.choice(bs)}'
            alt = rng.choice(alts)
            code += f'-{alt}' if alt else ''
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertEqual(ours[1], cat.NOT_A_CODE, code)
            else:
                self.assertEqual(theirs, ours, repr(code))

    def test_the_codes_belong_to_this_generator(self):
        for code in ('JPDA8-12', 'CFPDC12-P15.97-L12-B3.5', 'JPDPC12-14.01-MH'):
            self.assertEqual(registry.find(code).id, ID)
        for code in ('JPQSTA6-4.00', 'FPQSTA6-P4.00-L10-B5.5'):
            self.assertNotEqual(registry.find(code).id, ID)
            self.assertIsNone(READER.parse(code), code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables(DESIGN).items():
            with (GEN.dir / f'parametric/{DESIGN}/tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(GEN.dir / f'parametric/{DESIGN}'), [])

    def test_the_thread_steps_start_from_their_own_size_and_end_on_the_defaults(self):
        defaults = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
        sizes = {}
        for c in RECIPE:
            if c['command'] == 'parameters.change':
                sizes = c['params']['changes']
            elif c['command'] == 'solid.thread':
                x, y, z = c['params']['faces'][0]['point']
                end = float(sizes['shank_l']) + float(sizes['head_b'])
                self.assertTrue(end - float(sizes['tap_depth']) < x < end)
                self.assertEqual((y, z), (float(sizes['pilot_d']) / 2, 0))
        self.assertEqual(sizes, {k: defaults[k] for k in sizes})


if __name__ == '__main__':
    unittest.main()
