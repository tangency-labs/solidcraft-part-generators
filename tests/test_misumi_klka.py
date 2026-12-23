"""MISUMI bar clamps for posts: the printed values, the check, the recipe rows and the two code readers."""
import csv
from decimal import ROUND_FLOOR, Decimal
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader, thread_picks

ID = 'misumi.klka.bar-clamp'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / f'parametric/{d}/{d}.recipe.json').read_text())['commands'] for d in ('arm', 'bar')}


def columns(sizes, **printed):
    split = {k: v.split() for k, v in printed.items()}
    assert all(len(v) == len(sizes.split()) for v in split.values()), printed
    return {d: {k: None if v[i] == '-' else float(v[i]) for k, v in split.items()} for i, d in enumerate(sizes.split())}


# 2019 US p.2274, typed from the page a second time, column by column.
ARM = columns('8 10 12 15 20 25 30 35', D1='8 10 12 15 20 25 30 35', A='7 9 11 12 15 18 21 24', B='12 13 15 19 25 30 36 40',
              E='10.5 13 14.5 15 17.5 21 23.5 26.5', H='7 9 10 10.5 13 16 18.5 21', M='3 4 4 4 4 5 5 5', d='3.5 4.5 4.5 4.5 4.5 5.5 5.5 5.5',
              d1='6 7.5 7.5 7.5 7.5 9 9 9', Z='3 4 4 4 4 5 5 5', S='- - - - - - 20 24', W='2 2 2 2 2 2 2 2', screws='1 1 1 1 1 1 2 2',
              D_upper='.015 .015 .018 .018 .021 .021 .021 .025', D1_upper='-.005 -.005 -.006 -.006 -.007 -.007 -.007 -.009',
              D1_lower='-.014 -.014 -.017 -.017 -.020 -.020 -.020 -.025')
BAR = columns('6 8 10 12 13 15 16 20', B='12 14 16 18 20 23 25 30', D1='8 10 12 12 15 16 20 20', G='14 15 16 17 17 19 20 21',
              E='1 1.5 2 2.5 2.5 2.5 3 3', C='1 1 1 1 1 1 2 2', H='8 9 10 11 11 12 13 14', M='3 4 5 5 5 6 6 6', d='3.4 4.5 5.5 5.5 5.5 6.6 6.6 6.6',
              d1='6.5 8 9.5 9.5 9.5 11 11 11', Z='3.5 4.5 5.5 5.5 5.5 6.5 6.5 6.5', J='17 19 22 24 27 31 34 35', slit='2 2 2 2 2 2 2 2',
              rod_c='1 1 1 1 1 1 1 1', screws='1 1 1 1 1 1 1 1', D_upper='.012 .015 .015 .015 .018 .018 .018 .021',
              D1_upper='-.005 -.005 -.006 -.006 -.006 -.006 -.007 -.007', D1_lower='-.014 -.014 -.017 -.017 -.017 -.017 -.020 -.020')
P = {'8': '12 30 50', '10': '13 30 50', '12': '13 30 50', '15': '19 30 50', '20': '25 50 70', '25': '30 50 70', '30': '35 50 70', '35': '40 70 90'}
L = {'6': '25 40', '8': '25 40', '10': '30 50', '12': '30 50', '13': '30 50', '15': '50 70', '16': '50 70', '20': '50 70'}
SCREWS = {'arm': 'CB3-8 CB4-8 CB4-10 CB4-15 CB4-25 CB5-30 CB5-35 CB5-40', 'bar': 'M3-8 M4-8 M5-10 M5-10 M5-15 M6-15 M6-15 M6-20'}
SAMPLES = ('KLKA8-12', 'MKA10-30', 'SLKA15-50', 'ALKA25-30', 'KLKA30-35', 'MKA35-90', 'BCLB6-25', 'BCLA13-30', 'BCLM16-50', 'BCLS20-70')


# ---- what the recipe makes, worked out without SolidCraft ----

def number(v, values):
    return float(v) if not isinstance(v, str) else float(eval(v, {'__builtins__': {}}, values))


def defaults(design):
    values = {}
    for c in RECIPES[design]:
        if c['command'] == 'parameters.add' and c['params']['unit'] != 'text':
            values[c['params']['name']] = c['params']['expression']
    return values


def config(design):
    return {c['params']['name']: c['params']['values'] for c in RECIPES[design] if c['command'] == 'config.row'}


