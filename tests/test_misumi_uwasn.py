"""MISUMI round bar handles: the printed values, the check against the recipe's own geometry, the two code readers."""
import copy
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

ID = 'misumi.uwasn.round-bar-handle'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGNS = ('rubber-handle', 'tab-handle', 'pedestal-handle', 'oval-handle')
READERS = rhai_reader.readers(GEN.dir)

# 2019 US pp.3240-3241, typed from the page.
UGFN = {40: (50,), 53: (63,), 70: (80,)}                                                                  # L: L1
UWASN = {110: (130, 80), 120: (140, 90), 125: (145, 95), 160: (180, 130), 200: (220, 170), 250: (270, 220)}   # L: L1, L2
UWANG = {80: (104, 118), 100: (124, 138), 110: (134, 148), 120: (144, 158), 125: (149, 163), 160: (184, 198),
         200: (224, 238), 250: (274, 288)}                                                                # L: P, L1
USAST = {110: (130, 78), 120: (140, 88), 125: (145, 93), 160: (180, 128), 200: (220, 168), 250: (270, 218)}   # L: L1, L2
TYPES = {'USAST': USAST, 'USASTS': USAST, 'UGFN': UGFN, 'UWASN': UWASN, 'UWASNB': UWASN, 'UWANSS': UWASN, 'UWANG': UWANG, 'UWANSG': UWANG}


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


def circle(center, radius, axis):
    """An edge as model.edges gives it: a half circle around X, a full circle (start and end, the opposite point) around Z."""
    cx, cy, cz = center
    if axis == 0:
        return {'start': [cx, cy, cz + radius], 'mid': [cx, cy + radius, cz], 'end': [cx, cy, cz - radius]}
    start = [cx + radius, cy, cz]
    return {'start': start, 'mid': [cx - radius, cy, cz], 'end': start}


def section(center, u, v, hu, hv, r):
    """The edges of a rounded rectangle section, as model.edges gives them: half sizes hu along axis u and hv along axis v."""
    def at(a, b):
        point = list(center)
        point[u] += a
        point[v] += b
        return point
    c = r * (1 - math.sqrt(0.5))
    out = []
    for s in (-1, 1):
        for start, end in ((at(s * hu, -hv + r), at(s * hu, hv - r)), (at(-hu + r, s * hv), at(hu - r, s * hv))):
            out.append({'start': start, 'mid': [(a + b) / 2 for a, b in zip(start, end)], 'end': end})
        for t in (-1, 1):
            out.append({'start': at(s * hu, t * (hv - r)), 'mid': at(s * (hu - c), t * (hv - c)), 'end': at(s * (hu - r), t * hv)})
    return out


