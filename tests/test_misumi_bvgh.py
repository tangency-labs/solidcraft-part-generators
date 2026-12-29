"""MISUMI 90 degree V-guide: the printed values, the recipes, the check and the two code readers."""
import copy
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, recipe_units, registry, rhai_depth, rhai_static
from runtime.check import GAP
from tests import rhai_reader

ID = 'misumi.bvgh.v-guide'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = (cat.WHEEL, cat.BUSHING, cat.SINGLE, cat.DOUBLE, cat.SET_1, cat.SET_2)
COMMANDS = {d: json.loads((GEN.dir / 'parametric' / d / f'{d}.recipe.json').read_text())['commands'] for d in DESIGNS}
VALID = [line.code for line in GEN.codes() if line.valid]

# 2019 US p.724, typed from the page: No. -> A, B, d, D, MDW Inside, MDW Outside
WHEELS = {1: (19.557, 7.874, 4.762, 15.848, 7.924, 11.861), 2: (30.733, 11.099, 9.525, 25.399, 12.7, 18.236),
          3: (45.718, 15.874, 11.999, 38.099, 19.049, 26.974)}
GROOVES = {'BVGH': ((1, .5), (1.4, .7), (2, 1)), 'BVGHT': ((.508, .254), (.762, .381), (.889, .432))}          # (G), (H)
LOADS = {'BVGH': ((1220, 252), (2650, 625), (5900, 1701)), 'BVGHT': ((1013, 209), (2200, 519), (4897, 1412))}
# p.725: No. -> L, D, B, d, its upper limit, screw, l1, H, X of the eccentric bushing
BUSHINGS = {1: (13.68, 4.75, 10, 3, .014, 'M3', 6.06, 10, .3), 2: (17.24, 9.52, 13, 6, .018, 'M6', 6.45, 12, .6),
            3: (24.68, 11.99, 19, 8, .022, 'M8', 9.06, 17, 1)}
# p.725: No. -> E, F, G, J, MD, D, B1
SINGLE = {'1': (11.1, 4.75, .79, 1.57, 3.18, 3.5, 4), '2': (15.88, 6.35, .79, 2.36, 4.75, 4.5, 5.5), '3': (22.23, 8.71, 1.57, 2.77, 6.35, 5.5, 8)}
# p.725: No. -> W, W1, T, d
DOUBLE = {'25': (25, 25.74, 4.5, 5.5), '44': (44, 44.74, 6, 7)}
# p.724: No. -> W, W1, d, A, B, X1, X2, Y1, Y2, d1, d2, E, F, H, T, wheel, fixed bushing, adjusting bushing, screw
SETS = {'25': (25, 25.74, 5.5, 80, 70, 70, 40, 50, 41.59, 'M5', 'M3', 10, 10, 17.5, 4.5, 'BVGH1', 'BVGBS1-C', 'BVGBS1-E', 'CB3-22'),
        '25L': (25, 25.74, 5.5, 120, 70, 100, 80, 50, 41.59, 'M5', 'M3', 10, 10, 17.5, 4.5, 'BVGH1', 'BVGBS1-C', 'BVGBS1-E', 'CB3-22'),
        '44': (44, 44.74, 7, 120, 105, 100, 80, 80, 70.14, 'M6', 'M6', 10, 12, 24.5, 6, 'BVGH2', 'BVGBS2-C', 'BVGBS2-E', 'CB6-25')}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READERS[design].parse(code)[0]['properties']['part_number'], None)


# ---- the recipe as faces and edges, for the commands these recipes use ----

def number(expression, env):
    return float(eval(str(expression), {'__builtins__': {}, 'sqrt': math.sqrt}, env))


def values(code, **changed):
    """(design, the numbers of every recipe parameter, the suppressed features): defaults, the row, what the reader gives, `changed`."""
    design = GEN.parse(code).design
    reply, commands = READERS[design].parse(code)[0], COMMANDS[design]
    row = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    given = {**{k[6:]: v for k, v in row.items() if k.startswith('param:')}, **reply['parameters'], **changed}
    env = {}
    for c in commands:
        if c['command'] == 'parameters.add' and c['params']['unit'] != 'text':
            env[c['params']['name']] = number(given.get(c['params']['name'], c['params']['expression']), env)
    return design, env, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}