def parameters(code):
    """-> (design, parameter expressions, suppressed features) of the inserted part, as the reader and the row give them."""
    design = GEN.parse(code).design
    reply = READERS[design].parse(code)[0]
    row = config(design)[reply['configuration']]
    values = defaults(design) | {k[6:]: v for k, v in row.items() if k.startswith('param:')}
    values |= {k: str(v) for k, v in reply['parameters'].items() if k in values}
    return design, values, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}


def merge(spans):
    out = []
    for a, b in sorted(s for s in spans if s[1] > s[0]):
        if out and a <= out[-1][1] + 1e-12:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def without(spans, cuts):
    for c, d in cuts:
        spans = [p for a, b in spans for p in ((a, min(b, c)), (max(a, d), b)) if p[1] > p[0]]
    return spans


def gauss(count):
    """The nodes and weights of Gauss and Legendre on -1 to 1."""
    out = []
    for i in range(count):
        x = math.cos(math.pi * (i + .75) / (count + .5))
        for _ in range(50):
            p, q = 1.0, 0.0
            for k in range(count):
                p, q = ((2 * k + 1) * x * p - k * q) / (k + 1), p
            slope = count * (x * p - q) / (x * x - 1)
            x -= p / slope
        out.append((x, 2 / ((1 - x * x) * slope * slope)))
    return out


GAUSS = gauss(14)


