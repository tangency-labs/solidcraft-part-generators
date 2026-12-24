"""MISUMI clamp plates, shims and swivel pad screws: the printed values, the scaled values, the check, the recipes and the code readers."""
import csv
import itertools
import json
import math
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.pcwn.clamp-plate'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = tuple(cat.FAMILIES)
VALID = [line.code for line in GEN.codes() if line.valid]
ONE = {'pcwn-clamp-plate': 'PCWN25-20-75', 'pcwn-shim': 'CPWC19-2-75', 'pcwn-ball-screw': 'SGBSN10-63', 'pcwn-thrust-screw': 'SGTS10-60',
       'pcwn-wide-thrust-screw': 'SGTPP10-60', 'pcwn-stainless-screw': 'SGKS8-50', 'pcwn-rubber-screw': 'SGKG12-100', 'pcwn-flanged-screw': 'SGKA12-100'}
SCALED = {'neck_d', 'neck_x', 'thread_x', 'slot_w', 'slot_h', 'socket_h', 'collar_x', 'cone_l', 'cone_d', 'boss_d', 'boss_l', 'dome_h', 'bore_h', 'cap_h'}
NOT_PRINTED = {'pcwn-stainless-screw': {'socket_h', 'cone_d'}, 'pcwn-flanged-screw': {'socket_h', 'cone_d'}}     # there neck, boss and L3 are printed


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


RECIPES = {d: recipe(d) for d in DESIGNS}


# ---- a small stand-in for SolidCraft: it follows the recipe and answers inspect.measure, model.faces, model.edges and model.threads

def number(value, names):
    return float(value) if not isinstance(value, str) else float(eval(value, {'__builtins__': {}, 'sqrt': math.sqrt}, names))


def values_of(design, row, given):
    texts = {c['params']['name']: c['params']['expression'] for c in RECIPES[design] if c['command'] == 'parameters.add'}
    cells = next(c['params']['values'] for c in RECIPES[design] if c['command'] == 'config.row' and c['params']['name'] == row)
    texts.update({k.removeprefix('param:'): v for k, v in cells.items()})
    texts.update({k: str(v) for k, v in given.items()})
    names = {}
    for name, text in texts.items():
        try:
            names[name] = number(text, names)
        except (NameError, SyntaxError):
            names[name] = text
    return names


def suppressed(design, names):
    out = set()
    for command in RECIPES[design]:
        for rule in command['params'].get('rules', []) if command['command'] == 'config.rule' else []:
            condition, turn = rule['condition'], False
            if condition['type'] == 'not':
                condition, turn = condition['condition'], True
            if (names[condition['parameter']] == number(condition['expression'], names)) != turn and rule['effect']['value']:
                out.add(rule['effect']['feature'])
    return out


def circle(a, b, c):
    """Center and radius of the circle through three points."""
    d = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    s = [p[0] ** 2 + p[1] ** 2 for p in (a, b, c)]
    x = (s[0] * (b[1] - c[1]) + s[1] * (c[1] - a[1]) + s[2] * (a[1] - b[1])) / d
    y = (s[0] * (c[0] - b[0]) + s[1] * (a[0] - c[0]) + s[2] * (b[0] - a[0])) / d
    return (x, y), math.dist((x, y), a)


class Body:
    def __init__(self, low, high):
        self.low, self.high, self.faces, self.edges, self.profile = list(low), list(high), [], [], []

    def plane(self, normal, center):
        self.faces.append({'surface_type': 'plane', 'plane_normal': list(normal), 'centroid': list(center)})

    def wall(self, radius, axis, origin):
        self.faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'axis': list(axis), 'origin': list(origin)}})

    def ring(self, center, radius, axis, parts=1):
        """A circle around `axis`; `parts` = 2 when a slot cuts it in two arcs."""
        u, v = [i for i in range(3) if i != axis]

        def at(turn):
            point = list(center)
            point[u] += radius * math.cos(turn)
            point[v] += radius * math.sin(turn)
            return point
        spans = [(0, 2 * math.pi)] if parts == 1 else [(.2, math.pi - .2), (math.pi + .2, 2 * math.pi - .2)]
        self.edges += [{'start': at(a), 'mid': at((a + b) / 2), 'end': at(b)} for a, b in spans]


