"""MISUMI large head locating pins with threaded shank: the printed tables, the check against what the recipe's commands draw, the two code readers."""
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

ID, DESIGN = 'misumi.jpn.locating-pin', 'jpn-locating-pin'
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
        off = {k.removeprefix('suppress:') for k, v in row.items() if v is True}
        self.flats, self.boxes, self.thread, outlines = {}, {}, None, {}
        for c in RECIPE:
            command, p = c['command'], c['params']
            if command == 'sketch.create':
                name = p['name']
                outlines[name] = []
            elif command == 'sketch.line':
                outlines[name] += [tuple(at(q)) for q in p['points'] if isinstance(q, list)]
            elif p.get('name') in off:
                continue
            elif command == 'solid.cylinder':
                self.d, self.end = at(p['diameter']) / 2, at(p['height'])
            elif command == 'solid.revolve':
                self.head = outlines[p['sketch']]
            elif command == 'solid.extrude':
                self.flats[p['name']] = outlines[p['sketch']]
            elif command == 'solid.box':
                self.boxes[p['name']] = (at(p['corner']), at(p['length']), at(p['width']))
            elif command == 'solid.thread':
                self.thread = (p['designation'], at(p['length']))
        (self.shoulder, _), (_, self.r), (self.taper, _), (self.tip, self.tip_r), _ = self.head

    def radius(self, x):
        return self.r if x <= self.taper else self.r + (self.tip_r - self.r) * (x - self.taper) / (self.tip - self.taper)

    def edge_of(self, name, z):
        """Where the outline of a flat cutter starts at height z."""
        (y0, z0), (y1, z1), (y2, z2) = self.flats[name][:3]
        return y1 + (y0 - y1) * (z - z1) / (z0 - z1) if z >= z1 else y1 + (y2 - y1) * (z - z1) / (z2 - z1)

    def section(self, radius, boxed, n=720):
        """Area of the head's section: strips along Y at heights z = radius sin(a)."""
        total = 0
        for i in range(n):
            a = -math.pi / 2 + math.pi * (i + .5) / n
            z, y = radius * math.sin(a), radius * math.cos(a)
            low, high = -y, y
            if self.flats:
                low, high = max(low, self.edge_of('FlatsMinus', z)), min(high, self.edge_of('FlatsPlus', z))
            if boxed:
                low, high = max(low, self.sides()[0]), min(high, self.sides()[1])
            total += max(high - low, 0) * radius * math.cos(a) * math.pi / n
        return total

    def sides(self):
        (corner, _, width) = self.boxes['WrenchFlatMinus']
        return corner[1] + width, self.boxes['WrenchFlatPlus'][0][1]

    def volume(self, n=160):
        out = math.pi * self.d ** 2 * self.end
        cut = self.boxes['WrenchFlatPlus'][1] if self.boxes else 0
        if cut:
            out += self.section(self.r, True) * cut
        out += self.section(self.r, False) * (self.taper - self.shoulder - cut)
        step = (self.tip - self.taper) / n
        return out + sum(self.section(self.radius(self.taper + (i + .5) * step), False) for i in range(n)) * step

    def measured(self):
        def line(*points):
            return dict(zip(('start', 'mid', 'end'), map(list, points)))

        def ring(x, r):
            return line((x, r, 0), (x, 0, r), (x, -r, 0))

        def along(x0, x1, y, z):
            return line((x0, y, z), ((x0 + x1) / 2, y, z), (x1, y, z))
        edges, wide = [ring(0, self.d), ring(self.shoulder, self.d)], self.r
        if self.flats:
            waist = {n: self.edge_of(n, 0) for n in self.flats}
            wide = max(self.d, waist['FlatsPlus'])
            for name in self.flats:
                low, high = 0.0, self.r
                for _ in range(60):                             # where the flat meets the round part
                    z = (low + high) / 2
                    low, high = (z, high) if math.hypot(self.edge_of(name, z), z) < self.r else (low, z)
                for z in (low, -low):
                    edges.append(along(self.shoulder, self.taper, self.edge_of(name, z), z))
                end = next((x for x in (self.taper + (self.tip - self.taper) * (self.r - abs(waist[name])) / (self.r - self.tip_r),) if x < self.tip), self.tip)
                edges.append(along(self.shoulder, end, waist[name], 0))
        else:
            edges += [ring(self.shoulder, self.r), ring(self.taper, self.r), ring(self.tip, self.tip_r)]
        for (corner, length, width), y in zip(self.boxes.values(), (self.sides()[1], self.sides()[0]) if self.boxes else ()):
            z = math.sqrt(self.r ** 2 - y ** 2)
            edges += [along(corner[0], corner[0] + length, y, z), along(corner[0], corner[0] + length, y, -z)]
        body = {'closed': True, 'bbox': {'min': [0, -wide, -self.r], 'max': [self.tip, wide, self.r]}, 'volume_mm3': self.volume()}
        threads = [{'designation': self.thread[0], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': 0, 'end': self.thread[1]}]
        return {'bodies': [body]}, edges, threads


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
        self.assertEqual(sorted(k for k, r in cat.TYPES.items() if r['diamond'] == 'no'), ['BFPN', 'CFPNL', 'CJPN', 'HJPN'])
        self.assertEqual(sorted(k for k, r in cat.TYPES.items() if r['selectable'] == 'yes'), ['CJPN', 'JPN', 'SJPN'])
        self.assertEqual({k: str(r['p']) for k, r in cat.SELECTABLE.items()},
                         {'3': '3.5|4|4.5|5|6', '4': '4.5|5|6|7', '5': '6|7|8', '6': '7|8|9|10', '8': '9|10|11|12|13', '10': '11|12|13'})
        for table in (cat.CONFIGURABLE, cat.FREE, cat.FREE_ML):
            self.assertEqual(list(table), '3 4 5 6 8 10 12 16 20'.split())

    def test_m_and_w_are_one_value_per_d_on_every_table(self):
        for d, row in cat.FREE.items():
            for table in (cat.CONFIGURABLE, cat.FREE_ML):
                self.assertEqual((float(row['nose']), float(row['w'])), (float(table[d]['nose']), float(table[d]['w'])), d)

    def test_every_range_at_both_ends(self):
        for typ, table in (('FPN', cat.FREE), ('FPNL', cat.FREE_ML)):
            for d, row in table.items():
                for shape in 'AD':
                    limit = '_diamond' if shape == 'D' and typ == 'FPN' else ''
                    p0, p1, b0, b1 = (float(row[k]) for k in ('p_min', 'p_max' + limit, 'b_min', 'b_max' + limit))
                    l1 = int(row['l_max'])
                    ml0, ml1 = (int(row['ml_min']), int(row['ml_max'])) if typ == 'FPNL' else (None, None)

                    def code(p=p0, l=0, b=b0, ml=ml0):
                        return f'{typ}{shape}{d}-P{p:.2f}-L{l}-B{b:.1f}' + (f'-ML{ml}' if ml else '')
                    for good in (code(), code(p=p1, l=l1, b=b1, ml=ml1)):
                        self.assertIsNone(python(good)[1], good)
                    wrong = [code(p=p0 - .01), code(p=p1 + .01), code(l=l1 + 1), code(b=b0 - .1), code(b=b1 + .1)]
                    for bad in wrong + ([code(ml=ml0 - 1), code(ml=ml1 + 1)] if ml0 else []):
                        self.assertIsNotNone(python(bad)[1], bad)

    def test_the_thread_is_shorter_than_ml_when_l_is_under_two_pitches(self):
        for code, length in (('FPNA8-P10.00-L0-B4.0', 9.5), ('FPNA8-P10.00-L2-B4.0', 9.5), ('FPNA8-P10.00-L3-B4.0', 12), ('FPNA20-P25.00-L5-B5.0', 30),
                             ('FPNA20-P25.00-L4-B5.0', 25), ('FPNLA3-P5.00-L0-B4.0-ML3', 2)):
            self.assertEqual(GEN.parse(code).thread, length, code)
            self.assertEqual(READER.parse(code)[0]['parameters']['thread_l'], length, code)

    def test_every_head_is_wider_than_its_shank_and_its_tip_is_open(self):
        for code in VALID:
            part = GEN.parse(code)
            self.assertGreater(part.p, part.d, code)
            self.assertGreater(checker.tip_radius(part), 0, code)
            self.assertGreater(part.thread, 0, code)


class Shape(unittest.TestCase):
    def test_codes_of_codes_txt_pass(self):
        rows, seen = set(), []
        for code in VALID:
            row = READER.parse(code)[0]['configuration']
            if row not in rows:
                rows.add(row)
                seen.append(code)
        self.assertEqual(rows, {c['params']['name'] for c in RECIPE if c['command'] == 'config.row'})
        for code in seen + ['JPNBB10-13', 'JPND3-3.50', 'JPND3-6.00', 'JPND10-11.00', 'JPNA20-30.00-SC27', 'CFPNLA20-P30.00-L20-B20.0-ML40-SC29']:
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_mirrored_and_turned_parts_fail(self):
        for code in ('JPNA12-15.00', 'JPND12-15.00', 'FPNA8-P11.00-L5-B12.0-SC9'):
            part = GEN.parse(code)
            end = part.ml + part.l + part.b + part.nose
            self.assertTrue(failed(code, moved(Drawn(code).measured(), lambda p: [end - p[0], p[1], p[2]])), code)
        for code in ('JPND12-15.00', 'FPNA8-P11.00-L5-B12.0-SC9'):
            self.assertTrue(failed(code, moved(Drawn(code).measured(), lambda p: [p[0], -p[2], p[1]])), code)

    def test_swapped_letters_fail(self):
        for code, a, b in [('FPNA12-P15.00-L14-B9.0', 'l', 'b'), ('FPNA12-P15.00-L14-B9.0', 'd', 'p'), ('FPNA12-P15.00-L14-B9.0', 'b', 'nose'),
                           ('FPNLA8-P9.51-L5-B4.5-ML10', 'l', 'ml'), ('FPNLA8-P9.51-L5-B4.5-ML10', 'b', 'ml'), ('JPND12-15.00', 'p', 'w')]:
            part = GEN.parse(code)
            x, y = getattr(part, a), getattr(part, b)
            setattr(part, a, y)
            setattr(part, b, x)
            if (a, b) == ('l', 'ml'):
                part.thread = part.ml                       # the shoulder stays: only the end of the thread moves
            try:
                bad = failed(code, part=part)
            except ValueError:
                continue
            self.assertTrue(bad, f'{code} {a} <-> {b}')

    def test_wrong_recipe_values_fail(self):
        for code, name, value in [('JPNA8-10.00', 'shank_d', 7.9), ('JPNA8-10.00', 'head_d', 10.1), ('JPNA8-10.00', 'stud_l', 12.5),
                                  ('JPNA8-10.00', 'grip_l', 4.5), ('JPNA8-10.00', 'head_b', 8.2), ('JPNA8-10.00', 'nose_l', 3), ('JPNA8-10.00', 'thread_l', 9.5),
                                  ('JPND12-15.00', 'land_w', 5.2), ('JPND12-15.00', 'flare', .3639702343), ('FPNA8-P11.00-L5-B12.0-SC9', 'flat_w', 8)]:
            self.assertTrue(failed(code, Drawn(code, {name: value}).measured()), f'{code} {name}={value}')

    def test_a_wrench_flat_on_one_side_only_fails(self):
        code = 'FPNA8-P11.00-L5-B12.0-SC9'
        measurement, edges, threads = Drawn(code).measured()
        kept = [e for e in edges if not (e['start'][1] == -4.5)]
        self.assertEqual({n for n in failed(code, (measurement, kept, threads))},
                         {'wrench flat -Y starts at the shoulder', 'wrench flat -Y ends 10 mm from the shoulder'})

    def test_what_is_not_printed_is_named_and_never_compared(self):
        code = 'JPNA8-10.00'
        rows = checker.evaluate(GEN.parse(code), *Drawn(code).measured()).rows
        self.assertEqual([r[1] for r in rows if r[0] == 'GAP'], ['relief at the shoulder, end chamfer, center holes, identification groove'])

    def test_another_code_fails(self):
        for a, b in [('JPNA8-10.00', 'JPND8-10.00'), ('JPNA20-24.00', 'JPNA20-24.00-SC22'), ('JPNA5-6.00', 'JPNA6-7.00'),
                     ('FPNLA8-P9.51-L8-B4.0-ML8', 'FPNA8-P9.51-L8-B4.0')]:
            self.assertTrue(failed(a, Drawn(b).measured()), (a, b))
            self.assertTrue(failed(b, Drawn(a).measured()), (b, a))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('JPNA3-5.20', 'FPNA5-P6.00-L5-B4.0', 'FPNLA8-P9.51-L8-B4.0-ML8'):
            self.assertEqual(self.same(code), (code, None))
        self.assertEqual(self.same('fpna5-p6-l5-b4'), ('FPNA5-P6.00-L5-B4.0', None))
        self.assertEqual(self.same('JPNBB4-5.00'), ('JPNBB4-5', None))

    def test_codes_txt(self):
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
                self.assertEqual(self.same(code), (None, message))
            elif line and not line.startswith('#'):
                self.assertEqual(self.same(line), (line, None))

    def test_both_readers_agree_on_random_codes(self):
        rng = random.Random(1548)
        ds = '2 3 4 5 6 8 10 12 13 16 20 05'.split()
        ps = '3.5 3.50 4 4.50 5.20 6 6.005 6.000 7 8.00 9.51 10 11.00 13 15 18.01 22 30 30.01 6. 6..1 1234'.split()
        ls = '0 1 2 3 5 5.0 5.5 10 15 16 20 21'.split()
        bs = '0.9 1 1.0 3 4.0 4.05 5 10.1 11 11.1 15.1 20.1 30 30.1'.split()
        alts = ['', '', '', 'SC5', 'SC8', 'SC9', 'SC10', 'SC21', 'SC', 'SC123', 'LAC', 'NNC', 'XX', 'sc9', '9SC', 'SC9X']
        for _ in range(6000):
            code = f'{rng.choice([*cat.TYPES, "jpn", "FPNLX"])}{rng.choice(["A", "BB", "D", "a", "B"])}{rng.choice(ds)}-'
            if rng.random() < .4:
                code += rng.choice(['', '', 'P']) + rng.choice(ps)
            else:
                code += f'{rng.choice(["P", "P", "P", ""])}{rng.choice(ps)}-L{rng.choice(ls)}-B{rng.choice(bs)}'
                if rng.random() < .5:
                    code += f'-ML{rng.choice(["3", "8", "10", "8.5", "20", "30", "41"])}'
            alt = rng.choice(alts)
            code += f'-{alt}' if alt else ''
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertEqual(ours[1], cat.NOT_A_CODE, code)
            else:
                self.assertEqual(theirs, ours, repr(code))

    def test_the_codes_belong_to_this_generator(self):
        for code in ('JPNA3-5.20', 'CFPNLA8-P9.51-L8-B4.0-ML8'):
            self.assertEqual(registry.find(code).id, ID)
        for code in ('JPQSTA6-4.00', 'FPQSTA6-P4.00-L10-B5.5'):
            self.assertNotEqual(registry.find(code).id, ID)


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
                self.assertEqual('M' + sizes['shank_d'], c['params']['designation'])
                self.assertEqual(c['params']['faces'][0]['point'][1], float(sizes['shank_d']) / 2)
        self.assertEqual(sizes, {k: defaults[k] for k in sizes})


if __name__ == '__main__':
    unittest.main()