class Solid:
    """The boxes, cylinders, cones and straight prisms of a recipe. A line parallel to Y or Z meets each of them in one span."""

    def __init__(self, design, expressions, off):
        values = {}
        for name, text in expressions.items():
            values[name] = number(text, values)
        at = lambda v: number(v, values)
        self.parts, self.levels, self.cylinders, self.rings, self.threads = [], [set(), set(), set()], [], [], []
        self.prisms = []
        plane = points = None
        for c in RECIPES[design]:
            kind, p = c['command'], c['params']
            if kind == 'sketch.create':
                plane = p['plane'], at(p['offset'])
            elif kind == 'sketch.line':
                points = [[at(v) for v in q] for q in p['points']]
            if p.get('name') in off or not kind.startswith('solid.'):
                continue
            how = p.get('operation')
            if kind == 'solid.box':
                low = [at(v) for v in p['corner']]
                high = [a + at(p[k]) for a, k in zip(low, ('length', 'width', 'height'))]
                self.add(how, lambda x, y, z, l=low, h=high: (l, h) if l[0] < x < h[0] else None, zip(low, high))
            elif kind == 'solid.extrude':
                self.prism(how, plane, points, at(p['distance']))
            elif kind in ('solid.cylinder', 'solid.cone'):
                axis, base = 'XYZ'.index(p['axis']), [at(v) for v in p['base']]
                r0 = at(p['diameter']) / 2
                r1 = at(p['top_diameter']) / 2 if kind == 'solid.cone' else r0
                self.round(how, axis, base, r0, r1, at(p['height']))
                if kind == 'solid.cylinder':
                    unit = [float(i == axis) for i in range(3)]
                    self.cylinders.append({'radius': r0, 'axis': unit, 'origin': [0.0 if i == axis else b for i, b in enumerate(base)]})
                if axis == 0 and how == 'join':
                    self.rings += [(r0, base[0]), (r1, base[0] + at(p['height']))]
            elif kind == 'solid.thread':
                self.threads.append((p, values))

    def add(self, how, span, bounds):
        self.parts.append((how, span))
        for i, pair in enumerate(bounds):
            self.levels[i].update(pair)

    def round(self, how, axis, base, r0, r1, height):
        end = base[axis] + height

        def span(x, y, z):
            """The box that holds the body on the line through (x, y, z) with one of y, z left open (None)."""
            here = [x, y, z]
            if here[axis] is not None and not base[axis] < here[axis] < end:
                return None
            r = r0 if r0 == r1 else r0 + (r1 - r0) * (x - base[0]) / height
            known = [(h - b) for i, (h, b) in enumerate(zip(here, base)) if i != axis and h is not None]
            reach = r * r - sum(k * k for k in known)
            if reach <= 0:
                return None
            wide = math.sqrt(reach)
            free = [i != axis and h is None for i, h in enumerate(here)]
            low = [b - wide if f else -math.inf for b, f in zip(base, free)]
            high = [b + wide if f else math.inf for b, f in zip(base, free)]
            low[axis], high[axis] = base[axis], end
            return low, high
        self.add(how, span, [(base[i], end) if i == axis else () for i in range(3)])

    def prism(self, how, plane, points, distance):
        depth = 2 if plane[0] == 'XY' else 1
        other = 3 - depth

        def sides(x):
            return [v1 + (v2 - v1) * (x - x1) / (x2 - x1) for (x1, v1), (x2, v2) in zip(points, points[1:] + points[:1]) if (x1 - x) * (x2 - x) < 0]
        self.prisms.append((other, sides))

        def span(x, y, z):
            cut = sides(x)
            if not cut:
                return None
            low, high = [0.0] * 3, [0.0] * 3
            low[depth], high[depth] = plane[1], plane[1] + distance
            low[other], high[other] = min(cut), max(cut)
            return low, high
        self.add(how, span, [(q[0] for q in points), (), ()] if depth == 2 else [(), (), ()])
        self.levels[other].update(q[1] for q in points)
        self.levels[depth].update((plane[1], plane[1] + distance))

    def line(self, x, y, z):
        """The spans of material on the line at x with y or z left open (None)."""
        axis = 1 if y is None else 2
        fixed = 3 - axis
        at, solid = (y, z)[fixed - 1], []
        for how, span in self.parts:
            box = span(x, y, z)
            hit = [] if box is None or not box[0][fixed] < at < box[1][fixed] else [(box[0][axis], box[1][axis])]
            if how == 'cut':
                solid = without(solid, hit)
            elif how == 'intersect':
                solid = [(max(a, c), min(b, d)) for a, b in solid for c, d in hit if min(b, d) > max(a, c)]
            else:
                solid = [tuple(s) for s in merge([*solid, *hit])]
        return solid

    def breaks(self, axis, low, high, x=None):
        """Where the outline changes its formula along this axis: levels, cylinder walls, and the walls cut by the two slit faces."""
        out = {low, high} | self.levels[axis] | ({s * r for r, _ in self.rings for s in (-1, 1)} if axis else set())
        for c in self.cylinders:
            own = c['axis'].index(1.0)
            if own != axis:
                o, r = c['origin'], c['radius']
                near = [0.0, 1.0] + ([abs(x - o[0])] if x is not None and own != 0 else [])      # 1.0: half of every slit
                out |= {o[axis] + s * math.sqrt(r * r - h * h) for s in (-1, 1) for h in near if h < r}
        if x is not None:
            out |= {v for other, sides in self.prisms if other == axis for v in sides(x)}
        cuts = sorted(v for v in out if low - 1e-12 <= v <= high + 1e-12)
        return [(p, q) for p, q in zip(cuts, cuts[1:]) if q - p > 1e-9]

    @staticmethod
    def nodes(low, high):
        """(place, weight) of a Gauss sum over the angle of a half circle: as good at a round end of the segment as inside it."""
        half = (high - low) / 2
        return [(low + half * (1 - math.cos(math.pi * (1 + g) / 2)), half * math.sin(math.pi * (1 + g) / 2) * math.pi / 2 * w) for g, w in GAUSS]

    def flat(self, axis, sign, level, across):
        """The flat faces with this outward normal at this level, one per connected piece. `across`: the range the lines are spread over."""
        inside, outside = level - sign * 1e-7, level + sign * 1e-7
        spread = 2 if axis == 0 else 0
        groups, last = [], []
        for left, right in self.breaks(spread, *across, level if axis == 0 else None):
            for t, step in self.nodes(left, right):
                where = {0: (lambda v: (v, None, t)), 1: (lambda v: (t, v, None)), 2: (lambda v: (t, None, v))}[axis]
                row = []
                spans = [s for s in without(self.line(*where(inside)), self.line(*where(outside))) if s[1] - s[0] > 1e-5]
                for i, (a, b) in enumerate(spans):
                    if len(spans) == len(last):              # the lines are far apart: the pieces of a thin ring go by their order
                        touching = [last[i][2]]
                    else:
                        touching = [g for c, d, g in last if min(len(spans), len(last)) == 1 or a < d and c < b]
                    group = touching[0] if touching else [0.0] * 3
                    if not touching:
                        groups.append(group)
                    for g in touching[1:]:
                        if g is not group:
                            group[:] = [u + v for u, v in zip(group, g)]
                            groups[:] = [q for q in groups if q is not g]
                            last = [(c, d, group if q is g else q) for c, d, q in last]
                            row = [(c, d, group if q is g else q) for c, d, q in row]
                    size = (b - a) * step
                    group[:] = [group[0] + size, group[1] + size * t, group[2] + size * (a + b) / 2]
                    row.append((a, b, group))
                last = row
        out = []
        for size, u, v in groups:
            if size > 1e-3:
                c = {0: [level, v / size, u / size], 1: [u / size, level, v / size], 2: [u / size, v / size, level]}[axis]
                normal = [0.0] * 3
                normal[axis] = float(sign)
                out.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': c, 'area': size})
        return out

    def volume(self, box):
        """The material on upright lines, summed over X and Y between the breaks."""
        (x0, y0, _), (x1, y1, _) = box
        return sum(wx * wy * (b - a) for low, high in self.breaks(0, x0, x1) for x, wx in self.nodes(low, high)
                   for left, right in self.breaks(1, y0, y1, x) for y, wy in self.nodes(left, right) for a, b in self.line(x, y, None))


