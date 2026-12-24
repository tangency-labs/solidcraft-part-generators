"""MISUMI corner blind and angled brackets: the printed values, the check (sides, letters, wrong sizes), the recipes and the three code readers."""
import copy
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from runtime.check import label
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.hblcs.frame-bracket')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / f'parametric/{d}/{d}.recipe.json').read_text())['commands'] for d in READERS}
BLIND = ['HBLBCA5', 'HBLBCB5', 'HBLBCA6', 'HBLBCB6']
ANGLED = ['HBL45TS5', 'HBL45TS5-C', 'HBL45TD5', 'HBL135TS5', 'HBL135TS5-C', 'HBL135TD5']
AXES = {'X': [1, 0, 0], 'Y': [0, 1, 0], 'Z': [0, 0, 1]}


def numbers(values):
    out = {}
    for k, v in values.items():
        try:
            out[k] = float(v)
        except ValueError:
            pass
    return out


def at(v, names):
    if isinstance(v, list):
        return [at(x, names) for x in v]
    return float(eval(v, {'__builtins__': {}}, dict(names))) if isinstance(v, str) else float(v)


def defaults(recipe):
    return {c['params']['name']: c['params']['expression'] for c in recipe if c['command'] == 'parameters.add'}


def live(code):
    """(command, parameters) of the features of the recipe that `code` builds, and the numbers they are built with."""
    design = GEN.parse(code).design
    recipe = RECIPES[design]
    row = next(c['params']['values'] for c in recipe if c['command'] == 'config.row'
               and c['params']['name'] == READERS[design].parse(code)[0]['configuration'])
    off = {k.removeprefix('suppress:') for k, v in row.items() if k.startswith('suppress:') and v}
    names = numbers({**defaults(recipe), **{k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')}})
    return [(c['command'], c['params']) for c in recipe if c['params'].get('name') not in off], names


def arc_edge(start, mid, end):
    return {'start': start, 'mid': mid, 'end': end}


def profile(commands, name, names):
    """The closed outline of a sketch: [(start, end, middle or None)] in the sketch plane, and its offset."""
    lines, arcs, offset, inside, plane = [], [], 0.0, False, None
    for kind, p in commands:
        if kind == 'sketch.create':
            inside, plane = p['name'] == name, p['plane'] if p['name'] == name else plane
            offset = at(p.get('offset', '0'), names) if inside else offset
        elif inside and kind == 'sketch.line':
            points = [at(q, names) for q in p['points']]
            lines += [(a, b, None) for a, b in zip(points, points[1:] + (points[:1] if p.get('closed') else []))]
        elif inside and kind == 'sketch.arc.three_point':
            arcs.append((at(p['start'], names), at(p['end'], names), at(p['through'], names)))
    return lines + arcs, offset, plane


def built(code):
    """Measurement, model.faces, model.edges and model.threads of the features for `code`: each feature whole, not trimmed by the others."""
    commands, names = live(code)
    faces, edges, threads, solid, boxes = [], [], [], [], {}

    def flat(normal, points):
        faces.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': [sum(c) / len(points) for c in zip(*points)]})

    for kind, p in commands:
        if kind == 'solid.extrude':
            outline, offset, plane = profile(commands, p['sketch'], names)
            length = at(p['distance'], names)
            put = (lambda q, h: [q[0], q[1], h]) if plane == 'XY' else (lambda q, h: [h, *q])
            stations = (offset, offset + length)
            for a, b, mid in outline:
                for h in stations:
                    edges.append(arc_edge(put(a, h), put(mid or [(x + y) / 2 for x, y in zip(a, b)], h), put(b, h)))
                if mid is None:
                    size = math.dist(a, b)
                    n = [(b[1] - a[1]) / size, (a[0] - b[0]) / size]
                    flat([*n, 0] if plane == 'XY' else [0, *n], [put(q, h) for q in (a, b) for h in stations])
            for h in stations:
                flat([0, 0, 1] if plane == 'XY' else [1, 0, 0], [put(a, h) for a, _, _ in outline])
            if p['operation'] != 'cut':
                solid += [put(q, h) for a, b, mid in outline for q in (a, b) + ((mid,) if mid else ()) for h in stations]
        elif kind == 'solid.box':
            low = at(p['corner'], names)
            high = [a + at(p[k], names) for a, k in zip(low, ('length', 'width', 'height'))]
            boxes[p['name']] = (low, high)
            corners = [[x, y, z] for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])]
            solid += corners
            for i in range(3):
                for side in (low[i], high[i]):
                    flat([int(j == i) for j in range(3)], [c for c in corners if c[i] == side])
                for c in corners:
                    if c[i] == low[i]:
                        other = [high[j] if j == i else c[j] for j in range(3)]
                        edges.append(arc_edge(list(c), [(a + b) / 2 for a, b in zip(c, other)], other))
        elif kind == 'solid.cylinder':
            axis = AXES[p['axis']] if isinstance(p['axis'], str) else p['axis']
            base, height, radius = at(p['base'], names), at(p['height'], names), at(p['diameter'], names) / 2
            faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': list(base), 'axis': list(axis)}})
            across = [0, axis[2], -axis[1]] if abs(axis[0]) < .9 else [0, 1, 0]
            for h in ((1, height - 1) if p['operation'] == 'cut' else (0, height)):          # a drill starts and ends 1 mm outside the part
                c = [b + h * a for b, a in zip(base, axis)]
                one, two = [q - radius * a for q, a in zip(c, across)], [q + radius * a for q, a in zip(c, across)]
                edges.append(arc_edge(one, two, list(one)))
    # where the sides of the narrow part of a leg meet the faces of its wide part
    for name, (low, high) in boxes.items():
        if name.endswith('Wing'):
            core = boxes[name[:-4] + 'Core']
            along = 'XYZ'.index(name[-5]) if name.startswith('Leg') else 2
            through = 2 if along != 2 else 'XYZ'.index(name[-5])
            across = 3 - along - through
            for end in (low[along], high[along]):
                for side in (core[0][across], core[1][across]):
                    for depth in (low[through], high[through]):
                        point = [0.0] * 3
                        point[along], point[across], point[through] = end, side, depth
                        edges.append(arc_edge(point, list(point), list(point)))
    for kind, p in commands:
        if kind == 'solid.thread':
            drill = next(q for k, q in commands if k == 'solid.cylinder' and q['name'] in (p['name'][:-2] + 'Drill', 'BossHole'))
            base, axis = at(drill['base'], names), AXES[drill['axis']]
            i = axis.index(1)
            first = at(p['from'], names)[i]
            low, high = (0, names['thick']) if 'thick' in names else (-names['width'] / 2, names['width'] / 2)
            assert first < low, 'the thread starts at the end `from` is nearest to'
            point = [0.0 if j == i else b for j, b in enumerate(base)]
            threads.append({'axis': list(axis), 'axis_point': point, 'designation': p['designation'], 'start': low, 'end': high})
    box = {'min': [min(c) for c in zip(*solid)], 'max': [max(c) for c in zip(*solid)]}
    return {'bodies': [{'closed': True, 'bbox': box, 'volume_mm3': 1.0}]}, faces, edges, threads


def rows_of(code, change=None, measured=None):
    reply = copy.deepcopy(built(measured or code))
    if change:
        moved(reply, change)
    return checker.evaluate(GEN.parse(code), *reply).rows


def failed(code, change=None, measured=None):
    return [r[1] for r in rows_of(code, change, measured) if label(r[0]) == 'FAIL']


def moved(reply, move):
    """Move every point of a reply by `move`, a rigid map or mirror given as (point -> point); directions follow it."""
    measurement, faces, edges, threads = reply
    zero = move([0.0, 0.0, 0.0])
    turn = lambda v: [a - b for a, b in zip(move(v), zero)]
    for f in faces:
        if 'cylinder' in f:
            f['cylinder'].update(origin=move(f['cylinder']['origin']), axis=turn(f['cylinder']['axis']))
        else:
            f.update(centroid=move(f['centroid']), plane_normal=turn(f['plane_normal']))
    for e in edges:
        e.update({k: move(v) for k, v in e.items()})
    for t in threads:
        t.update(axis_point=move(t['axis_point']), axis=turn(t['axis']))
    box = measurement['bodies'][0]['bbox']
    a, b = move(box['min']), move(box['max'])
    box['min'], box['max'] = [min(p) for p in zip(a, b)], [max(p) for p in zip(a, b)]


def inside(outline, y, z):
    hit = False
    for (a, b), (c, d) in outline:
        if (b > z) != (d > z) and y < a + (z - b) * (c - a) / (d - b):
            hit = not hit
    return hit


class Printed(unittest.TestCase):
    def test_blind_corners_as_printed(self):
        """2019 US p.2703 (5 series) and p.2750 (6 series)."""
        keys = ('plate', 'thick', 'corner_r', 'core_w', 'wing_w', 'wing_z', 'wing_h', 'gap', 'wing_len', 'hole_end', 'thread')
        self.assertEqual({k: tuple(r[x] for x in keys) for k, r in cat.BLIND.items()},
                         {'5': (20, 5, 1, 5.3, 9, 2, 1.5, 3, 12, 6, 'M4'), '6': (30, 5, 1, 7.4, 15, 2, 3, 5, 20, 10, 'M6')})
        self.assertEqual(1.5 + 1.5 + 2, cat.BLIND['5']['thick'])
        self.assertEqual(3 + 2, cat.BLIND['6']['thick'])

    def test_angled_brackets_as_printed(self):
        """2019 US p.2702."""
        keys = ('arm', 'hole_at', 'arm_t', 'hole_d', 'flat', 'boss_at', 'core_d', 'width', 'edge', 'pitch')
        self.assertEqual({k: tuple(r[x] for x in keys) for k, r in cat.ANGLE.items()}, {
            '45S': (80, 70, 9, 5.5, None, 12, 4.2, 14, None, None), '45D': (80, 70, 9, 5.5, None, 12, 4.2, 34, 7, 20),
            '135S': (70, 60, 9, 5.5, 20, 12, 4.2, 14, None, None), '135D': (70, 60, 9, 5.5, 20, 12, 4.2, 34, 7, 20)})

    def test_table_values_as_printed(self):
        self.assertEqual({k: (r['mass_g'], r['screw'], r['screw_qty'], r['load_n']) for k, r in cat.TYPES.items() if not k.startswith('S')}, {
            'HBLBCA5': (21, 'M4 x 5', 2, 196), 'HBLBCB5': (26, 'M4 x 5', 4, 620), 'HBLBCA6': (53, 'M6 x 8', 2, 500),
            'HBLBCB6': (71, 'M6 x 8', 4, 1000), 'HBL45TS5': (41, 'CBM5-14', 2, 833), 'HBL45TD5': (100, 'CBM5-14', 4, 1470),
            'HBL135TS5': (48, 'CBM5-14', 2, 833), 'HBL135TD5': (118, 'CBM5-14', 4, 1470)})


class Shape(unittest.TestCase):
    def area(self, code):
        """Section of an angled bracket in mm2, its cuts and webs in the order of the recipe, holes across the arms left out."""
        commands, names = live(code)
        steps = []
        for kind, p in commands:
            if kind == 'solid.extrude':
                outline = profile(commands, p['sketch'], names)[0]
                flat = []
                for a, b, mid in outline:
                    flat += [(a, mid), (mid, b)] if mid else [(a, b)]
                steps.append((p['operation'] != 'cut', lambda y, z, o=flat: inside(o, y, z)))
            elif kind == 'solid.cylinder' and p['axis'] == 'X':
                _, y0, z0 = at(p['base'], names)
                r = at(p['diameter'], names) / 2
                steps.append((p['operation'] != 'cut', lambda y, z, y0=y0, z0=z0, r=r: math.hypot(y - y0, z - z0) < r))
        step, count = .5, 0
        for i in range(-110, 170):
            for j in range(0, 170):
                y, z, filled = (i + .5) * step, (j + .5) * step, False
                for add, shape in steps:
                    if filled != add and shape(y, z):
                        filled = add
                count += filled
        return count * step * step

    def test_the_section_agrees_with_the_printed_mass(self):
        """At about 2.7 g/cm3 the mass of the 34 mm type, whose holes matter least, gives the section within a tenth: no pocket or web is lost."""
        for code in ('HBL45TD5', 'HBL135TD5'):
            row = cat.ANGLE[GEN.parse(code).size]
            holes = 4 * math.pi / 4 * row['hole_d'] ** 2 * row['arm_t']
            mass = (self.area(code) * row['width'] - holes) * 2.7 / 1000
            self.assertAlmostEqual(mass / cat.TYPES[code]['mass_g'], 1, delta=.1, msg=code)

    def test_the_outline_and_the_pocket_are_simple(self):
        """No side of a sketch crosses another, and the pocket stays inside the bracket."""
        def cross(p, q, r, s):
            side = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            return side(p, q, r) * side(p, q, s) < -1e-9 and side(r, s, p) * side(r, s, q) < -1e-9
        for code in ('HBL45TS5', 'HBL135TS5'):
            commands, names = live(code)
            outer = [(a, b) for a, b, _ in profile(commands, 'BracketSection', names)[0]]
            for name in [p['name'] for k, p in commands if k == 'sketch.create']:
                sides = [(a, b) for a, b, _ in profile(commands, name, names)[0]]
                self.assertFalse([1 for i, s in enumerate(sides) for t in sides[:i] if cross(*s, *t)], (code, name))
                if name != 'BracketSection':
                    self.assertFalse([1 for s in sides for t in outer if cross(*s, *t)], (code, name))
                    self.assertTrue(all(inside(outer, *a) for a, _ in sides), (code, name))


class Check(unittest.TestCase):
    def test_the_recess_is_named_on_the_face_the_uprights_stand_on(self):
        """The drawings show it on the face the uprights rise from, against the end of the post: not the outer face at z = 0."""
        names = [r[1] for r in rows_of('HBLBCA6')]
        self.assertIn('recess in the inner face of the plate', names)
        self.assertNotIn('recess in the outer face of the plate', names)

    def test_every_bracket_passes(self):
        for code in BLIND + ['S' + c for c in BLIND] + ANGLED + ['HBL45TD5-SSP']:
            self.assertEqual(failed(code), [], code)

    def test_another_bracket_fails(self):
        for code, other in (('HBLBCA5', 'HBLBCB5'), ('HBLBCB5', 'HBLBCA5'), ('HBLBCA6', 'HBLBCA5'), ('HBLBCB5', 'HBLBCB6'), ('HBL45TS5', 'HBL45TD5'),
                            ('HBL135TD5', 'HBL135TS5'), ('HBL45TS5', 'HBL135TS5'), ('HBL135TS5', 'HBL45TS5'), ('HBL45TS5-C', 'HBL45TS5'), ('HBL135TS5', 'HBL135TS5-C')):
            self.assertTrue(failed(code, measured=other), (code, other))

    def test_mirrored_corner_brackets_fail(self):
        for code in BLIND:
            size = cat.BLIND[code[-1]]['plate']
            self.assertIn('outer face of the plate at z = 0', failed(code, lambda p: [p[0], p[1], -p[2]]), code)
            self.assertTrue(failed(code, lambda p: [p[0], p[1], 5 - p[2]]), code)
            self.assertIn('plate edge at x = 0', failed(code, lambda p: [size - p[0], p[1], p[2]]), code)
            self.assertTrue(failed(code, lambda p: [p[2], p[1], p[0]]), code)

    def test_corner_brackets_are_their_own_mirror_left_to_right(self):
        for code in BLIND:
            size = cat.BLIND[code[-1]]['plate']
            flip = (lambda p: [p[0], size - p[1], p[2]]) if 'BCA' in code else (lambda p: [p[1], p[0], p[2]])
            self.assertEqual(failed(code, flip), [], code)

    def test_a_section_with_the_narrow_part_inside_fails(self):
        """Every leg turned over in its own place: the wide part lies at the wrong face."""
        for code in BLIND:
            size = cat.BLIND[code[-1]]
            def turned(p, size=size):
                if p[0] > size['plate'] + 1:
                    return [p[0], p[1], 5 - p[2]]
                return p
            reply = built(code)
            for e in reply[2]:
                e.update({k: turned(v) for k, v in e.items()})
            names = [r[1] for r in checker.evaluate(GEN.parse(code), *reply).rows if label(r[0]) == 'FAIL']
            self.assertTrue([n for n in names if n.startswith('leg X: section')], code)
            self.assertFalse([n for n in names if n.startswith('upright X')], code)

    def test_an_upright_on_the_wrong_edge_fails(self):
        """The upright above the horizontal leg instead of opposite to it."""
        for code in ('HBLBCA5', 'HBLBCA6'):
            size, reply = cat.BLIND[code[-1]], built(code)
            for e in reply[2]:
                if max(e['start'][2], e['end'][2]) > size['thick'] + .01:
                    e.update({k: [size['plate'] - v[0], v[1], v[2]] for k, v in e.items()})
            names = [r[1] for r in checker.evaluate(GEN.parse(code), *reply).rows if label(r[0]) == 'FAIL']
            self.assertTrue([n for n in names if n.startswith('upright X')], code)

    def test_mirrored_and_turned_angled_brackets_fail(self):
        for code in ANGLED:
            self.assertEqual(failed(code, lambda p: [-p[0], p[1], p[2]]), [], 'symmetric across the width')
            for name, move in (('front to back', lambda p: [p[0], -p[1], p[2]]), ('up and down', lambda p: [p[0], p[1], -p[2]]),
                               ('arms swapped', lambda p: [p[0], p[2], p[1]])):
                self.assertTrue(failed(code, move), (code, name))

    def swapped(self, code, table, key, changes):
        row = table[key]
        old = dict(row)
        try:
            row.update(changes)
            return failed(code)
        finally:
            row.clear()
            row.update(old)

    def test_swapped_letters_fail(self):
        for code, table, key, pairs in (
                ('HBLBCB5', cat.BLIND, '5', (('core_w', 'wing_w'), ('wing_z', 'wing_h'), ('gap', 'hole_end'), ('wing_len', 'hole_end'), ('gap', 'thick'))),
                ('HBLBCB6', cat.BLIND, '6', (('core_w', 'wing_w'), ('wing_z', 'wing_h'), ('gap', 'hole_end'), ('wing_len', 'hole_end'), ('plate', 'wing_len'))),
                ('HBL45TD5', cat.ANGLE, '45D', (('arm', 'hole_at'), ('arm_t', 'boss_at'), ('hole_d', 'core_d'), ('edge', 'pitch'))),
                ('HBL135TD5', cat.ANGLE, '135D', (('arm', 'hole_at'), ('arm_t', 'boss_at'), ('hole_d', 'core_d'), ('edge', 'pitch'), ('flat', 'boss_at')))):
            for a, b in pairs:
                self.assertTrue(self.swapped(code, table, key, {a: table[key][b], b: table[key][a]}), (code, a, b))

    def test_every_printed_value_is_checked(self):
        """One value of the catalog row changed by 0.1: some row fails, for each value of each row."""
        for code, table, key in [(c, cat.BLIND, c[-1]) for c in BLIND] + [(c, cat.ANGLE, GEN.parse(c).size) for c in ANGLED]:
            for column, value in table[key].items():
                if isinstance(value, (int, float)) and column not in ('drill', 'neck_h'):
                    self.assertTrue(self.swapped(code, table, key, {column: value + .1}), (code, column))

    def test_the_arms_start_at_the_round_corner_only_at_45_degrees(self):
        """The round corner is scaled: its radius moves nothing that is printed, and never fails."""
        for code, distance in (('HBL45TS5', 80), ('HBL135TS5', 70)):
            commands, names = live(code)
            ends = [a for a, _, _ in profile(commands, 'BracketSection', names)[0]]
            self.assertAlmostEqual(max(p[0] for p in ends), distance, places=6)
            sharp = min(p[0] for p in ends if abs(p[1]) < 1e-9)
            self.assertAlmostEqual(sharp - names['nose_r'] * (2.41421356 - 1.41421356 if '45T' in code else .41421356), 0, places=6)

    def test_threads(self):
        for change, words in ((lambda t: t.update(designation='M5'), 'thread'), (lambda t: t.update(end=t['end'] - 1), 'thread through the leg')):
            reply = built('HBLBCB6')
            change(reply[3][2])
            names = [r[1] for r in checker.evaluate(GEN.parse('HBLBCB6'), *reply).rows if label(r[0]) == 'FAIL']
            self.assertTrue(names and all(n.startswith('leg Y') and words in n for n in names), names)
        reply = built('HBL45TS5-C')
        reply[3][0]['end'] -= 1
        self.assertEqual([r[1] for r in checker.evaluate(GEN.parse('HBL45TS5-C'), *reply).rows if label(r[0]) == 'FAIL'], ['C: thread to the +X side face'])

    def test_what_is_not_printed_is_a_gap(self):
        for code, words in (('HBLBCA5', ('tap drill', 'recess', 'middle of the leg along the plate edge', 'mass')),
                            ('HBL45TS5', ('radius of the round', 'wall', 'strut', 'screw boss', 'hole across the width', 'mass')),
                            ('HBL135TD5', ('radius of the round', 'wall', 'diagonal: thickness', 'screw boss', 'webs', 'mass'))):
            gaps = [r[1] for r in rows_of(code) if label(r[0]) == 'GAP']
            for word in words:
                self.assertTrue([n for n in gaps if word in n], (code, word))


class Recipes(unittest.TestCase):
    def test_threads_are_picked_on_a_wall_that_exists(self):
        """The pick lies on the drill wall inside the leg or the boss, with the sizes of that thread set; afterwards the defaults are back."""
        count = 0
        for design, recipe in RECIPES.items():
            start = numbers(defaults(recipe))
            now, drills = dict(start), {}
            for c in recipe:
                p = c['params']
                if c['command'] == 'parameters.change':
                    now[p['name']] = float(p['expression'])
                elif c['command'] == 'solid.cylinder':
                    drills[p['name']] = p
                elif c['command'] == 'solid.thread':
                    count += 1
                    drill = drills['BossHole' if p['name'] == 'CoverThread' else p['name'][:-2] + 'Drill']
                    i, base = 'XYZ'.index(drill['axis']), at(drill['base'], now)
                    point, first = p['faces'][0]['point'], p['from']
                    self.assertTrue(all(type(v) in (int, float) for v in point + first))
                    self.assertAlmostEqual(math.dist([v for j, v in enumerate(point) if j != i], [v for j, v in enumerate(base) if j != i]),
                                           at(drill['diameter'], now) / 2, places=3)
                    low, high = (0, now['thick']) if 'thick' in now else (-now['width'] / 2, now['width'] / 2)
                    self.assertTrue(low < point[i] < high)
                    self.assertEqual(first[i], -100)
                    if p['name'].endswith('M6'):
                        self.assertEqual({k: now[k] for k in ('plate', 'gap', 'wing_len', 'hole_end', 'drill')},
                                         {'plate': 30, 'gap': 5, 'wing_len': 20, 'hole_end': 10, 'drill': 5})
            self.assertEqual(now, start, design)
        self.assertEqual(count, 4 + 4 + 1 + 1)

    def test_each_row_has_the_threads_of_its_size(self):
        for code, size, legs in (('HBLBCA5', 'M4', 2), ('HBLBCB5', 'M4', 4), ('HBLBCA6', 'M6', 2), ('HBLBCB6', 'M6', 4), ('HBL45TS5', '', 0),
                                 ('HBL45TS5-C', 'M5', 1), ('HBL45TD5', '', 0), ('HBL135TS5-C', 'M5', 1)):
            self.assertEqual([p['designation'] for k, p in live(code)[0] if k == 'solid.thread'], [size] * legs, code)


class Codes(unittest.TestCase):
    REFUSED = {
        'HBLBCA': 'HBLBCA: did you mean HBLBCA5 or HBLBCA6?',
        'SHBLBCB': 'SHBLBCB: did you mean SHBLBCB5 or SHBLBCB6?',
        'HBLBC5': 'HBLBC5: did you mean HBLBCA5 or HBLBCB5?',
        'HBLBCA-5': 'HBLBCA-5: did you mean HBLBCA5?',
        'HBLBC-A5': 'HBLBC-A5: did you mean HBLBCA5?',
        'HBLBCA8': 'HBLBCA8 is not in the tables of these catalog pages; HBLBCA is printed as HBLBCA5 and HBLBCA6',
        'HBLBCB5-SET': 'no alteration is printed for HBLBCB5',
        'HBLCS5-B': 'the corner bracket set HBLCS5-B (2019 US catalog p.2703) is not made',
        'HBLCS5': 'the corner bracket set HBLCS5-B (2019 US catalog p.2703) is not made',
        'HBLCS6-B': 'the corner bracket set HBLCS6-B (2019 US catalog p.2750) is not made',
        'HBLCD5-S': 'the corner bracket set HBLCD5-S (2019 US catalog p.2703) is not made',
        'HBLCD6-S': 'the corner bracket set HBLCD6-S (2019 US catalog p.2750) is not made',
        'HBLCS8-B': '`HBLCS8-B` is not an ordering code',
        'HBL45TS': 'HBL45TS: did you mean HBL45TS5?',
        'HBL45TS-SET': 'HBL45TS-SET: did you mean HBL45TS5-SET?',
        'HBL45T5': 'HBL45T5: did you mean HBL45TS5 or HBL45TD5?',
        'HBL45TS5SET': 'HBL45TS5SET: did you mean HBL45TS5-SET?',
        'HBL45TS6': 'HBL45TS6 is not in the tables of these catalog pages; HBL45TS is printed as HBL45TS5',
        'HBL45TD5-C': 'C is not one printed alteration code of HBL45TD5',
        'HBL135TD5-C': 'C is not one printed alteration code of HBL135TD5',
        'HBL45TS5-C-SET': 'C-SET is not one printed alteration code of HBL45TS5',
        'HBL45TS5-Z5': 'Z5 is not one printed alteration code of HBL45TS5',
        'HBL135TS5-Z5': 'not their diameters or depth, so Z5 is not made',
        'HBL135TD5-Z5': 'not their diameters or depth, so Z5 is not made',
        'HBL135TS-Z5': 'HBL135TS-Z5 is not in the tables of these catalog pages',
        'HBL135TX5': '`HBL135TX5` is not an ordering code',
    }

    def test_refusals_give_the_same_words(self):
        for code, words in self.REFUSED.items():
            with self.assertRaises(ValueError, msg=code) as python:
                GEN.parse(code)
            self.assertIn(words, str(python.exception), code)
            self.assertEqual(rhai_reader.read(GEN.dir, code), (None, str(python.exception)), code)

    def test_every_printed_code_reads_alike(self):
        codes = [b + (f'-{a}' if a else '') for b, t in cat.TYPES.items() for a in [''] + [x for x in t['alts'].split('|') if x]]
        self.assertEqual(len(codes), 8 + 4 * 7 + 2)
        for code in codes + ['hbl45ts5-c', 'HBL45T_S5', 'HBLBC A6']:
            part = GEN.parse(code)
            design, message = rhai_reader.read(GEN.dir, code)
            self.assertEqual(design, part.design, message)
            reply = READERS[design].parse(code)[0]
            self.assertEqual(reply['properties']['part_number'], part.code)
            self.assertEqual(reply['configuration'], cat.TYPES[part.key]['config'] + ('-C' if part.alteration == 'C' else ''))
            self.assertEqual((reply['parameters']['part_type'], reply['parameters']['alt_code']), (part.key, part.alteration or 'NONE'))

    def test_order_options_are_refused(self):
        with self.assertRaises(ValueError):
            GEN.parse('HBLBCA5', length='20')


if __name__ == '__main__':
    unittest.main()
