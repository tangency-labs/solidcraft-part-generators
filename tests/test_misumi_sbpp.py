"""MISUMI soft tip set screws and crush pads: the printed values, the check, the recipe profiles and the two code readers."""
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

ID = 'misumi.sbpp.set-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
DESIGNS = ('set-screw', 'cap-set-screw', 'crush-pad')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)

# 2019 US p.2410, typed from the page.
SET = {3: (.5, 1.5, 1.5, 2.0, [5, 6, 8, 10, 12, 16, 20], []), 4: (1, 2, 2, 2.5, [6, 8, 10, 12, 16, 20], []),
       5: (1, 3, 2.5, 3.0, [8, 10, 12, 16, 20, 25], []), 6: (1, 4, 3, 3.5, [8, 10, 12, 16, 20, 25, 30, 40, 50], []),
       8: (2, 6, 4, 5.0, [10, 12, 16, 20, 25, 30, 40, 50], [60]), 10: (2, 8, 5, 6.0, [12, 16, 20, 25, 30, 40, 50], [60, 80]),
       12: (2, 10, 6, 8.0, [16, 20, 25, 30, 40, 50], [60, 80, 100])}
CAP = {3: (5.5, 3, .5, 1.5, 2.5, .5, [10, 15, 20]), 4: (7, 4, 1, 2, 3, .6, [10, 15, 20]), 5: (8.5, 5, 1, 3, 4, .6, [15, 20, 30]),
       6: (10, 6, 1, 4, 5, .7, [15, 20, 30]), 8: (13, 8, 2, 6, 6, 1.0, [20, 30, 40])}
PADS = {3: (2.2, 2.0, .5, .2), 4: (3.0, 2.5, .5, .2), 5: (3.9, 3.0, 1.0, .2), 6: (4.7, 3.5, 1.0, .2),
        8: (6.4, 4.5, None, .2), 10: (8.2, 5.5, None, .3), 12: (9.9, 6.5, None, .3)}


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


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def design_of(part):
    return {'set': 'set-screw', 'cap': 'cap-set-screw', 'pad': 'crush-pad'}[part.family]


def values(code):
    """The parameter values the recipe's configuration row and the reader give for `code`."""
    design = design_of(GEN.parse(code))
    reply = READERS[design].parse(code)[0]
    row = next(c['params'] for c in recipe(design)
               if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    out = {k.removeprefix('param:'): float(v) for k, v in row['values'].items()}
    if 'length' in reply['parameters']:
        out['length'] = float(reply['parameters']['length'])
    return design, out


def built(code):
    """(profile of the recipe revolved about X, hex socket as (start x, depth, across flats) or None)."""
    design, numbers = values(code)
    commands = recipe(design)
    at = lambda v: float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}}, numbers)
    points = next(c['params'] for c in commands if c['command'] == 'sketch.line')['points']
    profile = [(at(x), at(r)) for x, r in points]
    socket = None
    if design != 'crush-pad':
        plane = [c['params'] for c in commands if c['command'] == 'sketch.create'][1]
        cut = next(c['params'] for c in commands if c['command'] == 'solid.extrude')
        socket = (at(plane.get('offset', 0)), at(cut['distance']), numbers['socket_af'])
    return profile, socket