def spot(axis, along, a, b):
    """The point at `along` on an axis direction and (a, b) on the two others, in their order."""
    point = [a, b]
    point.insert(axis, along)
    return point


def unit(axis):
    return [float(i == axis) for i in range(3)]


class Shape:
    """One body: faces and edges as SolidCraft lists them. A bore is (axis, two coordinates across it, radius)."""

    def __init__(self):
        self.faces, self.edges, self.points, self.bores = [], [], [], []

    def flat(self, normal, centroid):
        self.faces.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': centroid})

    def wall(self, axis, center, radius, along):
        self.faces.append({'surface_type': 'cylinder', 'centroid': spot(axis, along, *center),
                           'cylinder': {'radius': radius, 'origin': spot(axis, along, *center), 'axis': unit(axis)}})

    def circle(self, axis, center, radius, along):
        start, middle = spot(axis, along, center[0] + radius, center[1]), spot(axis, along, center[0] - radius, center[1])
        self.edges.append({'start': start, 'mid': middle, 'end': start})

    def reply(self):
        for axis, center, radius in self.bores:
            low, high = self.mouths(axis, center)
            self.wall(axis, center, radius, (low + high) / 2)
            self.circle(axis, center, radius, low)
            self.circle(axis, center, radius, high)
        low, high = ([pick(p[i] for p in self.points) for i in range(3)] for pick in (min, max))
        return {'bbox': {'min': low, 'max': high}, 'faces': self.faces, 'edges': self.edges}


class Turned(Shape):
    """Cylinders, cones and at most one hexagon prism on one axis line; also the revolved wheel."""

    def __init__(self, axis, center):
        super().__init__()
        self.axis, self.center, self.parts, self.hexagon = axis, center, [], None          # parts: from, to, radius there, radius there

    def mouths(self, axis, center):
        assert axis == self.axis
        return min(p[0] for p in self.parts), max(p[1] for p in self.parts)

    def outside(self, place, side):
        """The largest radius just before (-1) or after (+1) a place; 'hexagon' where the prism is the outline; None beyond the ends."""
        at = place + side * 1e-6
        if self.hexagon and self.hexagon[0] < at < self.hexagon[1]:
            return 'hexagon'
        here = [r0 + (r1 - r0) * (place - low) / (high - low) for low, high, r0, r1 in self.parts if low < at < high]
        return max(here, default=None)

    def reply(self):
        for place in sorted({round(p, 9) for part in [*self.parts, *([self.hexagon] if self.hexagon else [])] for p in part[:2]}):
            before, after = self.outside(place, -1), self.outside(place, 1)
            if type(before) is not type(after) or before != after and abs(before - after) > 1e-9:
                self.flat(unit(self.axis), spot(self.axis, place, *self.center))
            for radius in {r if isinstance(r, str) else round(r, 9) for r in (before, after) if r is not None} - {'hexagon'}:
                self.circle(self.axis, self.center, radius, place)
        for low, high, r0, r1 in self.parts:
            if r0 == r1 and self.outside((low + high) / 2, 1) == r0:
                self.wall(self.axis, self.center, r0, (low + high) / 2)
            for a, b in ((r0, 0), (-r0, 0), (0, r0), (0, -r0)):
                self.points += [spot(self.axis, low, self.center[0] + a, self.center[1] + b)]
            for a, b in ((r1, 0), (-r1, 0), (0, r1), (0, -r1)):
                self.points += [spot(self.axis, high, self.center[0] + a, self.center[1] + b)]
        if self.hexagon:
            sides(self, self.hexagon[2], [(self.hexagon[1] - self.hexagon[0]) * v for v in unit(self.axis)])
        return super().reply()


