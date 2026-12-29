"""MISUMI ball rollers and units: the printed values, the check on the recipe's own shape, the two code readers."""
import copy
import csv
import dataclasses
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.bch.ball-roller'
from runtime.check import label

GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
CODES = ('BCHG24 BCHO32 BCHT42 BCHW20 BCHW26 BCHY69 BCHC40 BCHE55 BCHH50 '
         'BUHL200 BUHL400 BUHL600 BUHA200 BUHA400 BUHA600').split()

# 2019 US p.1201, typed from the page a second time.
PRINTED = {
    'BCHG24': dict(d=15.875, top=20.5, F1=4, stud_len=12, thread='M6', core_d=24),
    'BCHO32': dict(d=19.05, top=26, F1=4, stud_len=20, thread='M8', core_d=32),
    'BCHT42': dict(d=25.4, top=42, F1=7.4, stud_len=21, thread='M10', core_d=42, nose_d=31.3),
    'BCHW20': dict(d=11.113, top=17.2, core_len=13.4, stand=2.8, core_d=20, nose_d=13),
    'BCHW26': dict(d=15.875, top=23.6, core_len=17.5, stand=3.7, core_d=25.8, nose_d=17.5),
    'BCHY69': dict(d=25.4, top=31, core_len=17, stand=7.5, flange_d=69, core_d=42, nose_d=29.5, P=56),
    'BCHC40': dict(d=15.875, top=10.2, F1=4, F2=3.4, flange_d=41.3, nose_d=22, hole_pitch=30, B=24, dome_h=9.1, hole_d=3.5),
    'BCHE55': dict(d=25.4, top=14.6, F1=7.3, F2=4, flange_d=55.5, nose_d=32.5, hole_pitch=45.5, B=36, dome_h=15.2, hole_d=4.5),
    'BCHH50': dict(d=25.4, top=35, F1=7.3, stud_len=20, thread='M8', flange_d=50, core_d=44, nose_d=32),
}


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return rhai_reader.readers(GEN.dir)[design].parse(code)[0]['properties']['part_number'], None