def crossing(one, two):
    """Whether two sides of an outline (arcs by their chords) cross or touch."""
    def turn(p, q, r):
        value = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(value) < 1e-9 else math.copysign(1, value)

    def on(p, q, r):
        return turn(p, q, r) == 0 and all(min(p[i], q[i]) - 1e-9 <= r[i] <= max(p[i], q[i]) + 1e-9 for i in (0, 1))
    (a, b), (c, d) = one[:2], two[:2]
    return (turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0) or on(a, b, c) or on(a, b, d) or on(c, d, a) or on(c, d, b)


def segments(items, names):
    """The closed outline: (start, end, (center, radius) or None), counterclockwise."""
    out = []
    for command, params in items:
        if command == 'sketch.line':
            points = [tuple(number(v, names) for v in p) for p in params['points']]
            out += [(a, b, None) for a, b in zip(points, points[1:] + points[:1] * bool(params.get('closed')))]
        else:
            a, m, b = (tuple(number(v, names) for v in params[k]) for k in ('start', 'through', 'end'))
            out.append((a, b, circle(a, m, b)))
    chain = [out.pop(0)]
    while out:                                             # the lines and arcs must join into one closed outline
        end = chain[-1][1]
        i, turn = next((i, math.dist(s[1], end) < 1e-9) for i, s in enumerate(out) if min(math.dist(s[0], end), math.dist(s[1], end)) < 1e-9)
        a, b, arc = out.pop(i)
        chain.append((b, a, arc) if turn else (a, b, arc))
    assert math.dist(chain[-1][1], chain[0][0]) < 1e-9, 'open outline'
    for i, j in itertools.combinations(range(len(chain)), 2):
        if j - i not in (1, len(chain) - 1) and crossing(chain[i], chain[j]):
            raise ValueError('the outline crosses itself')          # SolidCraft makes no solid from it
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b, _ in chain)
    return chain if area > 0 else [(b, a, arc) for a, b, arc in reversed(chain)]


def revolve(outline):
    points = [p for a, _, _ in outline for p in [a]]
    reach = max(r for _, r in points)
    body = Body([min(x for x, _ in points), -reach, -reach], [max(x for x, _ in points), reach, reach])
    body.profile = outline
    for a, b, arc in outline:
        if a[1] > 0:
            body.ring([a[0], 0, 0], a[1], 0)
        if arc is None and a[0] == b[0]:
            body.plane([1 if b[1] > a[1] else -1, 0, 0], [a[0], 0, 0])
        elif arc is None and a[1] == b[1] and a[1] > 0:
            body.wall(a[1], [1, 0, 0], [a[0], 0, 0])
    return body


def extrude(outline, height):
    points = [a for a, _, _ in outline]
    body = Body([min(p[0] for p in points), min(p[1] for p in points), 0], [max(p[0] for p in points), max(p[1] for p in points), height])
    for a, b, arc in outline:
        if arc:
            body.wall(arc[1], [0, 0, 1], [*arc[0], 0])
        else:
            size = math.dist(a, b)
            body.plane([(b[1] - a[1]) / size, (a[0] - b[0]) / size, 0], [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, height / 2])
    body.plane([0, 0, 1], [1, 1, height])
    body.plane([0, 0, -1], [1, 1, 0])
    return body


def cut_prism(body, outline, start, depth):
    """A slot or socket cut into the tool end."""
    slot = len(outline) == 4
    for a, b, _ in outline:
        size = math.dist(a, b)
        middle = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
        if not slot or abs(a[0] - b[0]) < 1e-9:            # the short sides of the slot's outline lie outside the screw
            body.plane([0, (a[1] - b[1]) / size, (b[0] - a[0]) / size], [start + depth / 2, *middle])
    body.plane([1, 0, 0], [start, 0, 0])
    if slot:
        end = body.high[0]
        body.edges = [e for e in body.edges if abs(e['start'][0] - end) > 1e-9]
        for x in (start, end):
            body.ring([x, 0, 0], body.high[1], 0, 2)


def cut_cylinder(body, base, axis, radius, height):
    k = 'XYZ'.index(axis)
    low, high = max(base[k], body.low[k]), min(base[k] + height, body.high[k])
    body.wall(radius, [float(i == k) for i in range(3)], base)
    if axis == 'X':                                        # the flange of SGKA: the hole ends where the flange does
        high = min(x for x in (e['start'][0] for e in body.edges) if x > low + 1e-9)
    for level in (low, high):
        center = list(base)
        center[k] = level
        body.ring(center, radius, k)
        if low > body.low[k] + 1e-9 and level == low:
            body.plane([float(i == k) for i in range(3)], center)