class Prism(Shape):
    """An extruded section: corner points in space, and the run."""

    def __init__(self, segments, axis, run):
        super().__init__()
        self.segments, self.axis, self.run = segments, axis, run

    def mouths(self, axis, center):
        if axis == self.axis:
            start = self.segments[0][1][axis]
            return start, start + self.run
        across = 3 - axis - self.axis                      # the section direction square to the bore
        level = center[[i for i in range(3) if i != axis].index(across)]
        cuts = []
        for segment in self.segments:
            p, q = segment[1], segment[-1]
            if (p[across] - level) * (q[across] - level) < 0:
                assert segment[0] == 'line', 'a bore through a round edge'
                cuts.append(p[axis] + (q[axis] - p[axis]) * (level - p[across]) / (q[across] - p[across]))
        return min(cuts), max(cuts)

    def reply(self):
        way = [self.run * v for v in unit(self.axis)]
        sides(self, [s for s in self.segments if s[0] == 'line'], way)
        for segment in self.segments:
            for p in segment[1:]:
                self.points += [p, [a + b for a, b in zip(p, way)]]
        start = self.segments[0][1][self.axis]
        for along in (start, start + self.run):
            self.flat(unit(self.axis), spot(self.axis, along, 0, 0))
        return super().reply()


def sides(shape, segments, way):
    for _, p, q in segments:
        edge = [b - a for a, b in zip(p, q)]
        normal = [edge[1] * way[2] - edge[2] * way[1], edge[2] * way[0] - edge[0] * way[2], edge[0] * way[1] - edge[1] * way[0]]
        size = math.sqrt(sum(v * v for v in normal))
        if size:
            shape.flat([v / size for v in normal], [(a + b + w) / 2 for a, b, w in zip(p, q, way)])
            for start in (p, [a + w for a, w in zip(p, way)]):
                end = [a + b for a, b in zip(start, edge)]
                shape.edges.append({'start': start, 'mid': [(a + b) / 2 for a, b in zip(start, end)], 'end': end})


def revolved(segments, bottom):
    """The wheel profile (x, radius) turned about X; `bottom` is the bore radius."""
    shape = Turned(0, (0, 0))
    for segment in segments:
        for x, radius in (segment[1], segment[-1]):
            shape.circle(0, (0, 0), radius, x)
            shape.points += [[x, a, b] for a, b in ((radius, 0), (-radius, 0), (0, radius), (0, -radius))]
        (x0, r0), (x1, r1) = segment[1], segment[-1]
        if segment[0] == 'line' and x0 == x1:
            shape.flat(unit(0), [x0, 0, 0])
        elif segment[0] == 'line' and r0 == r1:
            shape.wall(0, (0, 0), r0, (x0 + x1) / 2)
    assert bottom == min(p[1] for s in segments for p in s[1:])
    return Shape.reply(shape)


def build(code, **changed):
    """{body name: reply} of the recipe for a code."""
    design, env, suppressed = values(code, **changed)
    at = lambda v: number(v, env)
    bodies, replies, sketches, made, name = {}, {}, {}, {}, None
    for c in COMMANDS[design]:
        kind, p = c['command'], c['params']
        if p.get('name') in suppressed:
            continue
        if kind == 'sketch.create':
            name = p['name']
            sketches[name] = (p['plane'], [])
        elif kind in ('sketch.line', 'sketch.arc.three_point'):
            plane, segments = sketches[name]
            flat = [[at(u), at(v)] for u, v in (p['points'] if kind == 'sketch.line' else (p['start'], p['through'], p['end']))]
            if plane != 'XY':
                flat = [[at(o) + u * x + v * y for o, x, y in zip(plane['origin'], plane['x_dir'], plane['y_dir'])] for u, v in flat]
            if kind == 'sketch.arc.three_point':
                segments.append(('arc', *flat))
            else:
                segments += [('line', a, b) for a, b in zip(flat, flat[1:] + (flat[:1] if p.get('closed') else []))]
        elif kind == 'solid.revolve':
            replies[p['body_name']] = revolved(sketches[p['sketch']][1], env['bore_d'] / 2)
        elif kind == 'solid.extrude':
            plane, segments = sketches[p['sketch']]
            axis = 3 - plane['x_dir'].index(1) - plane['y_dir'].index(1)
            if p['operation'] == 'new':
                bodies[p['body_name']] = Prism(segments, axis, at(p['distance']))
            else:
                target, start = bodies[p['targets'][0]], segments[0][1][axis]
                assert target.axis == axis
                target.hexagon = (start, start + at(p['distance']), segments)
        elif kind in ('solid.cylinder', 'solid.cone'):
            axis, base = 'XYZ'.index(p['axis']), [at(v) for v in p['base']]
            center = [v for i, v in enumerate(base) if i != axis]
            low, high, radius = base[axis], base[axis] + at(p['height']), at(p['diameter']) / 2
            if p['operation'] == 'cut':
                target = bodies[p['targets'][0]]
                target.bores.append((axis, center, radius))
                made[p['name']] = (target, axis, center, radius)
                mouths = target.mouths(axis, center)
                assert low < mouths[0] and high > mouths[1], f"{p['name']} does not cut through"
                continue
            if p['operation'] == 'new':
                bodies[p['body_name']] = Turned(axis, center)
            target = bodies[p.get('body_name') or p['targets'][0]]
            assert target.axis == axis and math.dist(target.center, center) < 1e-9
            target.parts.append((low, high, radius, at(p['top_diameter']) / 2 if kind == 'solid.cone' else radius))
        elif kind == 'solid.pattern.rectangular':
            target, axis, center, radius = made[p['features'][0]]
            assert p['dir1'] == [1, 0, 0] and axis != 0                    # X is the first coordinate across Y and Z
            target.bores += [(axis, [center[0] + i * at(p['spacing1']), center[1]], radius) for i in range(1, round(at(p['count1'])))]
        else:
            assert not kind.startswith('solid.'), kind
    return {**replies, **{n: b.reply() for n, b in bodies.items()}}


