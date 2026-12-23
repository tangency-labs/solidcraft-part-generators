"""MISUMI external retaining rings and E-rings: the printed cells, both code readers, the recipe geometry and the checker."""
import csv
import dataclasses
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/misumi/stwn/external-ring'
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry                   # noqa: E402
from runtime.check import GAP                                 # noqa: E402
from tests import rhai_reader                                 # noqa: E402

ID = 'misumi.stwn.external-ring'
generator = [g for g in registry.generators() if g.id == ID][0]
cat = generator.module('catalogue')
checker = generator.module('check')
DESIGNS = ('stwn-c-ring', 'stwn-c-ring-slot', 'stwn-e-ring')


def code_lines():
    return [l.split('#')[0].strip() for l in (GEN / 'codes.txt').read_text().splitlines() if l.split('#')[0].strip()]


VALID = [l for l in code_lines() if not l.startswith('!')]


def data(name):
    with (GEN / 'data' / name).open(newline='') as f:
        return list(csv.DictReader(f))


def recipe(design):
    return json.loads((GEN / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def named(design):
    """The commands that have a name, and the curves of each sketch."""
    commands, curves, sketch = {}, {}, None
    for c in recipe(design):
        p = c['params']
        if c['command'] == 'sketch.create':
            sketch = p['name']
        elif c['command'] in ('sketch.line', 'sketch.arc.three_point'):
            curves.setdefault(sketch, []).append(p)
        elif c['command'].startswith('solid.'):
            commands[p['name']] = p
    return commands, curves


def row_values(part):
    commands = recipe(part.design)
    names = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
    row = [c for c in commands if c['command'] == 'config.row' and c['params']['name'] == part.row][0]
    names.update({k[6:]: v for k, v in row['params']['values'].items()})
    return {k: float(v) for k, v in names.items() if k not in ('part_type', 'size_code')}


def reader_of(part):
    names = row_values(part)

    def value(expression):
        if isinstance(expression, (int, float)):
            return float(expression)
        return float(eval(expression.replace('^', '**'), {'__builtins__': {}, 'sqrt': math.sqrt}, names))
    return value, names


def cylinder(x, y, radius):
    return {'surface_type': 'cylinder', 'cylinder': {'axis': [0, 0, 1], 'origin': [x, y, 0], 'radius': radius}}


def plane(normal, centroid):
    return {'surface_type': 'plane', 'plane_normal': [*normal, 0], 'centroid': [*centroid, 0]}


def circle_through(a, b, c):
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    s = [p[0] ** 2 + p[1] ** 2 for p in (a, b, c)]
    x = (s[0] * (b[1] - c[1]) + s[1] * (c[1] - a[1]) + s[2] * (a[1] - b[1])) / d
    y = (s[0] * (c[0] - b[0]) + s[1] * (a[0] - c[0]) + s[2] * (b[0] - a[0])) / d
    return (x, y), math.dist((x, y), a)


def chain(curves, value):
    """The curves of a sketch as (kind, start, through, end); a named point is the matching end of another curve."""
    points = lambda p: [value(p[0]), value(p[1])]
    out, ends = [], {}
    counts = {'l': 0, 'a': 0}

    def point(p):
        return ends[p] if isinstance(p, str) else points(p)

    pending = []
    for c in curves:
        if 'points' in c:
            named_end = c['points'][-1]
            seq = [point(p) if not (isinstance(p, str) and p not in ends) else p for p in c['points']]
            for a, b in zip(seq, seq[1:]):
                counts['l'] += 1
                key = f"l{counts['l']}"
                ends[key + '.start'], ends[key + '.end'] = a, b
                out.append(['line', a, None, b])
            pending.append(named_end)
        else:
            counts['a'] += 1
            key = f"a{counts['a']}"
            a, m, b = point(c['start']), points(c['through']), point(c['end'])
            ends[key + '.start'], ends[key + '.end'] = a, b
            out.append(['arc', a, m, b])
    for curve in out:
        if isinstance(curve[3], str):
            curve[3] = ends[curve[3]]
    return out


def built_c(part, value):
    """The faces and bounding box of a C-ring, worked out from the recipe's own commands."""
    solids, curves = named(part.design)
    faces, v = [], value
    disc, bore, cut = solids['RingDisc'], solids['RingBore'], solids['Opening']
    ear = chain(curves['EarOutline'], v)
    top = v(disc['base'][1]) + v(disc['diameter']) / 2
    low = min(p[1] for c in ear for p in (c[1], c[3]))
    right = max(v(disc['diameter']) / 2, max(c[1][0] for c in ear))
    faces += [cylinder(v(disc['base'][0]), v(disc['base'][1]), v(disc['diameter']) / 2),
              cylinder(v(bore['base'][0]), v(bore['base'][1]), v(bore['diameter']) / 2)]
    for kind, a, _, b in ear:
        if a[1] < 0 or b[1] < 0:
            size = math.dist(a, b)
            faces.append(plane([(b[1] - a[1]) / size, -(b[0] - a[0]) / size], [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]))
    x0 = v(cut['corner'][0])
    x1, middle = x0 + v(cut['length']), (low - v(bore['diameter']) / 2) / 2
    if x1 > x0:
        faces += [plane([1, 0], [x0, middle]), plane([-1, 0], [x1, middle])]
    if part.design == 'stwn-c-ring':
        for name in ('HoleLeft', 'HoleRight'):
            p = solids[name]
            faces.append(cylinder(v(p['base'][0]), v(p['base'][1]), v(p['diameter']) / 2))
    else:
        slot = chain(curves['SlotOutline'], v)
        for kind, a, m, b in slot:
            if kind == 'arc':
                centre, radius = circle_through(a, m, b)
                faces.append(cylinder(*centre, radius))
            else:
                normal = [0, 1] if b[0] > a[0] else [0, -1]
                normal = [0, -normal[1]]
                for end, side in ((min(a[0], b[0]), x0), (x1, max(a[0], b[0]))):
                    faces.append(plane(normal, [(end + side) / 2, a[1]]))
    return faces, [-right, low, 0], [right, top, v(solids['Ears']['distance'])]


def built_e(part, value):
    solids, curves = named(part.design)
    faces, xs, ys = [], [], []
    outline = chain(curves['Outline'], value)
    for one, two in zip(outline, outline[1:] + outline[:1]):
        assert math.dist(one[3], two[1]) < 1e-9, (part.code, one, two)
    for kind, a, m, b in outline:
        xs += [a[0], b[0]]
        ys += [a[1], b[1]]
        if kind == 'arc':
            centre, radius = circle_through(a, m, b)
            faces.append(cylinder(*centre, radius))
            first, mid, last = (math.atan2(p[1] - centre[1], p[0] - centre[0]) for p in (a, m, b))
            turn = 1 if (mid - first) % math.tau < (last - first) % math.tau else -1
            sweep = turn * ((turn * (last - first)) % math.tau)
            for i in range(361):
                xs.append(centre[0] + radius * math.cos(first + sweep * i / 360))
                ys.append(centre[1] + radius * math.sin(first + sweep * i / 360))
        else:
            size = math.dist(a, b)
            faces.append(plane([(b[1] - a[1]) / size, -(b[0] - a[0]) / size], [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]))
    return faces, [min(xs), min(ys), 0], [max(xs), max(ys), value(solids['Plate']['distance'])]


def built(part, flip_y=False):
    value, _ = reader_of(part)
    faces, lo, hi = (built_e if part.design == 'stwn-e-ring' else built_c)(part, value)
    if flip_y:
        for f in faces:
            if 'cylinder' in f:
                f['cylinder']['origin'][1] *= -1
            else:
                f['plane_normal'][1] *= -1
                f['centroid'][1] *= -1
        lo, hi = [lo[0], -hi[1], lo[2]], [hi[0], -lo[1], hi[2]]
    return {'bodies': [{'closed': True, 'bbox': {'min': lo, 'max': hi}}]}, faces


def failed(part, shape):
    return [r[1] for r in checker.evaluate(part, *shape).rows if r[0] != GAP and not r[0]]


def to_segment(p, a, b):
    t = ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / math.dist(a, b) ** 2
    t = min(1, max(0, t))
    return math.dist(p, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))


class Tables(unittest.TestCase):
    def test_printed_cells_read_from_the_page(self):
        cells = lambda r: tuple(r[k] for k in ('d3', 't', 'b', 'a', 'd0', 'd2'))
        for size, row in {'STWN3': (2.7, .25, .5, 1.7, .7, 2.85), 'STWN4': (3.7, .4, .9, 2.2, .8, 3.8), 'STWN8': (7.4, .8, 1.6, 3, 1, 7.6),
                          'STWS4': (3.6, .25, .7, 1.4, .7, 3.7), 'STWS6': (5.5, .4, .8, 2, .7, 5.7), 'STWS8': (7.1, .65, 1, 2.2, 1, 7.4)}.items():
            self.assertEqual(cells(cat.SMALL[size]), row, size)
        for size, row in {'10': (9.3, 1, 1.8, 3, 1.2, 9.6), '18': (16.5, 1.2, 2.6, 3.8, 1.7, 17), '23': (21.4, 1.2, 2.9, 4.5, 2, 22),
                          '28': (25.9, 1.5, 3.1, 4.6, 2, 26.6), '32': (29.6, 1.5, 3.5, 5, 2.5, 30.3), '80': (74.5, 2.5, 7.4, 8.2, 2.5, 76.5)}.items():
            self.assertEqual(cells(cat.LARGE[size]), row, size)
        for size, row in {'1.2': (1.2, 3, 1, .3), '3': (3, 7, 2.6, .6), '6': (6, 12, 5.2, .8), '9': (9, 18, 7.8, .8)}.items():
            self.assertEqual(tuple(cat.ERING[size][k] for k in ('d', 'D', 'H', 't')), row, size)

    def test_two_line_tolerances(self):
        """The cells tools/table-check cannot read: an upper and a lower limit in one merged cell."""
        spans = {'small.csv': {'d3_tol': {'+0.04/-0.15': 3, '+0.06/-0.2': 3, '0.1': 5}, 'd2_tol': {'0/-0.04': 4, '0/-0.06': 2, '0.06': 5},
                               'm_tol': {'+0.10/0': 11}},
                 'large.csv': {'d2_tol': {'0/-0.09': 1, '0/-0.11': 9, '0/-0.21': 10, '0/-0.25': 6, '0/-0.3': 2}, 'm_tol': {'+0.14/0': 28}},
                 'ering.csv': {'d_tol': {'0/-0.09': 5, '0/-0.12': 3, '0/-0.15': 3}, 'H_tol': {'0/-0.25': 5, '0/-0.30': 3, '0/-0.35': 3},
                               'd2_tol': {'+0.06/0': 5, '+0.075/0': 3, '+0.09/0': 3}, 'm_tol': {'+0.05/0': 4, '+0.1/0': 7}}}
        for name, columns in spans.items():
            for column, cells in columns.items():
                self.assertEqual([r[column] for r in data(name)], [text for text, n in cells.items() for _ in range(n)], (name, column))

    def test_scaled_values_are_the_smallest_result_rounded_down(self):
        drawn = {'gap': 2.80, 'hole_pitch': 11.76, 'ear_w': 21.22, 'slot_w': 13.15}
        got = {(r['key'], r['name']): float(r['value']) for r in data('scaled.csv')}
        down = lambda v: math.floor(v * 10 + 1e-9) / 10
        wanted = {}
        for table, names in ((cat.LARGE, ('gap', 'hole_pitch', 'ear_w')), (cat.SMALL, ('ear_w', 'slot_w'))):
            for key, d in table.items():
                for name in names:
                    wanted[key, name] = down(drawn[name] * min(d['d3'] / 36.44, d['d0'] / 4.205))
        for key, d in cat.ERING.items():
            wanted['NETW' + key, 'pocket_d'] = down(26.99 * min(d['d'] / 19.27, d['D'] / 34.69, d['H'] / 15.04))
        self.assertEqual(got, wanted)
        self.assertEqual({r['status'] for r in data('scaled.csv')}, {'derived'})
        self.assertEqual({r['status'] for r in data('appearance.csv')}, {'approximate'})


class Readers(unittest.TestCase):
    def test_every_offered_code_is_read_alike(self):
        offered = [t + s for t in cat.TYPES for s in cat.listed(t)]
        self.assertEqual(sorted(VALID), sorted(offered))
        self.assertEqual(len(VALID), 89)
        for code in VALID:
            self.assertEqual(rhai_reader.read(GEN, code), (cat.parse(code).design, None), code)

    def test_the_reader_gives_the_row_of_the_type(self):
        readers = rhai_reader.readers(GEN)
        for code in VALID:
            part = cat.parse(code)
            reply = readers[part.design].parse(code)[0]
            self.assertEqual(reply['configuration'], part.row, code)
            self.assertEqual(reply['properties']['material'], part.material, code)
            self.assertEqual(reply['properties']['part_number'], code)
        self.assertNotEqual(cat.parse('STWN6').dims, cat.parse('STWS6').dims)
        self.assertEqual(cat.parse('STWN10').dims, cat.parse('STWS10').dims)

    def test_refusals_say_the_same_and_name_the_near_code(self):
        wanted = {'STWN9': 'did you mean STWN8 or STWN10?', 'STWS9': 'did you mean STWS8 or STWS10?', 'STWN27': 'STWN26 or STWN28?',
                  'STWS3': 'No. 3 is listed for STWN: STWN3.', 'STWN2': 'did you mean STWN3?', 'STWS90': 'did you mean STWS80?',
                  'STWN08': 'did you mean STWN8?', 'STWN20.0': 'did you mean STWN20?', 'NETW10': 'did you mean NETW9?',
                  'NETW1': 'did you mean NETW1.2?', 'NETWS3.5': 'did you mean NETWS3 or NETWS4?', 'NETW2.0': 'did you mean NETW2?',
                  'STWN1.2.': 'No. 1.2. is not listed for STWN', 'NETWX5': 'No. X5 is not listed for NETW',
                  'STWN20A': 'No. 20A is not listed for STWN', 'STWS5.': 'did you mean STWS5?'}
        for code, text in wanted.items():
            with self.assertRaises(ValueError, msg=code) as refused:
                cat.parse(code)
            self.assertIn(text, str(refused.exception), code)
            self.assertEqual(rhai_reader.read(GEN, code), (None, str(refused.exception)), code)

    def test_other_text_is_no_code_for_either_reader(self):
        for code in ('STWN', 'STWN20-1', 'STW10', 'NETW12345', 'RTWN20', 'NETW.', 'STWN..5', 'STWN--20'):
            with self.assertRaises(ValueError, msg=code):
                cat.parse(code)
            self.assertIsNone(rhai_reader.read(GEN, code)[0], code)

    def test_a_separator_and_small_letters_are_read_alike(self):
        for code, meant in (('STWN-20', 'STWN20'), ('stws 6', 'STWS6'), ('NETW/2.5', 'NETW2.5'), ('STWN.5', 'STWN5')):
            part = cat.parse(code)
            self.assertEqual(part.code, meant)
            self.assertEqual(rhai_reader.read(GEN, code), (part.design, None), code)

    def test_every_refused_code_of_codes_txt_is_refused(self):
        for line in code_lines():
            if line.startswith('!'):
                with self.assertRaises(ValueError, msg=line):
                    cat.parse(line[1:])
                self.assertIsNone(rhai_reader.read(GEN, line[1:])[0], line)

    def test_internal_and_external_rings_stay_apart(self):
        inside = ROOT / 'vendors/misumi/rtwn/ring-and-pin'
        for code in ('STWN20', 'STWS6', 'NETW9', 'NETWS2.5'):
            self.assertEqual(registry.find(code).id, ID)
            self.assertIsNone(rhai_reader.read(inside, code)[0], code)
        for code in ('RTWN20', 'NPN2-15'):
            self.assertEqual(registry.find(code).id, 'misumi.rtwn.ring-and-pin')


class Recipes(unittest.TestCase):
    def test_every_code_built_from_the_recipe_passes_the_check(self):
        for code in VALID:
            part = cat.parse(code)
            self.assertEqual(failed(part, built(part)), [], code)

    def test_ears_holes_and_slot_leave_material_everywhere(self):
        for part in [cat.parse(c) for c in VALID if c.startswith('STW')]:
            value, n = reader_of(part)
            solids, curves = named(part.design)
            ear = [c for c in chain(curves['EarOutline'], value) if min(c[1][1], c[3][1]) < 0]
            if part.design == 'stwn-c-ring':
                p = solids['HoleRight']
                x, y = value(p['base'][0]), value(p['base'][1])
                self.assertGreater(x - n['d0'] / 2 - n['gap'] / 2, .25, part.code)
            else:
                centres = [circle_through(*c[1:])[0] for c in chain(curves['SlotOutline'], value) if c[0] == 'arc']
                x, y = max(centres)
                self.assertGreater(x, n['gap'] / 2, part.code)                         # a flat stays between slit and round end
            self.assertGreater(min(to_segment((x, y), c[1], c[3]) for c in ear) - n['d0'] / 2, .2, part.code)
            self.assertGreater(-y - n['d0'] / 2 - n['d3'] / 2, .2, part.code)          # clear of the inner circle
            # the straight ear side ends below the band, so the ear outline and the band make one solid
            radius, side = (n['d3'] + 1.5 * n['b']) / 2, n['ear_w'] / 2
            self.assertGreater(n['d3'] / 2 + .42 * n['a'], math.sqrt(radius ** 2 - side ** 2) - .25 * n['b'], part.code)

    def test_the_printed_letters_drive_their_own_feature(self):
        for code in ('STWN3', 'STWS8', 'STWN10', 'STWS80'):
            part = cat.parse(code)
            box = built(part)[0]['bodies'][0]['bbox']
            d = part.dims
            self.assertAlmostEqual(box['max'][1], d['d3'] / 2 + d['b'], 6, code)       # b opposite the opening
            self.assertAlmostEqual(box['min'][1], -d['d3'] / 2 - d['a'], 6, code)      # a at the opening

    def test_the_relief_pockets_lie_between_the_two_circles(self):
        for part in [cat.parse(c) for c in VALID if c.startswith('NETW')]:
            _, n = reader_of(part)
            self.assertGreaterEqual(n['pocket_d'] - part.dims['d'], .4 - 1e-9, part.code)
            self.assertLess(n['pocket_d'], part.dims['D'] - .8, part.code)


class Checker(unittest.TestCase):
    def test_a_mirrored_part_fails(self):
        for code in ('STWN20', 'STWS6', 'NETW9', 'NETWS1.2'):
            part = cat.parse(code)
            self.assertNotEqual(failed(part, built(part, flip_y=True)), [], code)

    def test_swapped_letters_fail(self):
        for code in ('STWN3', 'STWS6', 'STWN23', 'STWS80', 'NETW1.2', 'NETWS9'):
            part = cat.parse(code)
            shape = built(part)
            letters = ('d', 'D', 'H', 't') if code.startswith('NETW') else ('d3', 't', 'b', 'a', 'd0', 'd2')
            for i, one in enumerate(letters):
                for two in letters[i + 1:]:
                    dims = dict(part.dims)
                    if dims[one] == dims[two]:
                        continue
                    dims[one], dims[two] = dims[two], dims[one]
                    self.assertNotEqual(failed(dataclasses.replace(part, dims=dims), shape), [], (code, one, two))

    def test_the_other_type_of_a_small_ring_fails(self):
        for size in ('4', '5', '6', '7', '8'):
            self.assertNotEqual(failed(cat.parse('STWN' + size), built(cat.parse('STWS' + size))), [], size)

    def test_a_ring_as_wide_as_its_groove_fails(self):
        part = cat.parse('STWN20')
        narrow = dataclasses.replace(part, dims=dict(part.dims, d2=part.dims['d3'] - .1))
        self.assertIn('free inner diameter is under the groove diameter d2', failed(narrow, built(part)))

    def test_a_closed_ring_fails(self):
        name = 'ring open at -Y: a jaw face left and one right of the opening, facing each other'
        for code in ('STWN20', 'STWN5'):
            part = cat.parse(code)
            box, faces = built(part)
            closed = [f for f in faces if not ('plane_normal' in f and abs(f['plane_normal'][0]) > .999 and abs(f['centroid'][0]) < 1)]
            self.assertEqual(failed(part, (box, closed)), [name], code)

    def test_a_slot_in_place_of_two_holes_fails(self):
        part = cat.parse('STWN20')
        box, faces = built(part)
        y = -part.dims['d3'] / 2 - part.dims['a'] / 2
        slot = [plane([0, s], [1, y - s]) for s in (1, -1)]
        self.assertEqual(failed(part, (box, faces + slot)), ['two round holes, no slot'])

    def test_scaled_and_unsized_features_are_never_passed(self):
        for code in ('STWN20', 'STWN5', 'NETW5'):
            part = cat.parse(code)
            gaps = ' '.join(r[1] for r in checker.evaluate(part, *built(part)).rows if r[0] == GAP)
            for word in {'STWN20': ('opening', 'spacing', 'ears'), 'STWN5': ('slot', 'opening', 'ears'), 'NETW5': ('pockets', 'jaw')}[code]:
                self.assertIn(word, gaps, code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in generator.module('tables').tables(design).items():
                with (GEN / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, (design, name))

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN / 'parametric' / design), [], design)
            names = [c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            self.assertTrue(design.startswith('stwn-'))


if __name__ == '__main__':
    unittest.main()