def fillet(body, points, radius, first):
    """`points` were picked on the default size `first` = (length, width, height)."""
    for x, y, z in points:
        assert z == first[2], 'not on the work face'
        side = [abs(x) < 1e-9, abs(x - first[0]) < 1e-9, abs(y) < 1e-9, abs(y - first[1]) < 1e-9]
        assert sum(side) == 1, 'not on one edge'
        across, far = (0, side[1]) if side[0] or side[1] else (1, side[3])
        origin = [body.high[0] / 2, body.high[1] / 2, body.high[2] - radius]
        origin[across] = body.high[across] - radius if far else body.low[across] + radius
        body.wall(radius, [float(i == 1 - across) for i in range(3)], origin)


def build(design, names):
    off, bodies, threads, items = suppressed(design, names), {}, [], []
    defaults = values_of(design, next(c['params']['row'] for c in RECIPES[design] if c['command'] == 'config.activate'), {})
    for command in RECIPES[design]:
        kind, p = command['command'], command['params']
        if kind == 'sketch.create':
            sketch, items = p, []
        elif kind in ('sketch.line', 'sketch.arc.three_point'):
            items.append((kind, p))
        elif p.get('name') in off:
            continue
        elif kind == 'solid.revolve':
            bodies[p['body_name']] = revolve(segments(items, names))
        elif kind == 'solid.extrude' and p['operation'] == 'new':
            bodies[p['body_name']] = extrude(segments(items, names), number(p['distance'], names))
        elif kind == 'solid.extrude':
            cut_prism(bodies[p['targets'][0]], segments(items, names), number(sketch['offset'], names), number(p['distance'], names))
        elif kind == 'solid.box':
            size = [number(p[k], names) for k in ('length', 'width', 'height')]
            bodies[p['body_name']] = body = Body([0, 0, 0], size)
            first = [number(p[k], defaults) for k in ('length', 'width', 'height')]
            for axis in range(3):
                for far in (0, 1):
                    center = [s / 2 for s in size]
                    center[axis] = far * size[axis]
                    body.plane([(2 * far - 1) * float(i == axis) for i in range(3)], center)
        elif kind == 'solid.fillet':
            fillet(body, p['edges'], number(p['radius'], names), first)
        elif kind == 'solid.cylinder':
            cut_cylinder(bodies[p['targets'][0]], [number(v, names) for v in p['base']], p['axis'], number(p['diameter'], names) / 2, number(p['height'], names))
        elif kind == 'solid.thread':
            screw = bodies[p['faces'][0]['body']]          # `from` lies beyond the tool end: the thread starts there
            assert p['from'][0] > 500
            threads.append({'designation': names[p['designation']], 'axis': [-1, 0, 0], 'axis_point': [screw.high[0], 0, 0], 'start': 0,
                            'end': number(p['length'], names)})
    return bodies, threads


def made(code, **changes):
    reply = READERS[GEN.parse(code).design].parse(code)[0]
    given = dict(reply['parameters'])
    names = values_of(GEN.parse(code).design, reply['configuration'], given)
    if changes:
        given.update({k: v(names[k]) if callable(v) else v for k, v in changes.items()})
        names = values_of(GEN.parse(code).design, reply['configuration'], given)
    return build(GEN.parse(code).design, names)


def flip(built, axis):
    """The mirror image: the whole part turned end for end along one axis."""
    bodies, threads = built
    reach = max(b.high[axis] for b in bodies.values())

    def point(p):
        return [reach - v if i == axis else v for i, v in enumerate(p)]

    def way(p):
        return [-v if i == axis else v for i, v in enumerate(p)]
    for body in bodies.values():
        low, high = point(body.low), point(body.high)
        body.low[axis], body.high[axis] = high[axis], low[axis]
        body.edges = [{k: point(v) for k, v in e.items()} for e in body.edges]
        for face in body.faces:
            if 'cylinder' in face:
                face['cylinder'].update(origin=point(face['cylinder']['origin']), axis=way(face['cylinder']['axis']))
            else:
                face.update(plane_normal=way(face['plane_normal']), centroid=point(face['centroid']))
    for thread in threads:
        thread.update(axis=way(thread['axis']), axis_point=point(thread['axis_point']))
    return bodies, threads


def verdict(code, built):
    """{row name: passed} of the check; gap rows are listed apart."""
    bodies, threads = built
    measurement = {'bodies': [{'name': n, 'closed': True, 'bbox': {'min': b.low, 'max': b.high}} for n, b in bodies.items()]}
    names = [b['name'] for b in checker.order(measurement['bodies'])]
    rows = checker.evaluate(GEN.parse(code), measurement, [bodies[n].faces for n in names], [bodies[n].edges for n in names], threads).rows
    return {r[1]: r[0] is not False for r in rows}, {r[1] for r in rows if r[0] == checker.GAP}