def results(code, replies):
    bodies = [{'name': n, 'closed': True, 'bbox': r['bbox']} for n, r in replies.items()]
    rows = checker.evaluate(GEN.parse(code), {'bodies': bodies}, {n: r['faces'] for n, r in replies.items()}, {n: r['edges'] for n, r in replies.items()})
    names = [r[1] for r in rows.rows]
    assert len(names) == len(set(names)), 'two rows of the check have one name'
    return {r[1]: r[0] for r in rows.rows}


def failing(code, replies=None, **changed):
    return {name for name, ok in results(code, replies or build(code, **changed)).items() if not ok}


def mirrored(replies, axis):
    """The mirror image of the whole part, in the middle of its box."""
    replies = copy.deepcopy(replies)
    total = min(r['bbox']['min'][axis] for r in replies.values()) + max(r['bbox']['max'][axis] for r in replies.values())
    turn = lambda p: [total - v if i == axis else v for i, v in enumerate(p)]
    for r in replies.values():
        low, high = r['bbox']['min'][axis], r['bbox']['max'][axis]
        r['bbox']['min'][axis], r['bbox']['max'][axis] = total - high, total - low
        for f in r['faces']:
            f['centroid'] = turn(f['centroid'])
            if 'cylinder' in f:
                f['cylinder']['origin'] = turn(f['cylinder']['origin'])
            if 'plane_normal' in f:
                f['plane_normal'] = [-v if i == axis else v for i, v in enumerate(f['plane_normal'])]
        r['edges'] = [{k: turn(v) for k, v in e.items()} for e in r['edges']]
    return replies