def built(code, **changed):
    """CALCULATED replies of inspect.measure, model.faces, model.edges and model.threads for the recipe. SolidCraft did not make them."""
    design, values, off = parameters(code)
    unknown = set(changed) - set(values)
    assert not unknown, unknown
    solid = Solid(design, values | {k: str(v) for k, v in changed.items()}, off)
    get = lambda name: number((values | {k: str(v) for k, v in changed.items()})[name], {})
    half, front = get('head_b') / 2, -get('tail_e' if design == 'arm' else 'front_e')
    end = get('shoulder_x') + get('length_p' if design == 'arm' else 'length_l')
    box = [front, -half, -half], [end, half, half]
    faces = [{'surface_type': 'cylinder', 'cylinder': c} for c in solid.cylinders]
    for axis, across in ((0, (-half, half)), (1, (front, end)), (2, (front, end))):
        for level in sorted({round(v, 9) + 0.0 for v in solid.levels[axis]}):
            if box[0][axis] - 1e-6 <= level <= box[1][axis] + 1e-6:
                for sign in (-1, 1):
                    faces += solid.flat(axis, sign, level, across)
    edges = [{'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]} for r, x in solid.rings]
    threads = []
    slit = get('slit_w') / 2
    for p, v in solid.threads:
        bore = next(c['params'] for c in RECIPES[design] if c['params'].get('name') == p['name'].replace('Thread', 'Bore'))
        x, y, _ = (number(q, v) for q in bore['base'])
        threads.append({'designation': p['designation'], 'axis': [0, 0, -1], 'axis_point': [x, y, 0], 'start': slit, 'end': half})
    part = GEN.parse(code)
    at = checker.Layout(part)
    tap = next(number(c['params']['diameter'], {}) / 2 for c in RECIPES[design]
               if str(c['params'].get('name')).startswith('TapBore') and c['params']['name'] not in off)
    # The volume is the checker's own sum; test_the_derived_volume compares that sum with the recipe.
    volume = (checker.arm_volume(part, at, tap, (get('groove_w'), get('groove_depth'))) if design == 'arm' else checker.bar_volume(part, at, tap))
    measured = {'bodies': [{'name': 'Main', 'closed': True, 'volume_mm3': volume, 'bbox': {'min': box[0], 'max': box[1]}}]}
    return (measured, faces, edges, threads), solid, box


CACHE = {}


def replies(code):
    if code not in CACHE:
        CACHE[code] = built(code)
    return json.loads(json.dumps(CACHE[code][0]))


def failed(code, reply):
    return [r[1] for r in checker.evaluate(GEN.parse(code), *reply).rows if not r[0]]


def mirrored(reply, axis):
    measured, faces, edges, threads = reply
    turn = lambda p: [-v + 0.0 if i == axis else v for i, v in enumerate(p)]
    for body in measured['bodies']:
        a, b = turn(body['bbox']['min']), turn(body['bbox']['max'])
        body['bbox'] = {'min': [min(p) for p in zip(a, b)], 'max': [max(p) for p in zip(a, b)]}
    for face in faces:
        if 'cylinder' in face:
            face['cylinder']['origin'] = turn(face['cylinder']['origin'])
        else:
            face['centroid'], face['plane_normal'] = turn(face['centroid']), turn(face['plane_normal'])
    for edge in edges:
        for key in edge:
            edge[key] = turn(edge[key])
    for thread in threads:
        thread['axis_point'], thread['axis'] = turn(thread['axis_point']), turn(thread['axis'])
    return reply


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


class Printed(unittest.TestCase):
    def test_the_size_tables(self):
        for design, typed in (('arm', ARM), ('bar', BAR)):
            self.assertEqual(list(cat.SIZES[design]), list(typed))
            for (d, row), screw in zip(typed.items(), SCREWS[design].split()):
                for name, value in row.items():
                    got = cat.SIZES[design][d][name]
                    self.assertEqual(got if got != '' else None, value, f'{design} {d} {name}')
                self.assertEqual(cat.SIZES[design][d]['screw'], screw)

    def test_the_listed_lengths(self):
        for design, typed in (('arm', P), ('bar', L)):
            self.assertEqual({d: cat.lengths(design, d) for d in cat.SIZES[design]}, {d: v.split() for d, v in typed.items()})

    def test_the_offered_sizes(self):
        """SLKA only up to D 30; a dash for BCLA at D 6, 15 and 16."""
        for typ in cat.TYPES:
            want = [d for d in (ARM if typ.endswith('KA') else BAR)
                    if not (typ == 'SLKA' and d == '35') and not (typ == 'BCLA' and d in ('6', '15', '16'))]
            self.assertEqual(cat.offered(typ), want, typ)

    def test_the_size_the_figures_show(self):
        """Each figure is to scale for one size, and sources.toml names it: every drawn letter over the drawn B fits that row."""
        note = re.search(r'D8-25 shows D (\d+) with P (\d+), D30, 35 shows D (\d+) with P (\d+)', (GEN.dir / 'sources.toml').read_text())
        with (GEN.dir / 'data/arm-drawn.csv').open(newline='') as f:
            drawn = {(r['figure'], r['letter']): float(r['drawn_pt']) for r in csv.DictReader(f) if not r['letter'].startswith('groove')}
        for figure, d, p in (('D8-25', *note.groups()[:2]), ('D30-35', *note.groups()[2:])):
            printed = ARM[d] | {'D': float(d), 'P': float(p)}
            self.assertIn(p, P[d].split())
            for (name, letter), length in drawn.items():
                if name == figure:
                    self.assertAlmostEqual(length / drawn[figure, 'B'] * printed['B'] / printed[letter], 1, delta=.01, msg=(figure, letter))

    def test_the_groove_is_the_smallest_scaled_result(self):
        drawn = {}
        with (GEN.dir / 'data/arm-drawn.csv').open(newline='') as f:
            for r in csv.DictReader(f):
                drawn.setdefault((r['figure'], r['direction']), {})[r['letter']] = Decimal(r['drawn_pt'])
        for d, row in ARM.items():
            figure = 'D30-35' if row['S'] else 'D8-25'
            for way, name in (('along', 'groove_w'), ('across', 'groove_depth')):
                lengths = dict(drawn[figure, way])
                groove = lengths.pop(name)
                printed = {k: Decimal(str(v)) for k, v in row.items() if v is not None} | {'D': Decimal(d), 'P': Decimal(P[d].split()[0])}
                want = min(groove * printed[k] / v for k, v in lengths.items()).quantize(Decimal('0.1'), ROUND_FLOOR)
                self.assertEqual(Decimal(str(cat.GROOVES[d][name])), want, f'{d} {name}')

    def test_holes_stay_clear_of_the_bore_and_the_end_faces(self):
        """The areas and volumes of the check count on it."""
        for design, table in (('arm', ARM), ('bar', BAR)):
            for d, r in table.items():
                floor, radius = r['B'] / 2 - r['Z'], float(d) / 2
                self.assertGreater(r['H'] - r['d'] / 2, radius)
                self.assertLess(r['H'] + r['d1'] / 2, r['E'] if design == 'arm' else r['G'])
                near = r['H'] - r['d1'] / 2
                self.assertTrue(near >= radius or math.sqrt(radius ** 2 - near ** 2) < floor, (design, d))
                self.assertGreater(floor, 1)

    def test_the_number_of_codes_the_readme_states(self):
        counts = {t: sum(len(cat.lengths(k['design'], d)) for d in cat.offered(t)) for t, k in cat.TYPES.items()}
        self.assertEqual(list(counts.values()), [24, 24, 24, 21, 16, 16, 10, 16])
        text = (GEN.dir / 'README.md').read_text()
        self.assertIn(f'That is {sum(counts.values())} codes.', text)
        for typ, n in counts.items():
            self.assertRegex(text, rf'\| `{typ}` \|.*\| {n} \|')


def single_changes(commands):
    """The recipe with one parameter per change, as tests/thread_picks.py reads it."""
    out = []
    for c in commands:
        if c['command'] == 'parameters.change':
            out += [{'command': c['command'], 'params': {'name': k, 'expression': v}} for k, v in c['params']['changes'].items()]
        else:
            out.append(c)
    return out


class Shape(unittest.TestCase):
    def test_every_row_makes_the_printed_screws(self):
        for design, table in (('arm', ARM), ('bar', BAR)):
            self.assertEqual(list(config(design)), list(table))
            for d, row in config(design).items():
                m, two = f"M{table[d]['M']:g}", table[d].get('S')
                made = {k[9:] for k, v in row.items() if k.startswith('suppress:') and not v}
                want = {f'TapBore{m}', f'TapThread{m}'}
                if two:
                    want |= {f'TapBore{m}Second', f'TapThread{m}Second', 'ScrewClearanceSecond', 'ScrewCounterboreSecond'}
                self.assertEqual(made, want, d)
                if design == 'arm':
                    self.assertEqual(float(row['param:screw_y']), (two or 0) / 2, d)

    def test_tap_drills_are_the_ones_in_the_data(self):
        for design in RECIPES:
            for c in RECIPES[design]:
                name = str(c['params'].get('name'))
                if name.startswith('TapBore'):
                    self.assertEqual(c['params']['diameter'], float(cat.THREADS[name[8]]['tap_drill']), name)

    def test_thread_picks(self):
        """Every pick lies on the wall of its own bore at that step, with the sizes of the thread's own row; the start side is above the part."""
        for design, count in (('arm', 4), ('bar', 4)):
            commands = single_changes(RECIPES[design])
            self.assertEqual(thread_picks.check_picks(self, commands, design), count)
            for thread, values, live in thread_picks.picks(commands):
                point = thread_picks.pick_of(thread)
                bores = [c['name'] for c in thread_picks.walls(point, live)]
                self.assertEqual(bores, [thread['name'].replace('Thread', 'Bore')])
                self.assertTrue(-values['head_b'] / 2 < point[2] < -values['slit_w'] / 2, thread['name'])
                self.assertEqual(thread['from'], [point[0], point[1], 1000.0])
                row = next(d for d, r in config(design).items() if all(float(v) == values[k[6:]] for k, v in r.items() if k.startswith('param:')))
                self.assertEqual(f"M{(ARM if design == 'arm' else BAR)[row]['M']:g}", thread['designation'])

    def test_the_parameters_are_back_at_their_defaults_after_each_thread(self):
        for design in RECIPES:
            start = defaults(design)
            values = dict(start)
            for c in RECIPES[design]:
                if c['command'] == 'parameters.change':
                    values.update(c['params']['changes'])
            self.assertEqual(values, start)

    def test_every_sample_part_passes_its_check(self):
        for code in SAMPLES:
            with self.subTest(code=code):
                self.assertEqual(failed(code, replies(code)), [])

    def test_the_derived_volume(self):
        """The checker's sum against a sum over the recipe's own solids."""
        for code in ('KLKA30-35', 'BCLB6-25', 'BCLM16-50'):
            replies(code)
            reply, solid, box = CACHE[code]
            volume = reply[0]['bodies'][0]['volume_mm3']
            self.assertLess(abs(solid.volume(box) / volume - 1), 1e-5, code)

    def test_a_volume_that_is_off_fails(self):
        for code in ('MKA10-30', 'BCLM16-50'):
            reply = replies(code)
            reply[0]['bodies'][0]['volume_mm3'] += 1
            self.assertEqual(failed(code, reply), ['volume'])

    def test_swapped_letters_fail(self):
        """Each pair of numbers that is easy to swap, put on the other feature."""
        for code, first, second, rows in (
                ('MKA10-30', 'shoulder_x', 'tail_e', ('E bore axis', 'A + P')),
                ('MKA10-30', 'screw_h', 'tail_e', ('E bore axis',)),
                ('KLKA15-50', 'shoulder_x', 'screw_h', ('A shoulder', 'screw: H')),
                ('MKA35-90', 'clear_d', 'sink_z', ('d clearance', 'Z counterbore')),
                ('BCLB16-70', 'shoulder_x', 'screw_x', ('G back face', 'screw: H')),
                ('BCLB16-70', 'shoulder_x', 'slit_end', ('G back face', 'J closed end')),
                ('BCLB16-70', 'front_e', 'edge_c', ('E bore axis', 'E and C')),
                ('BCLM20-50', 'edge_c', 'bar_c', ('E and C', 'C1 chamfer')),
                ('BCLS12-50', 'bar_d', 'head_b', ('B width', 'D1 outside'))):
            with self.subTest(code=code, swapped=(first, second)):
                values = parameters(code)[1]
                bad = failed(code, built(code, **{first: values[second], second: values[first]})[0])
                for row in rows:
                    self.assertTrue(any(row in name for name in bad), (row, bad))

    def test_p_measured_from_the_bore_axis_fails(self):
        """P starts at the shoulder; the same number from the bore axis leaves the arm too short."""
        for code, name in (('MKA10-30', 'length_p'), ('BCLB16-70', 'length_l')):
            values = parameters(code)[1]
            bad = failed(code, built(code, **{name: float(values[name]) - float(values['shoulder_x'])})[0])
            self.assertTrue(any('free end' in row for row in bad), bad)

    def test_mirror_images(self):
        """Turned upside down or end for end the part fails; front to back it is the same part."""
        for code in ('MKA10-30', 'KLKA30-35', 'BCLB16-70'):
            for axis, passes in ((0, False), (1, True), (2, False)):
                bad = failed(code, mirrored(replies(code), axis))
                self.assertEqual(bad == [], passes, (code, 'XYZ'[axis], bad))
            upside_down = ' '.join(failed(code, mirrored(replies(code), 2)))
            self.assertIn('Z counterbore depth from the top face', upside_down)
            self.assertIn('thread runs out at the bottom face', upside_down)

    def test_a_missing_or_wrong_second_screw_fails(self):
        reply = replies('KLKA30-35')
        reply[3].pop()
        self.assertIn('threads in all', failed('KLKA30-35', reply))
        self.assertTrue(any('S / 2' in row for row in failed('KLKA30-35', built('KLKA30-35', screw_y='9')[0])))

    def test_a_short_thread_or_another_size_fails(self):
        reply = replies('BCLB16-70')
        reply[3][0]['end'] -= 1
        self.assertEqual(failed('BCLB16-70', reply), ['screw: thread runs out at the bottom face, -Z'])
        reply = replies('BCLB16-70')
        reply[3][0]['designation'] = 'M5'
        self.assertEqual(failed('BCLB16-70', reply), ['screw: M'])

    def test_one_chamfer_that_is_missing_fails(self):
        """The top face of a head without its top front chamfer reaches the front face."""
        reply = replies('BCLB16-70')
        top = next(f for f in reply[1] if f.get('plane_normal') == [0, 0, 1] and f['centroid'][2] == 12.5)
        top['area'] += 2 * 25 - 4
        self.assertEqual(failed('BCLB16-70', reply), ['top face area behind C, +Z'])

    def test_unprinted_sizes_are_gaps_and_never_pass(self):
        for code in SAMPLES:
            rows = {r[1]: r for r in checker.evaluate(GEN.parse(code), *replies(code)).rows}
            names = [n for n in rows if n.startswith(('groove', 'tap drill', 'D tolerance', 'D1 tolerance', 'center hole', 'surface', 'material'))]
            self.assertEqual(len(names), 9 if 'KA' in code else 7, code)
            for name in names:
                self.assertEqual(rows[name][0], checker.GAP, name)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_printed_code_and_no_other_length(self):
        count = 0
        for typ, kind in cat.TYPES.items():
            sizes, lengths = (ARM, P) if kind['design'] == 'arm' else (BAR, L)
            for d in [*sizes, '7', '18', '40']:
                for n in ('12', '13', '19', '25', '30', '35', '40', '50', '70', '90', '60'):
                    offered = d in cat.offered(typ) and n in lengths[d].split()
                    code = f'{typ}{d}-{n}'
                    self.assertEqual(self.same(code)[0], code if offered else None)
                    count += offered
        self.assertEqual(count, 151)

    def test_the_reader_passes_the_printed_length_and_limits(self):
        reply = READERS['arm'].parse('SLKA30-50')[0]
        self.assertEqual((reply['configuration'], reply['parameters']['length_p']), ('30', 50.0))
        self.assertEqual((reply['properties']['bore_limits'], reply['properties']['rod_limits']), ('+0.021/0 mm', '-0.007/-0.02 mm'))
        self.assertEqual(reply['properties']['accessories'], '2 hex socket head cap screws CB5-35, not modeled')
        reply = READERS['bar'].parse('BCLM12-50')[0]
        self.assertEqual((reply['configuration'], reply['parameters']['length_l']), ('12', 50.0))
        self.assertEqual(reply['properties']['bore_limits'], '+0.015/0 mm')           # its own table, not the +0.018 of the arm types
        self.assertEqual(reply['properties']['accessories'], '1 hex socket head cap screw M5-10, stainless steel, not modeled')

    def test_a_missing_table_cell_is_named(self):
        reader = rhai_reader.readers(GEN.dir)['arm']
        with mock.patch.dict(reader.tables['sizes'][1]['10'], {'bore_limits': None}):
            answer = reader.parse('MKA10-30')
        self.assertIsNotNone(reader.parse('MKA10-30')[0])
        self.assertEqual(answer, (None, 'a table value the reader needs is missing: sizes/10/bore_limits has no value'))

    def test_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 30)
        for line in lines:
            code, message = line[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_the_near_code_is_named(self):
        for code, near in (('MKA10-30.0', 'order MKA10-30'), ('SLKA35-40', 'KLKA35-40, MKA35-40, ALKA35-40'), ('BCLA6-25', 'BCLB6-25, BCLM6-25, BCLS6-25'),
                           ('MKA1030', 'did you mean MKA10-30?'), ('BCLS640', 'did you mean BCLS6-40?')):
            self.assertIn(near, self.same(code)[1])

    def test_codes_txt_builds_every_size_and_length(self):
        built_ = {(p.design, p.size, f'{p.length:g}') for p in (GEN.parse(c.code) for c in GEN.codes() if c.valid)}
        self.assertEqual(built_, {('arm', d, n) for d, v in P.items() for n in v.split()} | {('bar', d, n) for d, v in L.items() for n in v.split()})
        self.assertEqual({GEN.parse(c.code).part_type for c in GEN.codes() if c.valid}, set(cat.TYPES))

    def test_one_spelling_per_part(self):
        for code in ('mka10-30', 'MKA-10-30', 'MKA 10-30', ' MKA10-30 '):
            self.assertEqual(self.same(code), ('MKA10-30', None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2274)
        for _ in range(900):
            code = (rng.choice([*cat.TYPES, 'KLK', 'bcla']) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice([*ARM, *BAR, '08', '100'])
                    + rng.choice(['-', '-', '-', '', '--', '.']) + rng.choice(['12', '25', '30', '30.0', '50.', '70', '0', '.5', '3000000', '40', '90']) + rng.choice(['', '', '', '-', 'A']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BS0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in SAMPLES:
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in RECIPES:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / f'parametric/{design}/tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        for design in RECIPES:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [])
            names = [c['params']['name'] for c in RECIPES[design] if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            self.assertLessEqual(len(names), 64)
            self.assertNotIn('"Body"', json.dumps(RECIPES[design]))

    def test_the_two_readers_are_one_text(self):
        arm, bar = ((GEN.dir / f'parametric/{d}/generator.rhai').read_text() for d in ('arm', 'bar'))
        self.assertEqual(arm.replace('length_p:', 'length_l:'), bar)

    def test_the_proof_drawing_and_envelope(self):
        proof = GEN.module('proof')
        for code, size in (('MKA10-30', (52, 13)), ('BCLB16-70', (93, 25))):
            spec = proof.drawing(code)
            self.assertEqual(tuple(spec['size_mm']), size)
            self.assertTrue(spec['schematic'])
            build = {'properties': {'bodies': replies(code)[0]['bodies']}}
            for row in proof.dimensions(code, None, None, build):
                self.assertEqual(row['ours'], row['printed'], row['item'])


if __name__ == '__main__':
    unittest.main()