def failed(code, built):
    return {name for name, passed in verdict(code, built)[0].items() if not passed}


def radius_at(outline, x, inside=False):
    """Outer radius of a revolved outline at x, or the bore radius of a pad."""
    hits = []
    for a, b, arc in outline:
        low, high = sorted((a[0], b[0]))
        if low - 1e-12 <= x <= high + 1e-12 and low != high:
            if arc is None:
                hits.append(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))
            else:
                hits.append(arc[0][1] + math.sqrt(max(0, arc[1] ** 2 - (x - arc[0][0]) ** 2)))
    return (min if inside else max)(hits, default=0)


# ---- 2019 US pp.1720 and 1721, typed from the page

PLATES = {'12': (7, 6, 4.5, 8, 5), '15': (9, 7.5, 6.6, 11, 7), '16': (9, 8, 6.6, 11, 7), '19': (11, 9.5, 9, 14, 9), '25': (13, 12.5, 11, 18, 11),
          '30': (13, 15, 11, 18, 11), '40': (13, 20, 11, 18, 11), '50': (13, 25, 11, 18, 11)}
SHIMS = {'12': (5, 7, 6), '15': (7, 9, 7.5), '16': (7, 9, 8), '19': (10, 11, 9.5), '25': (12, 13, 12.5), '30': (12, 13, 15), '40': (12, 13, 20),
         '50': (12, 13, 25)}
LENGTHS = {'pcwn-ball-screw': {'8': '40|50|63', '10': '50|63|80', '12': '63|80|100'},
           'pcwn-thrust-screw': {'6': '30|40|50', '8': '40|50|60', '10': '50|60|80', '12': '60|70|80|100', '16': '70|80|100|125', '20': '90|100|125|150'},
           'pcwn-stainless-screw': {'4': '30', '6': '30|50', '8': '30|50|80', '10': '50|80'},
           'pcwn-rubber-screw': {'4': '30', '6': '30|40|50', '8': '40|50|60', '10': '50|80', '12': '100', '16': '125'},
           'pcwn-flanged-screw': {'4': '30', '6': '30|40|50', '8': '40|50|60', '10': '50|80', '12': '100', '16': '125'}}
MASS = {'SGBS': {'8': (12, 15, 19), '10': (22, 29, 37), '12': (41, 53, 68)},
        'SGTS': {'6': (9, 10, 12), '8': (21, 24, 26), '10': (42, 49, 54), '12': (72, 88, 98, 154), '16': (144, 159, 259, 300), '20': (274, 305, 355, 397)},
        'SGTP': {'8': (25, 28, 30), '10': (48, 55, 60), '12': (76, 92, 102, 158), '16': (160, 175, 275, 316)},
        'SGTPP': {'8': (26, 29, 31), '10': (50, 57, 62), '12': (79, 95, 105, 161), '16': (162, 177, 277, 318)}}
MASS['SGBSN'] = MASS['SGBS']


class Printed(unittest.TestCase):
    """The screw set letters are compared with the page by tools/table-check; the cells it cannot read are pinned here."""

    def test_plate_and_shim_tables(self):
        for design, table, letters in (('pcwn-clamp-plate', PLATES, ('X', 'Y', 'd', 'd1', 'h')), ('pcwn-shim', SHIMS, ('D', 'b', 'e'))):
            self.assertEqual({k: tuple(float(r[c]) for c in letters) for k, r in cat.SIZES[design].items()}, table)
            self.assertEqual({k: r['lengths'] for k, r in cat.SIZES[design].items()},
                             {k: '30|50|75|100' if int(k) <= 16 else '50|75|100' for k in table})
        self.assertEqual(cat.thicknesses('PCWN'), ['12', '15', '20'])
        self.assertEqual({k: r['material'].split()[0] for k, r in cat.THICKNESS.items()},
                         {'0.1': '304', '0.2': '304', '0.5': 'low', '1': 'low', '2': 'low', '4': 'low'})

    def test_lengths_of_the_sets(self):
        for design, table in LENGTHS.items():
            self.assertEqual({k: r['lengths'] for k, r in cat.SIZES[design].items()}, table)

    def test_masses(self):
        want = {f'{t}{m}-{length}': str(grams) for t, table in MASS.items() for m, row in table.items()
                for length, grams in zip(cat.lengths(t, m), row, strict=True)}
        self.assertEqual({k: r['mass_g'] for k, r in cat.MASSES.items()}, want)

    def test_labels_of_the_drawings(self):
        self.assertEqual({k: float(v) for k, v in cat.DRAWING.items() if k != 'plate_T'},
                         {'A_upper': -.1, 'A_lower': -.3, 'L_upper': -.1, 'L_lower': -.3, 'T_upper': .05, 'T_lower': -.05, 'round_max': 1, 'round': 1,
                          'cap_floor': 1.5, 'flange_t': 3, 'neck_l': 2, 'cone_angle': 120})

    def test_the_number_of_codes_the_readme_states(self):
        counts = {t: sum(len(cat.lengths(t, s)) for s in k['sizes'].split('|')) * max(1, len(cat.thicknesses(t))) for t, k in cat.TYPES.items()}
        self.assertEqual(counts, {'PCWN': 81, 'PCW': 81, 'PCWJ': 81, 'CPWC': 162, 'SGBS': 9, 'SGBSN': 9, 'SGTS': 21, 'SGTP': 14, 'SGTPP': 14,
                                  'SGKS': 8, 'SGKG': 11, 'SGKA': 11})
        self.assertEqual(sum(counts.values()), 502)
        self.assertIn('502 codes', (GEN.dir / 'README.md').read_text())