class Printed(unittest.TestCase):
    def test_wheels(self):
        for typ in ('BVGH', 'BVGHS', 'BVGHT'):
            like = 'BVGHT' if typ == 'BVGHT' else 'BVGH'
            for no, want in WHEELS.items():
                row = cat.WHEELS[f'{typ}{no}']
                self.assertEqual(tuple(row[k] for k in ('A', 'B', 'd', 'D', 'mdw_inside', 'mdw_outside')), want)
                self.assertEqual((row['G'], row['H'], row['K']), (*GROOVES[like][no - 1], .229))
                self.assertEqual((row['radial_load'], row['thrust_load']), LOADS[like][no - 1])
                self.assertEqual(row['seal'], 'metal shield' if typ != 'BVGHS' else 'nitrile rubber' if no == 1 else 'nitrile rubber metal shield')
        self.assertEqual(len(cat.WHEELS), 9)

    def test_d_is_two_mdw_inside(self):
        for row in cat.WHEELS.values():
            self.assertLessEqual(abs(row['D'] - 2 * row['mdw_inside']), .0011)

    def test_bushings(self):
        for no, (*want, x) in BUSHINGS.items():
            for spec in 'CE':
                row = cat.BUSHINGS[f'{no}-{spec}']
                self.assertEqual([row[k] for k in ('L', 'D', 'B', 'd', 'd_upper', 'screw', 'l1', 'H')], want)
                self.assertEqual(row['X'] or 0, x if spec == 'E' else 0)
        self.assertEqual(len(cat.BUSHINGS), 6)

    def test_tracks(self):
        self.assertEqual({k: tuple(r[c] for c in ('E', 'F', 'G', 'J', 'MD', 'D', 'B1')) for k, r in cat.SINGLE_TRACKS.items()}, SINGLE)
        self.assertEqual({k: tuple(r[c] for c in ('W', 'W1', 'T', 'd')) for k, r in cat.DOUBLE_TRACKS.items()}, DOUBLE)
        for table, last in ((cat.SINGLE_TRACKS, 1790), (cat.DOUBLE_TRACKS, 1740)):
            for row in table.values():
                self.assertEqual((row['l_min'], row['l_max'], row['N'], row['P']), (90, last, 20, 50))
        self.assertEqual({k: cat.DRAWING[k] for k in ('length_step', 'hole_end', 'hole_pitch', 'corner')},
                         {'length_step': 50, 'hole_end': 20, 'hole_pitch': 50, 'corner': 2})

    def test_sets(self):
        columns = 'W W1 d A B X1 X2 Y1 Y2 d1 d2 E F H T wheel fixed_bushing adjusting_bushing screw'.split()
        self.assertEqual({k: tuple(r[c] for c in columns) for k, r in cat.SETS.items()}, SETS)
        for no, row in cat.SETS.items():
            rail = cat.DOUBLE_TRACKS[no.rstrip('L')]
            self.assertEqual([row[c] for c in ('W', 'W1', 'T', 'd', 'l_min', 'l_max')], [rail[c] for c in ('W', 'W1', 'T', 'd', 'l_min', 'l_max')])
            wheel = cat.WHEELS[row['wheel']]                 # the V of the wheel rolls on the 90 degree edge of the rail
            self.assertLess(abs(row['Y2'] - row['W1'] - 2 * wheel['mdw_inside']), .02, no)
            bushing = cat.BUSHINGS[row['fixed_bushing'].removeprefix('BVGBS')]
            self.assertEqual(bushing['H'], row['F'])

    def test_the_round_nose_is_the_smallest_ratio_rounded_down(self):
        drawing = cat.NOSES['drawing']
        for no, size in cat.SINGLE_TRACKS.items():
            scaled = min(drawing['nose'] * size[k] / drawing[k] for k in ('E', 'MD', 'B1', 'D'))
            self.assertEqual(cat.NOSES[no]['nose'], math.floor(scaled * 10) / 10, no)

    def test_the_number_of_codes_the_readme_states(self):
        counts = {}
        for typ, kind in cat.TYPES.items():
            if kind['design'] == cat.WHEEL:
                got = sum(not cat.wheel_problem(typ, no) for no in cat.numbers(typ))
            elif kind['design'] == cat.BUSHING:
                got = sum(not cat.bushing_problem(typ, no, spec) for no in cat.numbers(typ) for spec in 'CE')
            else:
                got = sum(not cat.rail_problem(typ, no, f'{alt}{length}') for no in cat.numbers(typ) for alt in ('', 'MTC') for length in range(0, 2000, 5))
            counts[kind['design']] = counts.get(kind['design'], 0) + got
        self.assertEqual(counts, {cat.WHEEL: 9, cat.BUSHING: 6, cat.SINGLE: 315, cat.DOUBLE: 136, cat.SET_1: 102, cat.SET_2: 95})
        self.assertIn('663 codes', (GEN.dir / 'README.md').read_text())