def measured(profile, socket):
    """inspect.measure, model.faces and model.edges of the profile revolved about X, with the hex socket cut."""
    xs, radii = [p[0] for p in profile], [p[1] for p in profile]
    outer = max(radii)
    body = {'closed': True, 'bbox': {'min': [min(xs), -outer, -outer], 'max': [max(xs), outer, outer]}}
    faces = [{'plane_normal': [1, 0, 0], 'centroid': [a[0], 0, 0]} for a, b in zip(profile, profile[1:] + profile[:1])
             if a[0] == b[0] and max(a[1], b[1])]
    edges = [{'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]} for x, r in profile if r]
    if socket:
        start, depth, across = socket
        faces.append({'plane_normal': [1, 0, 0], 'centroid': [start + depth, 0, 0]})
        for i in range(6):
            a = math.radians(60 * i)
            n = [0, math.cos(a), math.sin(a)]
            faces.append({'plane_normal': n, 'centroid': [start + depth / 2, across / 2 * n[1], across / 2 * n[2]]})
    return {'bodies': [body]}, faces, edges


def failed(code, shape=None):
    rows = checker.evaluate(GEN.parse(code), *measured(*(shape or built(code))))
    return {r[1] for r in rows.rows if r[0] is False}


def mirrored(shape):
    """The same body turned end for end inside its own length: every x becomes (first + last) - x."""
    profile, socket = shape
    total = min(x for x, r in profile) + max(x for x, r in profile)
    flipped = [(total - x, r) for x, r in reversed(profile)]
    return flipped, socket and (total - socket[0], -socket[1], socket[2])


class Printed(unittest.TestCase):
    def test_set_screw_table(self):
        got = {r['key']: (float(r['S']), float(r['d']), float(r['B']), float(r['C']),
                          [int(v) for v in r['lengths'].split('|')], [int(v) for v in r['paren_lengths'].split('|') if v])
               for r in cat.SET.values()}
        self.assertEqual(got, {f'M{m}': v for m, v in SET.items()})

    def test_cap_table(self):
        got = {r['key']: tuple(float(r[c]) for c in ('A', 'E', 'S', 'd', 'B', 'e')) + ([int(v) for v in r['lengths'].split('|')],)
               for r in cat.CAP.values()}
        self.assertEqual(got, {f'M{m}': v for m, v in CAP.items()})

    def test_pad_table(self):
        want = {f'SEPN{m}': (d, t, c) for m, (d, t, _, c) in PADS.items()}
        want.update({f'SEPNS{m}': (d, thin, .1) for m, (d, _, thin, _c) in PADS.items() if thin})
        self.assertEqual({k: (float(r['d']), float(r['t']), float(r['C'])) for k, r in cat.PADS.items()}, want)

    def test_types(self):
        sizes = {k: [int(v) for v in t['sizes'].split('|')] for k, t in cat.TYPES.items()}
        for typ in ('SBPP', 'SBCP', 'SBPPS', 'SBCPS'):
            self.assertEqual(sizes[typ], list(SET), typ)
        self.assertEqual(sizes['SBCT'], [5, 6, 8, 10, 12])
        self.assertEqual(sizes['SBCTS'], [5, 6, 8, 10, 12])
        self.assertEqual({k for k, t in cat.TYPES.items() if t['paren'] == 'yes'}, {'SBPP', 'SBCP'})
        self.assertEqual(sizes['SEPNS'], [3, 4, 5, 6])

    def test_number_of_codes(self):
        count = sum(len(cat.lengths(t, s)) if k['family'] != 'pad' else 1
                    for t, k in cat.TYPES.items() for s in k['sizes'].split('|'))
        self.assertEqual(count, 2 * 55 + 2 * 49 + 36 + 36 + 4 * 15 + 2 * 7 + 2 * 4)

    def test_the_unprinted_cap_socket_depth_is_the_smallest_scaling_rounded_down(self):
        figure = {r['key']: float(r['value']) for r in csv.DictReader((GEN.dir / 'data/figure.csv').open())}
        for m, (_, e_head, s, _, _, e, lengths) in CAP.items():
            printed = {'E': e_head, 'L': min(lengths), 'S': s, 'e': e}
            smallest = min(figure['socket'] / figure[k] * v for k, v in printed.items())
            self.assertEqual(cat.DEPTH[f'M{m}'], math.floor(smallest * 10) / 10, m)


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_a_mirrored_screw_or_cap_screw_fails(self):
        for code in ('SBPP8-30', 'SBCT5-8', 'CBPP3-10', 'CBCP8-40'):
            with self.subTest(code=code):
                self.assertTrue(failed(code, mirrored(built(code))))

    def test_socket_at_the_tip_end_fails(self):
        profile, (start, depth, across) = built('SBPP8-30')
        self.assertIn('hex socket opens at the socket end face, not at the tip',
                      failed('SBPP8-30', (profile, (32, -depth, across))))

    def test_swapped_letters_fail(self):
        for code, swaps in (('SBPP8-30', [('tip_d', 'socket_af'), ('tip_d', 'thread_d'), ('tip_s', 'socket_depth')]),
                            ('CBPP5-20', [('head_d', 'head_h'), ('tip_d', 'socket_af'), ('tip_s', 'head_h')]),
                            ('SEPN5', [('pad_d', 'pad_t')])):
            design, numbers = values(code)
            for a, b in swaps:
                with self.subTest(code=code, swap=(a, b)):
                    changed = dict(numbers, **{a: numbers[b], b: numbers[a]})
                    original = globals()['values']
                    globals()['values'] = lambda _: (design, changed)
                    try:
                        shape = built(code)
                    finally:
                        globals()['values'] = original
                    self.assertTrue(failed(code, shape))

    def test_a_tip_counted_inside_l_fails(self):
        profile, socket = built('SBCP6-20')
        short = [(x - 1 if x else x, r) for x, r in profile]
        self.assertIn('tip end of the part (x): L + S', failed('SBCP6-20', (short, socket)))

    def test_wrong_socket_depth_of_a_set_screw_fails(self):
        profile, (start, depth, across) = built('SBCP6-20')
        self.assertIn('C socket depth', failed('SBCP6-20', (profile, (start, depth + .2, across))))

    def test_pad_chamfers(self):
        for code, chamfer, passes in (('SEPNS3', 0.05, True), ('SEPNS3', 0.2, False), ('SEPN10', 0.3, True), ('SEPN10', 0.2, False)):
            part = GEN.parse(code)
            r, t = part.d / 2, part.length
            profile = [(0, 0), (0, r - chamfer), (chamfer, r), (t - chamfer, r), (t, r - chamfer), (t, 0)]
            if code == 'SEPNS3' and not passes:
                self.assertTrue(failed(code, (profile, None)))
            else:
                self.assertEqual(not failed(code, (profile, None)), passes, (code, chamfer))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('SBPP10-50', 'CBPP3-10', 'SEPN5', 'PACK-SEPN4'):
            self.assertEqual(self.same(code), (code, None))

    def test_every_listed_length_and_its_neighbors(self):
        for typ, kind in cat.TYPES.items():
            for size in ('2', '3', '4', '5', '6', '7', '8', '10', '12'):
                if kind['family'] == 'pad':
                    self.same(typ + size)
                    continue
                for length in (4, 5, 6, 8, 10, 12, 15, 16, 20, 25, 30, 40, 50, 60, 80, 100, 110):
                    code = f'{typ}{size}-{length}'
                    offered = size in kind['sizes'].split('|') and str(length) in cat.lengths(typ, size)
                    self.assertEqual(self.same(code)[0] is not None, offered, code)

    def test_parenthesized_lengths(self):
        self.assertEqual(self.same('SBCP12-100'), ('SBCP12-100', None))
        self.assertEqual(self.same('SBCPS12-100')[1], 'SBCPS12-100: L 100 mm is printed in parentheses, for SBPP and SBCP only '
                                                      '(2019 US catalog p.2410); SBCPS12 lists up to 50 mm')

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 20)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2410)
        lengths = ['5', '05', '10', '60', '100', '1000', '', '8.0', '12']
        for _ in range(700):
            code = (rng.choice(list(cat.TYPES)) + rng.choice(['', '', '', '-', ' ']) + rng.choice(['3', '03', '8', '12', '120', ''])
                    + rng.choice(['-', '-', '-', '', '--', '.']) + rng.choice(lengths))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-SP0.3') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('SBPP10-50', 'CBCPS8-20', 'PACK-SEPNS6'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('SBCTS6-16', 'CBPPS5-15', 'PACK-SEPN4'):
            reply = READERS[design_of(GEN.parse(code))].parse(code)[0]['parameters']
            again = reply['part_type'] + reply['size_code'] + ('-' + reply['length_code'] if 'length_code' in reply else '')
            self.assertEqual(again, code)


if __name__ == '__main__':
    unittest.main()