def built(code, change=None):
    """(measurement, edges by body, threads) of what the recipe's commands draw with the row the reader picks for `code`."""
    design, _ = rhai_reader.read(GEN.dir, code)
    reply = READERS[design].parse(code)[0]
    commands = recipe(design)
    row = next(c['params'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    given = {k.removeprefix('param:'): v for k, v in row['values'].items()}
    values, points, extrudes, holes, curves, profile, path, count, swept = {}, {}, [], [], {}, [], [], {}, []

    def at(e):
        if isinstance(e, list):
            return [at(v) for v in e]
        if not isinstance(e, str):
            return float(e)
        if re.fullmatch(r'\w+\.(start|end)', e):
            return points[e]
        return eval(e.removesuffix(' deg'), {'__builtins__': {}, 'sqrt': math.sqrt}, values)
    for c in commands:
        p = c['params']
        if c['command'] == 'parameters.add' and p['unit'] == 'mm':
            name = p['name']
            values[name] = change[name] if change and name in change else float(at(given.get(name, p['expression'])))
        elif c['command'] == 'sketch.create':
            profile, curves, count = [], {}, {'l': 0, 'a': 0}
            up = -1 if p['plane'] == 'XZ' else 1        # SolidCraft's XZ sketch: u = +X, v = -Z (docs/drawing-geometry.md)
        elif c['command'] in ('sketch.line', 'sketch.arc.three_point'):
            if c['command'] == 'sketch.line':
                kind, shape = 'l', [at(v) for v in p['points']]
            else:
                kind, shape = 'a', [at(p[k]) for k in ('start', 'through', 'end')]
            count[kind] += 1                                        # SolidCraft numbers lines and arcs per sketch
            ident = f'{kind}{count[kind]}'
            points[ident + '.start'], points[ident + '.end'] = shape[0], shape[-1]
            shape = [[q[0], up * q[1]] for q in shape]      # references above stay in sketch coordinates
            curves[ident] = shape
            if ident == 'l3' and not path:
                path += [curves[n] for n in ('l1', 'a1', 'l2', 'a2', 'l3')]
            profile += shape
        elif c['command'] == 'solid.sweep':
            swept = profile
        elif c['command'] == 'solid.extrude':
            extrudes.append((p, profile, at(p['distance'])))
        elif c['command'] == 'solid.hole':
            holes.append(p)
    r = values.get('bar_d', 0) / 2
    xs, zs = [q[0] for s in path for q in s], [q[1] for s in path for q in s]
    boxes = {'Handle': [[min(xs) - r, -r, min(zs)], [max(xs) + r, r, max(zs) + r]]}
    edges = {'Handle': [circle((path[0][0][0], 0, path[0][0][1]), r, 2), circle((path[4][-1][0], 0, path[4][-1][1]), r, 2),
                        circle((path[2][0][0], 0, path[2][0][1]), r, 0), circle((path[2][-1][0], 0, path[2][-1][1]), r, 0)]}
    if swept:                                               # the oval grip: the section carried along the path
        t = max(q[0] for q in swept) - min(q[0] for q in swept)
        w = max(q[1] for q in swept) - min(q[1] for q in swept)
        corner = values['sec_r']
        boxes = {'Handle': [[min(xs) - t / 2, -w / 2, min(zs)], [max(xs) + t / 2, w / 2, max(zs) + t / 2]]}
        edges = {'Handle': []}
        for leg in (path[0], path[4]):
            x = leg[0][0]
            for z in (values['tab_t'], max(leg[0][1], leg[-1][1])):
                edges['Handle'] += section((x, 0, z), 0, 1, t / 2, w / 2, corner)
        for x, z in (path[2][0], path[2][-1]):
            edges['Handle'] += section((x, 0, z), 2, 1, t / 2, w / 2, corner)
    for p, shape, depth in extrudes:
        lo = [min(q[0] for q in shape), min(q[1] for q in shape), 0]
        hi = [max(q[0] for q in shape), max(q[1] for q in shape), depth]
        if p['operation'] == 'join':
            box = boxes[p['targets'][0]]
            boxes[p['targets'][0]] = [[min(a, b) for a, b in zip(box[0], lo)], [max(a, b) for a, b in zip(box[1], hi)]]
        else:
            boxes[p['body_name']] = [lo, hi]
            edges[p['body_name']] = []
    threads = []
    for p in holes:
        x, y, z = (at(v) for v in p['position'])
        body, down = p['targets'][0], p['direction'][2]
        if 'thread' in p:
            threads.append({'designation': p['thread'], 'axis': [0, 0, down], 'axis_point': [x, y, z], 'start': 0, 'end': at(p['depth'])})
            edges[body].append(circle((x, y, z), 2, 2))
            continue
        radius = at(p['diameter']) / 2
        edges[body].append(circle((x, y, z + down * values['tab_t' if 'tab_t' in values else 'ped_t']), radius, 2))
        if p.get('type') == 'countersink':
            mouth = at(p['cs_diameter']) / 2
            edges[body] += [circle((x, y, z), mouth, 2), circle((x, y, z + down * (mouth - radius)), radius, 2)]
        else:
            edges[body].append(circle((x, y, z), radius, 2))
    measurement = {'bodies': [{'name': n, 'closed': True, 'bbox': {'min': lo, 'max': hi}} for n, (lo, hi) in boxes.items()]}
    return measurement, edges, threads


def failed(code, shape=None, part=None):
    measurement, edges, threads = shape or built(code)
    return {r[1] for r in checker.evaluate(part or GEN.parse(code), measurement, edges, threads).rows if not r[0]}


def upside_down(shape, height):
    measurement, edges, threads = copy.deepcopy(shape)
    for body in measurement['bodies']:
        lo, hi = body['bbox']['min'][2], body['bbox']['max'][2]
        body['bbox']['min'][2], body['bbox']['max'][2] = height - hi, height - lo
    for found in edges.values():
        for edge in found:
            for key in ('start', 'mid', 'end'):
                edge[key] = [edge[key][0], edge[key][1], height - edge[key][2]]
    for thread in threads:
        thread['axis'] = [0, 0, -thread['axis'][2]]
        thread['axis_point'] = [*thread['axis_point'][:2], height - thread['axis_point'][2]]
    return measurement, edges, threads


class Printed(unittest.TestCase):
    def test_tables(self):
        self.assertEqual({int(k): (r['L1'],) for k, r in cat.SIZES['ugfn'].items()}, UGFN)
        self.assertEqual({int(k): (r['L1'], r['L2']) for k, r in cat.SIZES['uwasn'].items()}, UWASN)
        self.assertEqual({int(k): (r['P'], r['L1']) for k, r in cat.SIZES['uwang'].items()}, UWANG)

    def test_oval_table(self):
        self.assertEqual({int(k): (r['L1'], r['L2']) for k, r in cat.SIZES['usast'].items()}, USAST)
        self.assertEqual({(v[0] - L, L - v[1]) for L, v in USAST.items()}, {(20, 32)})

    def test_oval_section_stays_inside_the_printed_size(self):
        measurement, edges, _ = built('USAST160')
        ys = [p[1] for e in edges['Handle'] for p in (e['start'], e['mid'], e['end']) if abs(p[1]) < 7]
        self.assertEqual(max(abs(y) for y in ys), 6)
        self.assertLessEqual(cat.SCALED['usast_section_r'], 4)

    def test_columns_agree_with_the_drawings(self):
        self.assertEqual({v[0] - L for L, v in UGFN.items()}, {10})                              # L1 = L + the bar
        self.assertEqual({(v[0] - L, L - v[1]) for L, v in UWASN.items()}, {(20, 30)})           # 10 beyond each hole
        self.assertEqual({(v[0] - L, v[1] - L) for L, v in UWANG.items()}, {(24, 38)})           # 12 to the mounting hole

    def test_scaled_bend_radius(self):
        # (drawn length in pt, printed mm at the smallest size) of every dimension of each figure
        drawn = {'ugfn': (14.03, [(10.21, 10), (35.71, 32), (25.51, 22), (8.8, 10), (57.4, 40), (67.61, 50)]),
                 'uwasn': (9.25, [(6.17, 10), (16.65, 37), (5.3, 4), (9.85, 17), (6.08, 10), (98.65, 110), (110.97, 130), (80.14, 80)]),
                 'uwang': (10.43, [(7.18, 10), (25.94, 37), (9.1, 13), (3.38, 5), (19.55, 28), (55.39, 80), (82.1, 118)])}
        smallest = {family: min(radius / pt * mm for pt, mm in lengths) for family, (radius, lengths) in drawn.items()}
        self.assertEqual(GEN.parse('USAST110').bend, 7)                                          # R11 less half of 8
        for family, value in smallest.items():
            self.assertEqual(cat.SCALED[family + '_bend'], math.floor(value * 10) / 10, family)


class Shape(unittest.TestCase):
    def test_every_code_of_codes_txt_passes(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code), set())

    def test_the_straight_grip_exists(self):
        for line in GEN.codes():
            if line.valid:
                part = GEN.parse(line.code)
                leg = {'uwasn': (part.span - 10) / 2, 'usast': (part.span - 8) / 2}.get(part.family, part.length / 2)
                self.assertGreater(leg, part.bend + 1, line.code)

    def test_mirror_image_fails(self):
        for code, height in (('UGFN70', 32), ('UWASN110', 51), ('UWANG80', 42), ('USAST110', 44)):
            self.assertTrue(failed(code, upside_down(built(code), height)), code)

    def test_countersink_sides(self):
        measurement, edges, threads = built('UWANG100')
        for name in ('PedestalLeft', 'PedestalRight'):
            for edge in edges[name]:
                for key in ('start', 'mid', 'end'):
                    edge[key] = [edge[key][0], edge[key][1], 5 - edge[key][2]]
        self.assertLessEqual({'left pedestal screw countersink, underside', 'right pedestal mounting countersink, top'},
                             failed('UWANG100', (measurement, edges, threads)))

    def test_swapped_letters_fail(self):
        for code, first, second, name in [('UGFN70', 'length', 'overall', 'handle from X'), ('UWASN110', 'overall', 'span', 'handle from X'),
                                          ('UWASN110', 'length', 'span', 'left tab hole, underside'),
                                          ('UWANG80', 'pitch', 'overall', 'left pedestal from X'),
                                          ('USAST110', 'overall', 'span', 'handle from X'),
                                          ('USAST110', 'length', 'span', 'left leg section under the bend from X'),
                                          ('USAST110', 'length', 'overall', 'left tab hole, underside'),
                                          ('UWANG80', 'length', 'pitch', 'left pedestal screw hole, top')]:
            part = GEN.parse(code)
            a, b = getattr(part, first), getattr(part, second)
            setattr(part, first, b)
            setattr(part, second, a)
            self.assertIn(name, failed(code, part=part), f'{code} {first} <-> {second}')

    def test_wrong_recipe_values_fail(self):
        for code, name, value, row in [
                ('UGFN53', 'height', 30, 'handle to Z'), ('UGFN53', 'depth', 8, 'left thread depth'),
                ('UGFN53', 'bar_d', 12, 'left leg of the bar stands on z = 0'),
                ('UWASN120', 'clear', 32, 'handle to Z'), ('UWASN120', 'tab_w', 16, 'handle from Y'),
                ('UWASN120', 'hole_d', 5, 'right tab hole, underside'), ('UWASN120', 'tab_t', 5, 'right tab hole, top of the tab'),
                ('UWANG80', 'height', 32, 'handle to Z'), ('UWANG80', 'ped_l', 24, 'left pedestal to X'),
                ('UWANG80', 'sink_d', 9, 'left pedestal mounting countersink, top'), ('UWANG80', 'depth', 10, 'right thread depth'),
                ('USAST120', 'sec_t', 10, 'left leg section under the bend from X'), ('USAST120', 'sec_w', 10, 'right leg section under the bend to Y'),
                ('USASTS120', 'outer_r', 14, 'left grip section past the bend from Z'), ('USAST120', 'clear', 30, 'handle to Z'),
                ('USAST120', 'tab_w', 16, 'handle from Y'), ('USAST120', 'hole_d', 5, 'right tab hole, underside'),
                ('USAST120', 'tab_t', 5, 'right tab hole, top of the tab')]:
            self.assertIn(row, failed(code, built(code, {name: float(value)})), f'{code} {name}={value}')

    def test_arc_and_circle_reading(self):
        found = checker.circles([{'start': [6, 0, 3], 'mid': [1, 0, 8], 'end': [-4, 0, 3]},
                                 {'start': [2, 0, 0], 'mid': [-2, 0, 0], 'end': [2, 0, 0]}])
        self.assertTrue(checker.has(found, 1, 3, 5, axis=1))
        self.assertFalse(checker.has(found, 1, 3, 5))
        self.assertTrue(checker.has(found, 0, 0, 2))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_offered_code(self):
        for typ, sizes in TYPES.items():
            for L in sizes:
                self.assertEqual(self.same(f'{typ}{L}'), (f'{typ}{L}', None))

    def test_codes_txt_states_the_reasons(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 7)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(3240)
        for _ in range(1500):
            code = (rng.choice([*TYPES, 'ugfn', 'UWAS', 'UWANGS']) + rng.choice(['', '', '', '-', ' ', '_', '.', '/', '--'])
                    + rng.choice(['', '', '', 'S', 'SS', 'B', 'S-']) + rng.choice(['40', '070', '80', '110', '250', '1000', '7', ''])
                    + rng.choice(['', '', '', '-B', '.5']))
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('UGFN70', 'UWANSS250', 'UWANSG200'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [])


if __name__ == '__main__':
    unittest.main()
