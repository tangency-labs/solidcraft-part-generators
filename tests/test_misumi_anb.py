"""MISUMI adjusting stopper screws (ANB, ANFB, ANS, HANS, HANB, ANH, ANK): the printed values, the recipes, the check and the two code
readers. No SolidCraft: the measurement replies are made from the numbers each recipe holds for a code, so a recipe and a checker that
disagree fail here."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.anb.stopper-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
DESIGNS = ('anb-socket-screw', 'anb-flat-screw', 'anb-pilot-screw', 'anb-hex-bolt', 'anb-knob-screw')
SOCKET, FLAT, PILOT, BOLT, KNOB = DESIGNS
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def command(design, wanted, **match):
    return next(c['params'] for c in recipe(design)
                if c['command'] == wanted and all(c['params'].get(k) == v for k, v in match.items()))


def number(raw, known):
    if not isinstance(raw, str):
        return float(raw)
    return float(eval(raw, {'__builtins__': {}, 'sqrt': math.sqrt}, {k: v for k, v in known.items() if not isinstance(v, str)}))


def values(code, **changed):
    """The parameters SolidCraft would hold for a code: defaults, the row, the reader's own, then the derived ones in order."""
    design = GEN.parse(code).design
    reply = READERS[design].parse(code)[0]
    row = command(design, 'config.row', name=reply['configuration'])['values']
    given = {k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')}
    given.update(reply['parameters'])
    given.update(changed)
    out = {}
    for c in recipe(design):
        if c['command'] == 'parameters.add':
            p = c['params']
            raw = given.get(p['name'], p['expression'])
            out[p['name']] = str(raw) if p['unit'] == 'text' else number(raw, out)
    return design, out


def section(design, name, v):
    """(points, circle diameters, offset) of one sketch."""
    points, circles, offset, inside = [], [], 0.0, False
    for c in recipe(design):
        p = c['params']
        if c['command'] == 'sketch.create':
            inside = p['name'] == name
            offset = number(p.get('offset', 0), v) if inside else offset
        elif inside and c['command'] == 'sketch.line':
            points = [(number(x, v), number(y, v)) for x, y in p['points']]
        elif inside and c['command'] == 'sketch.circle.center':
            circles.append(number(p['diameter'], v))
        elif c['command'] == 'sketch.finish':
            inside = False
    return points, circles, offset


def ring(radius, x):
    return {'start': [x, radius, 0], 'mid': [x, -radius, 0], 'end': [x, radius, 0]}


def cylinder(radius):
    return {'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}}


def square_to_axis(xs):
    return [{'surface_type': 'plane', 'plane_normal': [1, 0, 0], 'centroid': [x, 0, 0]} for x in xs]


def prism(polygon, x, inside=False):
    out = []
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        size = math.hypot(*mid) * (-1 if inside else 1)
        out.append({'surface_type': 'plane', 'plane_normal': [0, mid[0] / size, mid[1] / size], 'centroid': [x, mid[0], mid[1]]})
    return out


def body(name, start, end, points):
    y, z = (max(abs(p[i]) for p in points) for i in (0, 1))
    return {'name': name, 'closed': True, 'bbox': {'min': [start, -y, -z], 'max': [end, y, z]}}


def thread(v, start, end):
    return {'designation': v['thread_size'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': start, 'end': end}


def disc(diameter):
    return [(diameter / 2, diameter / 2)]


def built(code, turn=None, **changed):
    """The measurement of the screw and its nut. `turn`: a sketch whose hexagon is turned by 30 degrees."""
    design, v = values(code, **changed)
    profile = section(design, 'ScrewProfile', v)[0]          # from the tip on the axis, along the axis and back over the outside to the sphere
    tip, tail = profile[0][0], profile[1][0]
    outline = profile[2:]
    start, thread_end = tail, v['tip_x']
    faces, edges = [], []
    for (x0, r0), (x1, r1) in zip(outline, outline[1:]):
        if abs(r0 - r1) < 1e-9:
            faces.append(cylinder(r0))
        elif abs(x0 - x1) < 1e-9:
            faces += square_to_axis([x0])
    edges += [ring(r, x) for x, r in outline]
    polygons = {name: section(design, name, v)[0] for name in ('SocketSection', 'HeadSection', 'NutSection')}
    if turn:
        polygons[turn] = [(z, y) for y, z in polygons[turn]]
    if design == BOLT:
        faces += square_to_axis([0, v['head_h']]) + prism(polygons['HeadSection'], v['head_h'] / 2)
        edges = [e for e in edges if e['start'][0] > v['head_h'] / 2 + 1e-9] + [ring(v['thread_d'] / 2, v['head_h'])]
        start = 0
    else:
        faces += square_to_axis([tail])
    if design != FLAT:
        faces += square_to_axis([v['socket_l']]) + prism(polygons['SocketSection'], v['socket_l'] / 2, inside=True)
    if design in (FLAT, PILOT):
        for name, side in (('FlatPlusY', 1), ('FlatMinusY', -1)):
            p = command(design, 'solid.box', name=name)
            low, size = number(p['corner'][0], v), number(p['length'], v)
            near = number(p['corner'][1], v) + (0 if side > 0 else number(p['width'], v))
            middle = (max(low, tail) + min(low + size, tip)) / 2
            faces.append({'surface_type': 'plane', 'plane_normal': [0, side, 0], 'centroid': [middle, near, 0]})
        if design == FLAT:
            faces += square_to_axis([v['flat_l']])
    if design == PILOT:
        thread_end = v['length'] - v['pilot_l']
    run = command(design, 'solid.thread', name='ScrewThread')
    begin = tail if run['extent'] == 'full' else thread_end - number(run['length'], v)
    _, hole, at = section(design, 'NutSection', v)
    nut = polygons['NutSection']
    nut_faces = square_to_axis([at, at + v['nut_t']]) + prism(nut, at + v['nut_t'] / 2) + [cylinder(hole[0] / 2)]
    wide = polygons['HeadSection'] if design == BOLT else disc(2 * max(r for _, r in outline))
    bodies = [body('Screw', start, tip, wide), body('Nut', at, at + v['nut_t'], nut)]
    nut_edges = [ring(hole[0] / 2, x) for x in (at, at + v['nut_t'])]
    return {'bodies': bodies}, (faces, nut_faces), (edges, nut_edges), [thread(v, begin, thread_end), thread(v, at, at + v['nut_t'])]


def results(code, measured):
    return {r[1]: r[0] for r in checker.evaluate(GEN.parse(code), *measured).rows}


def failed(code, measured):
    return {name for name, ok in results(code, measured).items() if not ok}


def turned(measured, length):
    """The same part end for end: every x becomes length - x."""
    measurement, faces, edges, threads = json.loads(json.dumps(measured))
    for b in measurement['bodies']:
        low, high = b['bbox']['min'][0], b['bbox']['max'][0]
        b['bbox']['min'][0], b['bbox']['max'][0] = length - high, length - low
    for f in (f for one in faces for f in one):
        if 'centroid' in f:
            f['centroid'][0] = length - f['centroid'][0]
        if 'cylinder' in f:
            f['cylinder']['origin'][0] = length - f['cylinder']['origin'][0]
    for p in (p for one in edges for e in one for p in e.values()):
        p[0] = length - p[0]
    for t in threads:
        t['start'], t['end'] = length - t['end'], length - t['start']
    return measurement, faces, edges, threads


def valid_codes():
    return [line.code for line in GEN.codes() if line.valid]


def printed(design, columns, thread):
    return [' '.join(str(r[c]) for c in columns.split()) for r in cat.SIZES[design].values() if r['thread'] == thread]


class Printed(unittest.TestCase):
    """Typed again from pp.1694 and 1695."""

    def test_pitches(self):
        fine = {3: .35, 4: .5, 5: .5, 6: .75, 8: .75, 10: 1, 12: 1, 16: 1.5, 20: 1.5}
        coarse = {3: .5, 4: .7, 5: .8, 6: 1, 8: 1.25, 10: 1.5, 12: 1.75, 16: 2, 20: 2.5}
        for design in DESIGNS:
            for key, r in cat.SIZES[design].items():
                with self.subTest(design=design, key=key):
                    self.assertEqual(r['pitch'], (fine if r['thread'] == 'F' else coarse)[r['M']])
                    self.assertEqual(key, f"{r['M']}{r['thread']}")

    def test_sizes_that_fine_and_coarse_thread_share(self):
        nut = ['5.5 6.4 2.4', '7 8.1 4', '8 9.2 4', '10 11.5 4', '13 15 5', '17 19.6 6', '19 21.9 6', '24 27.7 8', '30 34.6 10']
        socket = ['3 1.5 1.5 3', '4 2 2.2 4', '5 2.5 2.8 5', '6 3 3 6', '8 4 4 8', '10 5 5 10', '12 6 6 12', '16 8 7 16', '20 10 8 20']
        flat = ['3 2.5 4 3', '4 3 4 4', '5 4 4 5', '6 5 5 6', '8 6 6 8', '10 8 8 10', '12 10 10 12', '16 14 14 16', '20 17 17 20']
        pilot = ['4 2 2.2 4 3 4 2.5', '5 2.5 2.8 4 4 5 3', '6 3 3 5 4.5 6 3', '8 4 4 6 6 8 4', '10 5 5 8 8 10 6', '12 6 6 10 9 12 7']
        knob = ['3 10 2 7 2 1.6 3 5.5 6.4 2.4', '4 10 2.5 7 2.5 1.6 4 7 8.1 3.2', '5 15 3 15 3 2 5 8 9.2 4', '6 15 4 15 4 2 6 10 11.5 5',
                '8 15 5 15 5 2.5 8 13 15 6.5', '10 20 6 25 5 3 10 17 19.6 8', '12 20 8 25 6 3 12 19 21.9 10']
        for thread_ in 'FC':
            with self.subTest(thread=thread_):
                self.assertEqual(printed(SOCKET, 'M B1 l SR B C T', thread_), [f'{a} {b}' for a, b in zip(socket, nut)])
                self.assertEqual(printed(FLAT, 'M A l1 SR B C T', thread_), [f'{a} {b}' for a, b in zip(flat, nut)])
                self.assertEqual(printed(PILOT, 'M B1 l E D SR t B C T', thread_), [f'{a} {b}' for a, b in zip(pilot, nut[1:7])])
                self.assertEqual(printed(KNOB, 'M B1 B2 A l l1 SR B C T', thread_), knob)

    def test_hexagon_bolts_have_a_nut_for_each_thread_and_no_fine_m3(self):
        bolt = ['3 5.5 6.4 1.5 2 0.7 3 3', '4 7 8.1 2.5 2.8 1.3 3 4', '5 8 9.2 3 3.5 2 3 5', '6 10 11.5 4 4 2.5 5 6', '8 13 15 5 5.5 3 5 8',
                '10 17 19.6 6 7 4 5 10', '12 19 21.9 8 8 5 10 12', '16 24 27.7 10 10 6 10 16', '20 30 34.6 14 13 7.4 10 20']
        self.assertEqual(printed(BOLT, 'M B C B1 H l l1 SR', 'C'), bolt)
        self.assertEqual(printed(BOLT, 'M B C B1 H l l1 SR', 'F'), bolt[1:])
        self.assertEqual(printed(BOLT, 'T', 'F'), ['4', '4', '4', '5', '6', '6', '8', '10'])
        self.assertEqual(printed(BOLT, 'T', 'C'), ['2.4', '3.2', '4', '5', '6.5', '8', '10', '13', '16'])

    def test_lengths(self):
        steps = [10, 15, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 120]

        def run(first, last, *without):
            return [x for x in steps if first <= x <= last and x not in without]
        wanted = {'STD': {3: run(10, 40), 4: run(10, 60), 5: run(10, 60), 6: run(15, 60), 8: run(20, 60), 10: run(25, 100), 12: run(30, 100),
                          16: run(40, 120), 20: run(45, 120)},
                  'NIC': {3: run(15, 25), 4: run(15, 40), 5: run(15, 40), 6: run(15, 60), 8: run(20, 60), 10: run(30, 70), 12: run(40, 70)},
                  'ALY': {3: run(20, 40), 4: run(20, 60), 5: run(20, 60), 6: run(20, 60), 8: run(20, 60), 10: run(30, 70), 12: run(35, 80),
                          16: run(40, 100, 90), 20: run(45, 120, 90)},
                  'FLT': {3: run(15, 40), 4: run(15, 60), 5: run(15, 60), 6: run(20, 60), 8: run(25, 60), 10: run(30, 70), 12: run(35, 80),
                          16: run(40, 100, 90), 20: run(45, 120, 90)},
                  'PIL': {4: [15, 20, 25, 30], 5: [15, 20, 25, 30, 40], 6: [20, 25, 30, 40, 50], 8: [25, 30, 40, 50], 10: [30, 40, 50, 60], 12: [40, 50, 60]},
                  'KNB': {3: [15, 20, 25], 4: [15, 20, 25], 5: [20, 25, 30, 40], 6: [20, 25, 30, 40], 8: [30, 40, 50, 60], 10: [30, 40, 50, 60],
                          12: [40, 50, 60, 80]}}
        wanted['BLT'] = wanted['FLT']
        got = {}
        for key, r in cat.LENGTHS.items():
            name, size = key.split('-')
            if name != 'CFG':
                got.setdefault(name, {})[int(size)] = [int(x) for x in str(r['lengths']).split('|')]
        self.assertEqual(got, wanted)
        self.assertEqual({k: (r['l_min'], r['l_max']) for k, r in cat.LENGTHS.items() if k.startswith('CFG')},
                         {'CFG-3': (10, 40), 'CFG-4': (10, 60), 'CFG-5': (10, 60), 'CFG-6': (15, 60), 'CFG-8': (15, 60), 'CFG-10': (20, 100),
                          'CFG-12': (30, 100), 'CFG-16': (40, 120), 'CFG-20': (40, 120)})


class Shape(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for code in valid_codes():
            with self.subTest(code=code):
                self.assertEqual(failed(code, built(code)), set())

    def test_a_wrong_or_swapped_value_fails(self):
        both = [dict(nut_t=13, nut_af=5), dict(thread_size='M8'), dict(tip_r=9), dict(length=39), dict(nut_af=12), dict(nut_t=5.7), dict(thread_d=10)]
        cases = {'ANB8-40': [dict(socket_af=5), dict(socket_l=5)],
                 'ANS8-40': [dict(flat_af=5), dict(flat_l=8)],
                 'HANS8-40': [dict(pilot_l=8), dict(pilot_d=4, pilot_t=3), dict(pilot_t=5), dict(pilot_d=7), dict(socket_l=6, pilot_l=4)],
                 'ANH8-40': [dict(head_h=5), dict(head_h=3, socket_l=2), dict(head_af=15), dict(shank_l=3), dict(socket_af=5.5), dict(socket_l=5)],
                 'ANKSB8-40': [dict(knob_l=8), dict(knob_d=20), dict(knob_c=.5), dict(socket_l=2.5, shank_l=5), dict(shank_l=0)]}
        for code, changes in cases.items():
            for changed in changes + both:
                with self.subTest(code=code, changed=changed):
                    self.assertTrue(failed(code, built(code, **changed)))

    def test_fine_and_coarse_thread_are_not_mixed_up(self):
        for fine, coarse in (('ANB8-40', 'ANBN8-40'), ('ANS8-40', 'ANSN8-40'), ('HANS8-40', 'HANB8-40'), ('ANH8-40', 'ANHN8-40'), ('ANKSB8-40', 'ANKB8-40')):
            with self.subTest(fine=fine):
                self.assertIn('fine thread on the screw and in the nut', failed(fine, built(coarse)))
                self.assertIn('coarse thread on the screw and in the nut', failed(coarse, built(fine)))
        self.assertIn('T thickness of the nut', failed('ANH8-40', built('ANHN8-40')))

    def test_the_screw_turned_end_for_end_fails(self):
        for code in ('ANB8-40', 'ANS8-40', 'HANS8-40', 'ANH8-40', 'ANKSB8-40'):
            measured = built(code)
            with self.subTest(code=code):
                self.assertTrue(failed(code, turned(measured, measured[0]['bodies'][0]['bbox']['max'][0])))

    def test_a_hexagon_turned_by_thirty_degrees_fails(self):
        for code, sketch, row in (('ANB8-40', 'SocketSection', 'B1 across the flats of the socket, corners up and down'),
                                  ('ANH8-40', 'SocketSection', 'B1 across the flats of the socket, corners at the sides'),
                                  ('ANH8-40', 'HeadSection', 'B across the flats of the head, corners up and down'),
                                  ('ANKB8-40', 'NutSection', 'B across the flats of the nut, corners up and down')):
            with self.subTest(code=code, sketch=sketch):
                self.assertIn(row, failed(code, built(code, turn=sketch)))

    def test_a_missing_nut_fails(self):
        measurement, faces, edges, threads = built('ANB8-40')
        found = failed('ANB8-40', ({'bodies': measurement['bodies'][:1]}, (faces[0], []), (edges[0], []), threads[:1]))
        self.assertIn('closed bodies: the screw and its nut', found)
        self.assertIn('the nut is on the thread', found)

    def test_a_cylinder_face_with_a_normal_is_not_a_flat(self):
        measurement, faces, edges, threads = built('ANB8-40')
        extra = dict(cylinder(4), plane_normal=[0, 1, 0], centroid=[30, 4, 0])
        self.assertEqual(failed('ANB8-40', (measurement, (faces[0] + [extra], faces[1]), edges, threads)), set())

    def test_values_that_are_not_printed_are_never_passes(self):
        cases = {'ANB8-40': ['drill point of the socket', 'place of the nut along the thread', '(30 degrees) chamfers of the nut', 'chamfer at the socket end'],
                 'HANS8-40': ['turn of the socket against the flats of the tip end'], 'ANH8-40': ['R1 or less under the head, 30 degrees on the head'],
                 'ANKB8-40': ['crisscross knurl']}
        for code, names in cases.items():
            found = results(code, built(code))
            for name in names:
                self.assertEqual(found[name], 'GAP', name)

    def test_the_nut_fits_on_the_thread_at_every_offered_length(self):
        for typ, kind in cat.TYPES.items():
            for size in cat.sizes(typ):
                row = cat.length_row(typ, size)
                shortest = row['l_min'] if kind['mode'] == 'configurable' else cat.lengths(typ, size)[0]
                code = f'{typ}{size}-{shortest}'
                design, v = values(code)
                ahead = {BOLT: v.get('head_h', 0), KNOB: v.get('knob_l', 0)}.get(design, 0) + v.get('shank_l', 0) + v.get('flat_l', 0)
                with self.subTest(code=code):
                    self.assertGreater(v['nut_x'], ahead)
                    self.assertLess(v['nut_x'] + v['nut_t'], v['length'] - v['pilot_l'] if design == PILOT else v['tip_x'])
                    self.assertGreater(v.get('tip_x'), v.get('socket_l', 0))

    def test_recipe_rows_and_statics(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)
            rows = [c['params']['name'] for c in recipe(design) if c['command'] == 'config.row']
            self.assertEqual(rows, list(cat.SIZES[design]))

    def test_every_row_has_a_code_to_build(self):
        built_rows = {(part.design, part.key) for part in map(GEN.parse, valid_codes())}
        self.assertEqual(built_rows, {(design, key) for design in DESIGNS for key in cat.SIZES[design]})


class Readers(unittest.TestCase):
    def read(self, code):
        design, message = rhai_reader.read(GEN.dir, code)
        rhai = (None, message) if design is None else (READERS[design].parse(code)[0]['properties']['part_number'], None)
        try:
            return rhai, (GEN.parse(code).code, None)
        except ValueError as error:
            text = str(error)
            # A shape that no template reads gets its message from SolidCraft, not from a reader.
            return rhai, (None, 'no template' if rhai[1] == 'no template' and text.startswith('`') and text.endswith(' ordering code') else text)

    def test_the_two_readers_agree_on_every_type_size_and_length(self):
        for typ in cat.TYPES:
            for size in ('3', '4', '7', '8', '12', '16', '20', '08', '840', '1040', '2060'):
                for length in ('', '0', '10', '15', '20', '42', '60', '90', '100', '121', '20.5', '020'):
                    code = typ + size + ('-' + length if length else '')
                    rhai, python = self.read(code)
                    with self.subTest(code=code):
                        self.assertEqual(rhai, python)

    def test_refusals_name_the_reason_and_the_right_code(self):
        for code, words in {'ANB8': 'listed: 20, 25, 30, 35, 40, 45, 50, 60, such as ANB8-20', 'ANFB8': '15 to 60 mm in 1 mm steps', 'ANB840': 'did you mean ANB8-40?',
                            'ANB8-42': 'did you mean ANFB8-42?', 'ANBH4-15': 'did you mean ANFBH4-15?', 'ANBH10-80': 'did you mean ANFBH10-80?',
                            'ANBM3-30': 'listed: 15, 20, 25', 'ANBNM16-40': 'M16 is not listed', 'ANB7-20': 'M7 is not listed',
                            'ANFB8-61': 'printed range 15 to 60 mm', 'ANFBN20-39': 'printed range 40 to 120 mm', 'ANFB8-20.5': 'not a whole number',
                            'ANFB8-020': 'not a whole number', 'ANS6-15': 'L 15 mm is not listed', 'SANSN16-90': 'L 90 mm is not listed',
                            'HANS3-15': 'listed: 4, 5, 6, 8, 10, 12', 'ANH3-20': 'coarse thread only: ANHN3', 'SANH3-20': 'coarse thread only: SANHN3',
                            'ANHNS16-40': 'M16 is not listed', 'ANKB12-30': 'listed: 40, 50, 60, 80'}.items():
            with self.subTest(code=code):
                _, (found, message) = self.read(code)
                self.assertIsNone(found)
                self.assertIn(words, message)
        for code in ('ANBM3-30', 'ANB3-45', 'ANS6-15'):
            self.assertNotIn('did you mean', self.read(code)[1][1])

    def test_one_separator_and_lower_case(self):
        for code in ('anb8-40', 'ANB-8-40', 'hans 6-30'):
            rhai, python = self.read(code)
            self.assertEqual(rhai, python)
            self.assertIsNotNone(python[0])

    def test_every_refused_example_is_refused_by_both(self):
        for line in GEN.codes():
            if not line.valid:
                rhai, python = self.read(line.code)
                with self.subTest(code=line.code):
                    self.assertEqual(rhai, python)
                    self.assertIsNone(python[0])


if __name__ == '__main__':
    unittest.main()