class Recipe(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failing(code), set())

    def test_every_size_row_is_built_by_a_sample_code(self):
        built = {(GEN.parse(code).design, READERS[GEN.parse(code).design].parse(code)[0]['configuration']) for code in VALID}
        rows = {(d, c['params']['name']) for d, commands in COMMANDS.items() for c in commands if c['command'] == 'config.row'}
        self.assertEqual(built, rows)

    def test_scaled_and_reference_sizes_are_gaps_and_never_passes(self):
        for code, words in (('BVGH2', ('(D) between E and F', 'K land', '(G)/2', '(H)', 'material')), ('BVGBS1-E', ('chamfers', 'material')),
                            ('BVGTNL2-1790', ('round nose', 'inner corner', 'material')), ('BVGUR25-90', ('W/2', 'radius of the round edges', 'material')),
                            ('BVGU25-90', ('threads of the plate', 'washers', 'K land'))):
            verdicts = results(code, build(code))
            for word in words:
                found = [ok for name, ok in verdicts.items() if word in name]
                self.assertTrue(found and all(ok == GAP for ok in found), (code, word))

    def test_a_wrong_dimension_fails(self):
        for code, changed, word in (
                ('BVGH1', {'tip_d': 19.6}, 'A over the land'), ('BVGH1', {'wheel_w': 7.9}, 'B/2'), ('BVGH2', {'mdw_in': 12.71}, 'MDW Inside'),
                ('BVGH2', {'mdw_out': 18.25}, 'MDW Outside'), ('BVGH3', {'bore_d': 12.01}, 'd bore wall'), ('BVGH3', {'bore_d': 11.98}, 'd bore wall'),
                ('BVGBS1-C', {'total_l': 13.7}, 'L end face'), ('BVGBS1-C', {'head_l': 6}, 'l1 head'), ('BVGBS2-C', {'head_b': 13.1}, 'B round head'),
                ('BVGBS2-E', {'head_b': 13.1}, 'B/2, flat'), ('BVGBS2-E', {'shank_d': 9.5}, 'D shank'), ('BVGBS2-E', {'bore_d': 5.98}, 'd bore'),
                ('BVGBS2-E', {'bore_offset': .5}, 'X bore axis'), ('BVGBS2-C', {'bore_offset': .1}, 'X bore axis'),
                ('BVGTNL1-90', {'track_h': 11.2}, 'E bottom'), ('BVGTNL1-90', {'track_t': 4.8}, 'F front'), ('BVGTNL1-90', {'leg_to_v': .8}, 'G front'),
                ('BVGTNL1-90', {'lip_step': 1.6}, 'J front'), ('BVGTNL1-90', {'lip_h': 3.2}, 'MD 90'), ('BVGTNL1-90', {'hole_drop': 4.1}, 'B1'),
                ('BVGTNL1-90', {'hole_d': 3.6}, 'diameter'), ('BVGTNL1-90', {'hole_end': 21}, 'N at the start'), ('BVGTNL1-90', {'hole_pitch': 49}, 'P hole 1'),
                ('BVGTNL1-90', {'hole_count': 1}, 'number of holes'), ('BVGTNL1-90', {'rail_length': 91}, 'L length'),
                ('BVGU25-90', {'rail_w': 25.1}, 'W/2'), ('BVGUR25-90', {'rail_w1': 25.8}, 'W1/2'), ('BVGUR25-90', {'rail_t': 4.6}, 'T thickness'),
                ('BVGUR25-90', {'rail_hole_d': 5.6}, 'diameter'),
                ('BVGU25-90', {'plate_a': 81}, 'A along'), ('BVGU25-90', {'plate_b': 71}, 'B across'), ('BVGU25-90', {'plate_e': 9}, 'E plate'),
                ('BVGU25-90', {'plate_f': 10.1}, 'F middle'), ('BVGU25-90', {'mount_x': 69}, 'X1 along'), ('BVGU25-90', {'axle_x': 41}, 'X2 along'),
                ('BVGU25-90', {'mount_y': 51}, 'Y1/2'), ('BVGU25-90', {'axle_y': 41.7}, 'Y2/2'), ('BVGU25-90', {'mount_d': 4.2}, 'M5 (nominal)'),
                ('BVGU25-90', {'axle_d': 2.5}, 'M3 (nominal)'), ('BVGU25-90', {'corner_c': 1}, 'C corner'), ('BVGU25-90', {'screw_end': 17}, 'H underside'),
                ('BVGU25-90', {'head_h': 3.2}, 'head height'), ('BVGU25-90', {'head_d': 6}, 'head diameter'), ('BVGU25-90', {'screw_l': 20}, 'screw length'),
                ('BVGU25-90', {'mdw_in': 7.95}, 'MDW Inside'), ('BVGU25-90', {'bush_head': 6}, 'l1 head'), ('BVGU25-90', {'bush_x': .4}, 'D shank')):
            with self.subTest(code=code, changed=changed):
                self.assertTrue(any(word in name for name in failing(code, **changed)), word)

    def test_two_swapped_letters_fail(self):
        for code, one, other in (('BVGBS1-C', 'total_l', 'head_b'), ('BVGBS2-E', 'head_b', 'shank_d'), ('BVGTNL1-90', 'leg_to_v', 'lip_step'),
                                 ('BVGTNL1-90', 'lip_h', 'hole_drop'), ('BVGTNL2-1790', 'hole_d', 'lip_h'), ('BVGUR25-90', 'rail_t', 'rail_hole_d'),
                                 ('BVGU25-240', 'plate_a', 'plate_b'), ('BVGU25-240', 'mount_x', 'mount_y'), ('BVGU25-240', 'axle_x', 'axle_y'),
                                 ('BVGU25-240', 'mount_d', 'axle_d'), ('BVGU44-1740', 'plate_e', 'plate_f'), ('BVGU25L-840', 'mount_x', 'axle_x')):
            with self.subTest(code=code, letters=(one, other)):
                env = values(code)[1]
                self.assertTrue(failing(code, **{one: env[other], other: env[one]}))

    def test_a_mirror_image_fails(self):
        for code, axis in (('BVGBS1-C', 0), ('BVGBS1-E', 0), ('BVGBS1-E', 2), ('BVGTNL1-90', 1), ('BVGTNL1-90', 2), ('BVGU25-240', 0),
                           ('BVGU25-240', 1), ('BVGU25-240', 2), ('BV2GU44-240', 1)):
            with self.subTest(code=code, axis='XYZ'[axis]):
                self.assertTrue(failing(code, mirrored(build(code), axis)))

    def test_parts_that_are_their_own_mirror_image_still_pass(self):
        """A wheel and a double-sided track are symmetric, and a round nose of the same size on both sides keeps them so."""
        for code, axes in (('BVGH1', (0, 1, 2)), ('BVGUR25-90', (0, 1, 2)), ('BVGTNL1-90', (0,))):
            for axis in axes:
                self.assertEqual(failing(code, mirrored(build(code), axis)), set(), (code, axis))

    def test_a_missing_body_fails(self):
        for name in ('Rail', 'Carriage 1 plate', 'Carriage 1 wheel 3', 'Carriage 1 bushing 1', 'Carriage 1 screw 4'):
            replies = build('BVGU25-240')
            del replies[name]
            self.assertIn('closed bodies', failing('BVGU25-240', replies), name)

    def test_an_eccentric_bushing_is_no_fixed_one(self):
        self.assertTrue(failing('BVGBS1-C', build('BVGBS1-E')))
        self.assertTrue(failing('BVGBS1-E', build('BVGBS1-C')))

    def test_fixed_and_eccentric_bushings_share_the_sizes_the_sets_use(self):
        for no in '123':
            fixed, eccentric = cat.BUSHINGS[f'{no}-C'], cat.BUSHINGS[f'{no}-E']
            self.assertEqual([fixed[k] for k in ('L', 'D', 'B', 'd', 'l1')], [eccentric[k] for k in ('L', 'D', 'B', 'd', 'l1')])


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('BVGH3', 'BVGU25-840', 'BVGTNL1-640', 'BVGUR25-90', 'BVGTNL1-MTC740', 'BVGBS1-E'):
            self.assertEqual(self.same(code), (code, None))

    def test_one_spelling_per_part(self):
        for code in ('bvgtnl1-mtc740', 'BVGTNL-1-MTC740', 'BVGTNL 1-MTC740'):
            self.assertEqual(self.same(code), ('BVGTNL1-MTC740', None))
        for code in ('bv2gu25l-840', 'BV2GU 25L-840'):
            self.assertEqual(self.same(code), ('BV2GU25L-840', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 25)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_type_and_number_at_the_ends_of_its_range(self):
        for typ, kind in cat.TYPES.items():
            if kind['design'] not in cat.RAILS:
                continue
            two = kind['design'] == cat.SET_2
            for no in cat.numbers(typ):
                low, high = (140 if no == '25' else 240) if two else 90, 1790 if kind['design'] == cat.SINGLE else 1740
                for length, ok in ((low, True), (high, True), (low - 50, False), (high + 50, False), (low + 1, False), (high - 49, False)):
                    self.assertEqual(self.same(f'{typ}{no}-{length}')[1] is None, ok, (typ, no, length))
                self.assertEqual(self.same(f'{typ}{no}-MTC{low}')[1] is None, typ == 'BVGTNL')

    def test_a_type_letter_is_not_read_as_a_number(self):
        """BVGURS25 is never BVGUR with the No. S25, and BVGUR25 never BVGU with the No. R25."""
        self.assertEqual(cat.parse('BVGURS25-90').part_type, 'BVGURS')
        self.assertEqual(cat.parse('BVGHS1').part_type, 'BVGHS')
        for code in ('BVGUR30-90', 'BVGURS30-90', 'BVGHS9', 'BVGURX-90', 'BVGHX1'):
            self.assertIsNone(self.same(code)[0])

    def test_a_hyphen_after_the_type_bvgurs(self):
        self.assertEqual(self.same('BVGURS-25640')[1], 'BVGURS25640: did you mean BVGURS25-640?')
        self.assertEqual(self.same('BVGURS-25-640'), ('BVGURS25-640', None))
        for code in ('BVGURS-640', 'BVGUR-S-640', 'BVGURS-C'):
            self.assertIsNone(self.same(code)[0])

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(724)
        kinds = [*cat.TYPES, 'BVGT', 'bvgur', 'BVG']
        ends = ['', '-C', '-E', '-X', 'C', '-90', '-140', '-640', '-0640', '-640.0', '-MTC640', '-640-MTC', '-MTC-640', '640', '-1790', '-1800', '-95', '-']
        for _ in range(900):
            code = rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '--']) + rng.choice(['1', '2', '3', '4', '25', '25L', '44', '30']) + rng.choice(ends)
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-LSR05M') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in VALID:
            self.assertEqual(registry.find(code).id, ID)

    def test_the_manifest_patterns_read_their_own_examples_only(self):
        for match in GEN.manifest['declares']['matches']:
            flags = re.I if match['flags'] == 'i' else 0
            for code in match['examples']:
                self.assertRegex(code, re.compile(match['pattern'], flags))
                self.assertEqual(GEN.parse(code).design, match['generator'])
            for code in match['negative_examples']:
                self.assertNotRegex(code, re.compile(match['pattern'], flags))


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, (design, name))

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS:
            folder = GEN.dir / 'parametric' / design
            source = (folder / 'generator.rhai').read_text()
            self.assertEqual(recipe_static.check(folder), [], design)
            self.assertEqual(recipe_units.check(COMMANDS[design])[0], [], design)
            self.assertEqual(rhai_static.check(source), [], design)
            self.assertEqual(list(rhai_depth.too_deep(source)), [], design)
            names = [c['params']['name'] for c in COMMANDS[design] if c['command'] == 'parameters.add']
            self.assertLessEqual(len(names), 64)
            self.assertNotIn('g', names)

    def test_the_checker_uses_the_names_solidcraft_prints(self):
        for design in DESIGNS:
            manifest = tomllib.loads((GEN.dir / 'parametric' / design / 'generator.toml').read_text())
            self.assertEqual((manifest['id'], manifest['name']), (design, cat.NAMES[design]))
            self.assertLessEqual(len(manifest['name']), 128)

    def test_the_bodies_of_the_recipe_are_the_ones_the_check_asks_for(self):
        for code in ('BVGH1', 'BVGBS1-C', 'BVGTNL1-90', 'BVGUR25-90', 'BVGU25-90', 'BV2GU25-140'):
            self.assertEqual(set(build(code)), set(checker.names(GEN.parse(code))))

    def test_a_design_reads_back_as_its_code(self):
        """fields() gives the values resolve() stored, so an edited part keeps its code."""
        for code in VALID:
            stored = READERS[GEN.parse(code).design].parse(code)[0]['parameters']
            last = stored.get('spec_code', stored.get('length_code'))
            self.assertEqual(stored['part_type'] + stored['no_code'] + (f'-{last}' if last else ''), code)


if __name__ == '__main__':
    unittest.main()