class Scaled(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (GEN.dir / 'data/figure.csv').open(newline='') as f:
            cls.figure = list(csv.DictReader(f))

    def scaling(self, figure, letter, sizes):
        """The smallest scaling against every printed length of the same view and direction, rounded down to 0.1 mm."""
        mine = next(r for r in self.figure if r['figure'] == figure and r['letter'] == letter and r['kind'] == 'feature')
        peers = [r for r in self.figure if r['figure'] == figure and r['direction'] == mine['direction'] and r['kind'] == 'printed']
        self.assertTrue(peers)
        return math.floor(min(float(mine['value']) * sizes[r['letter']] / float(r['value']) for r in peers) * 10 + 1e-9) / 10

    def test_every_scaled_value_follows_from_the_drawing(self):
        seen = 0
        for prefix, design, figures in (('ball', 'pcwn-ball-screw', ('ball-screw', 'ball-pad')), ('thrust', 'pcwn-thrust-screw', ('thrust-screw', 'wide-pad', 'cap-pad')),
                                        ('stainless', 'pcwn-stainless-screw', ('stainless',)), ('rubber', 'pcwn-rubber-screw', ('rubber',)),
                                        ('flanged', 'pcwn-flanged-screw', ('flanged',))):
            for size, row in cat.SIZES[design].items():
                sizes = {k: float(v) for k, v in row.items() if k not in cat.CITATION and v}
                sizes.update(L=float(row['lengths'].split('|')[0]), flange_t=3, neck_l=2, cap_floor=1.5)
                scaled = {k: float(v) for k, v in cat.SCALED[f'{prefix}-{size}'].items() if k not in cat.CITATION and v}
                views = [f for f in figures if f not in ('wide-pad', 'cap-pad') or 'H2' in sizes]     # M6 and M20 have no wide-angle pad
                want = {r['letter']: self.scaling(r['figure'], r['letter'], sizes) for r in self.figure if r['figure'] in views and r['kind'] == 'feature'}
                self.assertEqual(scaled, want, f'{prefix}-{size}')
                seen += len(scaled)
        self.assertGreater(seen, 80)

    def test_every_unprinted_value_is_shown_as_a_gap_and_named(self):
        listed = ' '.join(GEN.manifest['guarantee']['not_guaranteed'])
        for word in ('neck diameter', 'slot width', 'socket depth', 'cone', 'collar', 'boss', 'domed end', 'retaining ring', 'lip', 'SGKA16'):
            self.assertIn(word, listed)
        for code, count in (('SGBS10-50', 10), ('SGTS10-50', 7), ('SGKS8-50', 3), ('SGKG8-50', 9)):
            self.assertGreaterEqual(len(verdict(code, made(code))[1]), count, code)


class Shape(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failed(code, made(code)), set())

    def test_the_samples_cover_every_size_of_every_type(self):
        self.assertEqual({(p.part_type, p.size) for p in map(GEN.parse, VALID)}, {(t, s) for t, k in cat.TYPES.items() for s in k['sizes'].split('|')})

    def test_a_mirrored_part_fails(self):
        for design, code in ONE.items():
            for axis in ((1, 2) if design == 'pcwn-clamp-plate' else (1,) if design == 'pcwn-shim' else (0,)):
                self.assertNotEqual(failed(code, flip(made(code), axis)), set(), f'{code} axis {axis}')

    def test_two_flips_give_the_part_back(self):
        for code in ONE.values():
            self.assertEqual(failed(code, flip(flip(made(code), 0), 0)), set())

    def row_parameters(self, design):
        cells = next(c['params']['values'] for c in RECIPES[design] if c['command'] == 'config.row')
        return [k.removeprefix('param:') for k in cells if k != 'param:thread_size']

    def test_swapped_letters_fail(self):
        """Any two printed letters of a size swapped, or one with a scaled value: the part must fail, or cannot be drawn at all."""
        tried = 0
        for design, code in ONE.items():
            part, unprinted = GEN.parse(code), NOT_PRINTED.get(design, SCALED)
            names = values_of(design, part.size, {})
            for a, b in itertools.combinations(self.row_parameters(design), 2):
                if names[a] == names[b] or {a, b} <= unprinted or (part.part_type == 'SGBSN' and {a, b} & {'slot_w', 'slot_h'}):
                    continue
                try:
                    built = made(code, **{a: names[b], b: names[a]})
                except (ValueError, ZeroDivisionError, StopIteration, AssertionError):
                    continue
                tried += 1
                self.assertNotEqual(failed(code, built), set(), f'{code}: {a} and {b}')
        self.assertGreater(tried, 300)

    def test_no_unprinted_depth_is_taken_from_a_printed_letter(self):
        """The dome height is not H1 - t - e1 and the pad bore does not follow from the dome or from the ball."""
        rows = {d: {c['params']['name']: c['params']['expression'] for c in RECIPES[d] if c['command'] == 'parameters.add'} for d in DESIGNS}
        self.assertEqual(rows['pcwn-ball-screw']['floor_x'], 'pad_h-bore_h')
        self.assertEqual(rows['pcwn-wide-thrust-screw']['floor_x'], 'pad_x+pad_h-bore_h')
        self.assertEqual({float(cat.SCALED[f'thrust-{m}']['cap_h']) for m in (8, 10, 12, 16)}, {6.9})
        self.assertEqual([float(cat.SCALED[f'thrust-{m}']['dome_h']) for m in (6, 8, 10, 12, 16, 20)], [.6, .8, 1, 1.2, 1.4, 1.9])
        self.assertEqual(float(cat.SCALED['flanged-16']['cone_d']), 10.7)

    def test_each_wrong_dimension_fails(self):
        for design, code in ONE.items():
            unprinted = NOT_PRINTED.get(design, SCALED)
            for name in self.row_parameters(design) + ['length'] + (['thick'] if 'thick' in values_of(design, GEN.parse(code).size, {}) else []):
                for by in (-.15, .15):
                    bad = failed(code, made(code, **{name: lambda v: v + by}))
                    if name in unprinted:
                        continue
                    self.assertNotEqual(bad, set(), f'{code}: {name} {by}')

    def test_size_exactly_on_a_printed_limit_passes_and_just_outside_fails(self):
        for off, passes in ((.1, True), (.3, True), (.1 + 5e-7, True), (.0999, False), (.3001, False)):
            self.assertEqual(not failed('PCWN25-20-75', made('PCWN25-20-75', off=off)), passes, off)
        for thick, passes in ((19.95, True), (20.05, True), (19.94, False), (20.06, False)):
            self.assertEqual(not failed('PCWN25-20-75', made('PCWN25-20-75', thick=thick)), passes, thick)

    def test_the_rounds_of_the_work_face(self):
        for radius, passes in ((1, True), (.3, True), (1.1, False)):
            self.assertEqual(not failed('PCW25-20-75', made('PCW25-20-75', round_r=radius)), passes, radius)
        self.assertIn('four rounds', failed('PCW25-20-75', made('PCW25-20-75', rounded=0)))
        self.assertIn('no rounds (PCWJ)', failed('PCWJ25-20-75', made('PCWJ25-20-75', rounded=1)))

    def test_slot_socket_and_cap_belong_to_their_type(self):
        self.assertIn('slot walls', failed('SGBS10-50', made('SGBS10-50', hexagon=1)))
        self.assertIn('hexagon socket flats', failed('SGBSN10-50', made('SGBSN10-50', hexagon=0)))
        self.assertEqual(failed('SGTPP10-50', made('SGTPP10-50', cap=0)), {'closed bodies'})
        self.assertEqual(failed('SGTP10-50', made('SGTP10-50', cap=1)), {'closed bodies'})
        self.assertIn('P, twice the axis to the +Z hole center', failed('SGKA12-100', made('SGKA12-100', pcd=21)))

    def test_two_circles_at_one_station_are_told_apart_by_diameter(self):
        """The rim of the dome and the flange's lower edge share a station; a measured x differs by noise either way."""
        for code in ('SGTS12-70', 'SGTP12-80', 'SGTS20-150'):
            names = values_of(GEN.parse(code).design, GEN.parse(code).size, {})
            station = names['screw_x'] + names['dome_h']
            for radius in (names['neck_d'] / 2, names['end_d'] / 2):
                for noise in (-1e-9, 1e-9):
                    bodies, threads = made(code)
                    moved = 0
                    for edge in bodies['Screw'].edges:
                        if abs(edge['start'][0] - station) < 1e-6 and abs(math.hypot(*edge['start'][1:]) - radius) < 1e-6:
                            for key in ('start', 'mid', 'end'):
                                edge[key][0] += noise
                            moved += 1
                    self.assertTrue(moved, (code, radius))
                    self.assertEqual(failed(code, (bodies, threads)), set(), (code, radius, noise))

    def test_a_wrong_thread_or_an_extra_step_fails(self):
        for code in (c for d, c in ONE.items() if d not in cat.PLATES):
            bodies, threads = made(code)
            for change in ({'designation': 'M5'}, {'designation': threads[0]['designation'] + 'x0.5'}, {'end': threads[0]['end'] - 1}, {'start': 1}):
                self.assertNotEqual(failed(code, (bodies, [dict(threads[0], **change)])), set(), f'{code} {change}')
            self.assertNotEqual(failed(code, (bodies, [])), set())
            bodies['Pad'].ring([1.234, 0, 0], 3, 0)
            self.assertIn('pad: circles with no printed size', failed(code, (bodies, threads)))

    def overlap(self, code):
        """How far the screw reaches into the pad's bore wall or cone, mm of radius."""
        bodies, _ = made(code)
        screw, others = bodies['Screw'].profile, [b.profile for n, b in bodies.items() if n != 'Screw']
        low, high = bodies['Screw'].low[0], max(b.high[0] for n, b in bodies.items() if n != 'Screw')
        worst = 0
        if high <= low:                                # SGKS, SGKG, SGKA: the two only meet at the pad's end face
            return worst
        for outline in others:
            bore = [s for s in outline if min(s[0][0], s[1][0]) != max(s[0][0], s[1][0])]
            for i in range(1, 400):
                x = low + (high - low) * i / 400
                if any(min(a[0], b[0]) <= x <= max(a[0], b[0]) for a, b, _ in bore):
                    worst = max(worst, radius_at(screw, x) - radius_at(bore, x, inside=True))
        return worst

    def test_screw_and_pad_overlap_only_where_it_is_declared(self):
        """SGT: the scaled dome height and bore depth are each rounded down on their own, so the end flange cuts into the pad's cone."""
        declared = ' '.join(GEN.manifest['guarantee']['not_guaranteed'])
        self.assertIn('by up to 1.4 mm of radius', declared)
        for code in VALID:
            if GEN.parse(code).T:
                continue
            self.assertLessEqual(self.overlap(code), 1.4 if code.startswith('SGT') else 1e-9, code)

    def test_the_ball_does_not_cut_into_the_cone(self):
        """The bore depth is scaled and rounded down, so the ball stands a little clear of the 120 degree cone."""
        for code in ('SGBS8-40', 'SGBSN10-50', 'SGBSN12-100'):
            bodies, _ = made(code)
            low = bodies['Screw'].low[0]
            gaps = [radius_at(bodies['Pad'].profile, low + i / 1000, True) - radius_at(bodies['Screw'].profile, low + i / 1000) for i in range(1, 4000)]
            self.assertTrue(-1e-9 <= min(gaps) < .5, f'{code} {min(gaps)}')


class Codes(unittest.TestCase):
    def python(self, code):
        try:
            return GEN.parse(code).code, None
        except ValueError as error:
            return None, str(error)

    def solidcraft(self, code):
        design, message = rhai_reader.read(GEN.dir, code)
        if design is None:
            return None, message
        return READERS[design].parse(code)[0]['properties']['part_number'], None

    def same(self, code):
        got = self.python(code)
        self.assertEqual(self.solidcraft(code), got, code)
        return got

    def test_one_spelling_per_part(self):
        for code in ('pcwn50-20-100', 'PCWN-50-20-100', 'PCWN 50-20-100', 'PCWN.50-20-100'):
            self.assertEqual(self.same(code), ('PCWN50-20-100', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in GEN.codes() if not line.valid]
        self.assertGreater(len(lines), 25)
        for line in lines:
            with self.subTest(code=line.code):
                message = self.same(line.code)[1]
                self.assertIn(f'!{line.code}  # {message}\n', (GEN.dir / 'codes.txt').read_text())

    def test_only_the_listed_combinations_are_offered(self):
        """Every M or A with every length of the page: exactly the 502 printed codes are read."""
        lengths = sorted({x for t in cat.SIZES.values() for r in t.values() for x in r['lengths'].split('|')}, key=int)
        offered = 0
        for typ in cat.TYPES:
            for size in ('4', '5', '6', '8', '10', '12', '15', '16', '19', '20', '25', '30', '40', '50'):
                for thickness in (['12', '15', '20', '0.1', '0.2', '0.5', '1', '2', '4', '6'] if TYPE_IS_PLATE(typ) else ['']):
                    for length in lengths:
                        offered += self.python(f'{typ}{size}-{thickness}{"-" if thickness else ""}{length}')[1] is None
        self.assertEqual(offered, 502)

    def test_a_size_only_the_standard_type_has_names_it(self):
        for typ in ('SGTP', 'SGTPP'):
            for code, other in (('6-30', 'SGTS6-30'), ('20-150', 'SGTS20-150')):
                self.assertTrue(self.same(typ + code)[1].endswith(f'the standard type is {other}'))
            self.assertNotIn('standard type', self.same(typ + '6-35')[1])

    def test_a_type_letter_apart_from_its_type(self):
        for code, meant in (('PCW-N50-20-100', 'PCWN50-20-100'), ('PCW-J50-20-100', 'PCWJ50-20-100'), ('SGBS-N10-50', 'SGBSN10-50'), ('SGTP-P10-50', 'SGTPP10-50')):
            self.assertEqual(self.same(code), (None, f'{code}: did you mean {meant}?'))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1720)
        kinds = [*cat.TYPES, 'SGB', 'SGT', 'PCWX', 'CPW', 'sgka']
        for _ in range(1500):
            typ = rng.choice(kinds)
            thickness = rng.choice(['12-', '20-', '2-', '0.5-', '0.50-', '.5-', '4.-']) if typ in ('PCWN', 'PCW', 'PCWJ', 'CPWC', 'PCWX') else ''
            code = (typ + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice(['6', '8', '10', '12', '16', '20', '25', '50', '08', '5'])
                    + rng.choice(['-', '-', '-', '', '--', '.']) + thickness + rng.choice(['30', '50', '75', '100', '125', '63', '60', '050', '1000', '7']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-NPS0.7') + code[at:]])
            theirs, ours = self.solidcraft(code), self.python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ONE.values():
            self.assertEqual(registry.find(code).id, ID)


def TYPE_IS_PLATE(typ):
    return cat.TYPES[typ]['design'] in cat.PLATES


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / f'parametric/{design}/tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), [[str(v) for v in row] for row in rows], f'{design} {name}')

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / f'parametric/{design}'), [], design)
            self.assertNotIn('g', [c['params']['name'] for c in RECIPES[design] if c['command'] == 'parameters.add'])

    def test_a_design_reads_back_as_its_code(self):
        """The stored text parameters spell the code again, so an edited part keeps its code."""
        for code in ONE.values():
            values = READERS[GEN.parse(code).design].parse(code)[0]['parameters']
            again = values['part_type'] + values['size_code'] + '-' + (values['t_code'] + '-' if 't_code' in values else '') + values['length_code']
            self.assertEqual(again, code)

    def test_the_thread_stands_on_the_default_cylinder(self):
        """The pick point of solid.thread lies on the thread cylinder of the default size."""
        for design in DESIGNS:
            step = next((c['params'] for c in RECIPES[design] if c['command'] == 'solid.thread'), None)
            if step:
                names = values_of(design, next(c['params']['row'] for c in RECIPES[design] if c['command'] == 'config.activate'), {})
                bodies, threads = build(design, names)
                x, y, z = step['faces'][0]['point']
                self.assertAlmostEqual(math.hypot(y, z), names['thread_d'] / 2)
                self.assertTrue(threads[0]['axis_point'][0] - threads[0]['end'] < x < threads[0]['axis_point'][0] - names.get('socket_h', 0), design)


if __name__ == '__main__':
    unittest.main()