def built(code):
    """What SolidCraft measures, calculated from the recipe's own features with the row the reader picks."""
    part = GEN.parse(code)
    commands = recipe(part.design)
    reply = rhai_reader.readers(GEN.dir)[part.design].parse(code)[0]
    row = next(c['params'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    space = {'sqrt': math.sqrt}
    at = lambda v: float(eval(v, {'__builtins__': {}}, space)) if isinstance(v, str) else float(v)
    for c in commands:
        if c['command'] == 'parameters.add' and c['params']['unit'] == 'mm':
            name = c['params']['name']
            space[name] = at(row['values'].get('param:' + name, c['params']['expression']))
    bodies, faces, edges, threads, sketches, sketch = {}, {}, {}, [], {}, None

    def grow(body, low, high):
        box = bodies.setdefault(body, {'name': body, 'closed': True, 'bbox': {'min': list(low), 'max': list(high)}})['bbox']
        box['min'] = [min(a, b) for a, b in zip(box['min'], low)]
        box['max'] = [max(a, b) for a, b in zip(box['max'], high)]
        faces.setdefault(body, [])
        edges.setdefault(body, [])

    def circle(body, axis, where, centre, radius):
        others = [i for i in range(3) if i != axis]
        found = []
        for angle in (0, math.pi / 2, math.pi):
            p = [0.0, 0.0, 0.0]
            p[axis] = where
            p[others[0]] = centre[0] + radius * math.cos(angle)
            p[others[1]] = centre[1] + radius * math.sin(angle)
            found.append(p)
        edges.setdefault(body, []).append(dict(zip(('start', 'mid', 'end'), found)))

    def plane(body, axis, way, value):
        centroid, normal = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
        centroid[axis], normal[axis] = value, way
        faces.setdefault(body, []).append({'plane_normal': normal, 'centroid': centroid})

    solids, cuts, balls = [], [], {}
    for command in commands:
        kind, p = command['command'], command['params']
        name = p.get('name')
        if name in off:
            continue
        body = p.get('body_name') or (p.get('targets') or [None])[0]
        if kind == 'sketch.create':
            sketch = sketches[name] = {'plane': p['plane'], 'offset': at(p.get('offset', 0)), 'points': []}
        if kind == 'sketch.line':
            sketch['points'] += [[at(u), at(v)] for u, v in (x for x in p['points'] if isinstance(x, list))]
        if kind == 'solid.cylinder':
            axis = 'XYZ'.index(p['axis'])
            base = [at(v) for v in p['base']]
            entry = (body, axis, [base[i] for i in range(3) if i != axis], at(p['diameter']) / 2, base[axis],
                     base[axis] + at(p['height']), name)
            (cuts if p['operation'] == 'cut' else solids).append(entry)
        if kind == 'solid.sphere':
            centre, radius = [at(v) for v in p['center']], at(p['radius'])
            if p['operation'] == 'new':
                grow(body, [c - radius for c in centre], [c + radius for c in centre])
            else:
                balls.setdefault(body, []).append((centre, radius))
        if kind == 'solid.box':
            corner = [at(v) for v in p['corner']]
            far = [corner[0] + at(p['length']), corner[1] + at(p['width']), corner[2] + at(p['height'])]
            if p['operation'] == 'new':
                grow(body, corner, far)
            else:
                plane(body, 0, -1.0, far[0])
                plane(body, 1, 1.0, corner[1])
                plane(body, 1, -1.0, far[1])
        if kind == 'solid.extrude':
            flat = sketches[list(sketches)[-1]]
            low, deep = flat['offset'], at(p['distance'])
            u, v = [x[0] for x in flat['points']], [x[1] for x in flat['points']]
            if flat['plane'] == 'XY':
                grow(body, (min(u), min(v), low), (max(u), max(v), low + deep))
            else:
                grow(body, (low, min(u), min(v)), (low + deep, max(u), max(v)))
                solids.append((body, 0, None, None, low, low + deep, name))
        if kind == 'solid.revolve':
            points = sketches[p['sketch']]['points']
            radius = max(v for _, v in points)
            behind = -at('dome_h')
            grow(body, (behind, -radius, -radius), (0, radius, radius))
            circle(body, 0, 0.0, (0, 0), radius)
        if kind == 'solid.thread':
            _, axis, centre, _, start, end, _ = next(s for s in solids if s[6] == name.replace('Tap', 'Stud'))       # extent full: the whole stud
            along, line = [0.0] * 3, [0.0] * 3
            along[axis] = 1.0
            for i, c in zip([i for i in range(3) if i != axis], centre):
                line[i] = c
            threads.append({'designation': p['designation'], 'axis': along, 'axis_point': line, 'start': start, 'end': end})
    for body, axis, centre, radius, start, end, _ in solids:
        if radius is None:
            continue
        others = [i for i in range(3) if i != axis]
        low, high = [0.0] * 3, [0.0] * 3
        low[axis], high[axis] = start, end
        for i, c in zip(others, centre):
            low[i], high[i] = c - radius, c + radius
        grow(body, low, high)
    # edges of the joined cylinders: an end that lies inside another solid of the same body has no edge
    for body, axis, centre, radius, start, end, _ in solids:
        if radius is None:
            continue
        for where, step in ((start, -1), (end, 1)):
            probe = where + step * 1e-4
            inner = where - step * 1e-4
            covered = any(o[0] == body and o[1] == axis and o[4] <= probe <= o[5] and (o[3] == radius
                          or (o[3] is None or o[3] > radius) and o[4] <= inner <= o[5]) and (o[2] is None or o[2] == centre) for o in solids)
            flush = step == -1 and any(o[0] == body and o[3] is None and o[4] == where for o in solids)    # one face with the flange
            if not covered and not flush:
                circle(body, axis, where, centre, radius)
            elif flush:                                                             # the edge is where it leaves the flange
                circle(body, axis, max(o[5] for o in solids if o[0] == body and o[3] is None), centre, radius)
    for body, axis, centre, radius, start, end, _ in cuts:
        box = bodies[body]['bbox']
        low, high = max(start, box['min'][axis]), min(end, box['max'][axis])
        if axis == 0:                                   # a mounting hole goes through the flange only
            flat = [o for o in solids if o[0] == body and o[4] == 0 and (o[3] is None or o[3] > 20)]
            high = min(high, min(o[5] for o in flat))
            low = 0.0
        outer = [c for c in cuts if c[0] == body and c[2] == centre and c[3] > radius]
        for c in outer:
            high = min(high, c[4])
        for where in (low, high):
            circle(body, axis, where, centre, radius)
        direction = [0.0, 0.0, 0.0]
        direction[axis] = 1.0
        origin = [0.0, 0.0, 0.0]
        for i, c in zip([i for i in range(3) if i != axis], centre):
            origin[i] = c
        faces[body].append({'cylinder': {'radius': radius, 'axis': direction, 'origin': origin}})
    # the seat: the ball's circle in the face it stands out of
    for body, found in balls.items():
        for centre, radius in found:
            if part.design.startswith('unit'):
                continue
            face = bodies[body]['bbox']['max'][0]
            circle(body, 0, face, (0, 0), math.sqrt(radius ** 2 - (face - centre[0]) ** 2))
    return {'bodies': list(bodies.values())}, faces, edges, threads


def failures(part, shape):
    return [r[1] for r in checker.evaluate(part, *shape).rows if not r[0]]


def changed(part, name, value):
    return dataclasses.replace(part, values={**part.values, name: value})


def mirrored(shape):
    """The same part turned end for end along X."""
    measurement, faces, edges, threads = copy.deepcopy(shape)
    for body in measurement['bodies']:
        box = body['bbox']
        box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
    for group in faces.values():
        for face in group:
            if 'centroid' in face:
                face['centroid'][0] *= -1
                face['plane_normal'][0] *= -1
            else:
                face['cylinder']['origin'][0] *= -1
    for group in edges.values():
        for edge in group:
            for point in edge.values():
                point[0] *= -1
    for thread in threads:
        for key in ('axis', 'axis_point'):
            thread[key][0] *= -1
    return measurement, faces, edges, threads


class Data(unittest.TestCase):
    def test_scaled_lengths(self):
        # The smallest result over every printed length in the same direction, rounded down to 0.1 mm.
        self.assertEqual(cat.SCALED, {'T_body': 30.5, 'Y_flange_t': 1.7, 'Y_hole': 5.3, 'Y_width': 50.0, 'H_flange_t': 5.5})

    def test_every_letter_as_printed(self):
        for code, values in PRINTED.items():
            part = GEN.parse(code)
            for letter, value in values.items():
                self.assertEqual(part.values[letter], value, (code, letter))

    def test_the_units_add_up_to_the_printed_height(self):
        for code in ('BUHL200', 'BUHA600'):
            part = GEN.parse(code)
            over = part.H if part.part_type == 'BUHL' else part.flange_t
            self.assertAlmostEqual(part.height + over + part.stand, part.overall)

    def test_rollers_and_holes_of_each_length(self):
        for length, count, holes in ((200, 4, [50, 150]), (400, 8, [50, 200, 350]), (600, 12, [50, 200, 400, 550])):
            part = GEN.parse(f'BUHA{length}')
            self.assertEqual((part.rollers, part.holes), (count, holes))

    def test_materials_file_has_every_type(self):
        with (GEN.dir / 'data/types.csv').open(newline='') as f:
            self.assertEqual({r['key'] for r in csv.DictReader(f)}, set(cat.DESIGNS))


class Shape(unittest.TestCase):
    def test_every_code_passes(self):
        for code in CODES:
            self.assertEqual(failures(GEN.parse(code), built(code)), [], code)

    def test_wrong_values_fail(self):
        for code in CODES:
            part, shape = GEN.parse(code), built(code)
            names = ('d', 'top', 'F1', 'F2', 'stand', 'stud_len', 'core_d', 'core_len', 'nose_d', 'flange_d', 'flange_t', 'flange_w',
                     'hole_d', 'P', 'hole_pitch', 'B', 'dome_h', 'L', 'overall', 'width', 'height', 'bore', 'hole_span', 'cbore_d',
                     'cbore_depth', 'S', 'H', 'body_d', 'body_len')
            for name in names:
                value = part.values.get(name)
                unprinted = {'BCHT': ('core_len',), 'BCHY': ('flange_t', 'flange_w', 'hole_d')}.get(part.part_type, ())
                if not value or name in unprinted or (name == 'core_len' and part.design == 'stud-roller'):
                    continue
                self.assertNotEqual(failures(changed(part, name, value + 0.05), shape), [], (code, name))

    def test_a_scaled_size_is_never_compared(self):
        for code, name in (('BCHT42', 'core_len'), ('BCHY69', 'flange_t'), ('BCHY69', 'flange_w'), ('BCHY69', 'hole_d')):
            part = GEN.parse(code)
            self.assertEqual(failures(changed(part, name, part.values[name] + 0.05), built(code)), [], (code, name))
        for code in ('BCHT42', 'BCHH50', 'BCHY69'):
            rows = checker.evaluate(GEN.parse(code), *built(code)).rows
            gaps = {r[1]: r[2] for r in rows if label(r[0]) == 'GAP'}
            for name in checker.SCALED[GEN.parse(code).part_type]:
                self.assertEqual(gaps[name], 'not printed', (code, name))

    def test_swapped_letters_fail(self):
        for code, pairs in (('BCHG24', (('F1', 'stud_len'), ('top', 'core_d'))), ('BCHT42', (('core_d', 'nose_d'), ('top', 'stud_len'))),
                            ('BCHH50', (('core_d', 'flange_d'), ('nose_d', 'core_d'))), ('BCHW20', (('core_d', 'nose_d'),)),
                            ('BCHY69', (('core_d', 'nose_d'), ('P', 'flange_d'))),
                            ('BCHC40', (('F1', 'F2'), ('B', 'nose_d'), ('top', 'dome_h'), ('hole_pitch', 'flange_d'))),
                            ('BUHL400', (('S', 'H'), ('height', 'width'))), ('BUHA200', (('body_d', 'flange_d'),))):
            part, shape = GEN.parse(code), built(code)
            for a, b in pairs:
                wrong = changed(changed(part, a, part.values[b]), b, part.values[a])
                self.assertNotEqual(failures(wrong, shape), [], (code, a, b))

    def test_a_stud_thread_that_stops_short_fails(self):
        """The reach of the thread and M at the root are our drawing (the relief is left out): right, GAP rows and never a PASS."""
        for code, name in (('BCHG24', 'stud'), ('BCHO32', 'stud'), ('BCHT42', 'stud'), ('BCHH50', 'stud'), ('BUHL200', 'roller 3, stud')):
            part, (measurement, faces, edges, threads) = GEN.parse(code), built(code)
            reach, root = f'{name}: thread from the free end to the root', f'{name}: M diameter at the root'
            verdict = {r[1]: label(r[0]) for r in checker.evaluate(part, measurement, faces, edges, threads).rows}
            self.assertEqual((verdict[reach], verdict[root], verdict[f'{name}: M diameter at the free end']), ('GAP', 'GAP', 'PASS'), code)
            at = 2 if code == 'BUHL200' else 0
            low, high = threads[at]['start'], threads[at]['end']
            for start, end in ((low, low + .1), (high - .1, high), (low, high - 1), (low + 1, high), (low, high + 1)):
                cut = copy.deepcopy(threads)
                cut[at].update(start=start, end=end)
                self.assertEqual(failures(part, (measurement, faces, edges, cut)), [reach], (code, start, end))
            beside = copy.deepcopy(threads)
            beside[at]['axis_point'][1] += 1
            self.assertEqual(failures(part, (measurement, faces, edges, beside)), [reach], code)

    def test_the_wrong_shank_fails(self):
        """A shank thinner at one end only, under a thread of the right name."""
        for code, name, axis in (('BCHG24', 'stud', 0), ('BUHL200', 'roller 1, stud', 2)):
            part, shape = GEN.parse(code), built(code)
            size, where = (6, (-12, 0)) if axis == 0 else (16, (part.height - part.stud_len, part.height))
            centre = (0, 0) if axis == 0 else (part.end, 0)
            for place, end in zip(where, ('free end', 'root')):
                measurement, faces, edges, threads = copy.deepcopy(shape)
                body = 'Roller' if axis == 0 else 'Roller1'
                others = [i for i in range(3) if i != axis]
                for edge in edges[body]:
                    if all(abs(p[axis] - place) < 1e-6 and abs(math.dist([p[i] for i in others], centre) - size / 2) < 1e-6 for p in edge.values()):
                        for p in edge.values():
                            for i, c in zip(others, centre):
                                p[i] = c + (p[i] - c) * .9
                self.assertEqual(failures(part, (measurement, faces, edges, threads)), [f'{name}: M diameter at the {end}'], (code, end))

    def test_the_lip_reading(self):
        """The other reading of h1 (a lip h1 high) is not what is drawn."""
        for code in ('BCHW20', 'BCHW26', 'BCHY69'):
            part, shape = GEN.parse(code), built(code)
            other = changed(part, 'stand', part.top - part.core_len - part.stand)
            self.assertNotEqual(failures(other, shape), [], code)

    def test_the_mirror_image_fails(self):
        for code in CODES:
            self.assertNotEqual(failures(GEN.parse(code), mirrored(built(code))), [], code)


class Readers(unittest.TestCase):
    def test_codes_txt_reads_the_same(self):
        valid = []
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            code = line.split('#')[0].strip()
            if not code:
                continue
            bare = code.lstrip('!')
            self.assertEqual(python(bare), solidcraft(bare), bare)
            self.assertEqual(python(bare)[0] is None, code.startswith('!'), bare)
            if not code.startswith('!'):
                valid.append(code)
        self.assertEqual(valid, CODES)

    def test_both_readers_agree_on_near_codes(self):
        for typ in cat.DESIGNS:
            for no in ('24', '024', '0', '21', '200', '0200', '300', '2000', '-24', ' 200', '2X'):
                self.assertEqual(python(typ + no), solidcraft(typ + no), typ + no)

    def test_refusals_say_why(self):
        for code, text in (('BCHW21', 'listed: 20, 26'), ('BCHG32', 'No. 32 is not listed for BCHG; listed: 24'),
                           ('BUHL300', 'overall length 300 is not listed for BUHL; listed: 200, 400, 600'),
                           ('BCHO032', 'did you mean BCHO32?'), ('BUHA0200', 'did you mean BUHA200?')):
            self.assertIn(text, python(code)[1], code)

    def test_one_separator_after_the_type(self):
        for text in ('BCHW 20', 'bchg-24', 'BUHL_200'):
            self.assertEqual(python(text), solidcraft(text), text)
            self.assertIsNotNone(python(text)[0], text)

    def test_properties(self):
        for code, load in (('BCHG24', '196.1 N'), ('BUHA400', '343 N per roller')):
            design = GEN.parse(code).design
            self.assertEqual(rhai_reader.readers(GEN.dir)[design].parse(code)[0]['properties']['allowable_load'], load)

    def test_static(self):
        for design in set(cat.DESIGNS.values()):
            self.assertEqual(recipe_static.check(GEN.dir / f'parametric/{design}'), [], design)


if __name__ == '__main__':
    unittest.main()
