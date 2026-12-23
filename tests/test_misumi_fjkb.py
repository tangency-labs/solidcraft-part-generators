"""MISUMI leveling bolts (FJKB, FJKC, FJKF): the printed values, the recipes, the check and the two code readers. No SolidCraft: the
measurement replies are made from each recipe's own sketches, so a recipe and a checker that disagree fail here."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.fjkb.leveling-bolt'
GEN = next(g for g in registry.generators() if g.id == ID)
DESIGNS = ('squared-bolt', 'hex-bolt', 'flanged-bolt')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def command(design, wanted, **match):
    return next(c['params'] for c in recipe(design)
                if c['command'] == wanted and all(c['params'].get(k) == v for k, v in match.items()))


def values(code, **changed):
    """The parameters SolidCraft would hold for a code: defaults, the row, the reader's own, then the derived ones in order."""
    part = GEN.parse(code)
    design = part.design
    reply = READERS[design].parse(code)[0]
    given = {k.removeprefix('param:'): v for k, v in command(design, 'config.row', name=reply['configuration'])['values'].items()}
    given.update(reply['parameters'])
    given.update(changed)
    out = {}
    for c in recipe(design):
        if c['command'] == 'parameters.add':
            p = c['params']
            raw = given.get(p['name'], p['expression'])
            out[p['name']] = str(raw) if p['unit'] == 'text' else number(raw, out)
    return design, out


def number(raw, known):
    if not isinstance(raw, str):
        return float(raw)
    return float(eval(raw, {'__builtins__': {}, 'sqrt': math.sqrt}, {k: v for k, v in known.items() if not isinstance(v, str)}))


def sketch(design, name, v):
    """(line point lists, arcs as point triples, circle diameters, plane offset) of one sketch."""
    lines, arcs, circles, offset, inside = [], [], [], 0.0, False
    for c in recipe(design):
        p = c['params']
        if c['command'] == 'sketch.create':
            inside = p['name'] == name
            if inside and 'offset' in p:
                offset = number(p['offset'], v)
        elif c['command'] == 'sketch.finish':
            inside = False
        elif inside and c['command'] == 'sketch.line':
            lines.append([(number(x, v), number(y, v)) for x, y in p['points']])
        elif inside and c['command'] == 'sketch.arc.three_point':
            arcs.append([(number(p[k][0], v), number(p[k][1], v)) for k in ('start', 'through', 'end')])
        elif inside and c['command'] == 'sketch.circle.center':
            circles.append(number(p['diameter'], v))
    return lines, arcs, circles, offset


def ring(radius, x):
    return {'start': [x, radius, 0], 'mid': [x, -radius, 0], 'end': [x, radius, 0]}


def cylinder(radius):
    return {'cylinder': {'radius': radius, 'origin': [0, 0, 0], 'axis': [1, 0, 0]}}


def prism_faces(polygon, x):
    out = []
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        size = math.hypot(*mid)
        out.append({'plane_normal': [0, mid[0] / size, mid[1] / size], 'centroid': [x, mid[0], mid[1]]})
    return out


def built(code, **changed):
    design, v = values(code, **changed)
    lines, arcs, _, _ = sketch(design, 'BoltProfile', v)
    vertices = [p for line in lines for p in line] + [p for a in arcs for p in (a[0], a[2])]
    length, major = v['length'], v['thread_d'] / 2
    faces = [cylinder(a[1]) for line in lines for a, b in zip(line, line[1:]) if abs(a[1] - b[1]) < 1e-9 and a[1] > 0]
    edges = {(round(r, 9), round(x, 9)) for x, r in vertices if r > 0}
    if design == 'squared-bolt':
        square = sketch(design, 'SquareSection', v)[0][0]
        corner = square[0][0]
        faces += prism_faces(square, v['sq_l'] / 2)
        edges = {(r, x) for r, x in edges if not (x <= v['sq_l'] and r > corner and abs(r - major) > 1e-9)}
    elif design == 'hex-bolt':
        faces += prism_faces(sketch(design, 'HeadSection', v)[0][0], v['head_l'] / 2)
    else:
        polygon, _, _, start = sketch(design, 'FlangeSection', v)
        thickness = v['nut_t']
        faces += prism_faces(polygon[0], start + thickness / 2)
        faces += [{'plane_normal': [sign, 0, 0], 'centroid': [x, 0, 0]} for sign, x in ((-1, 0), (-1, start), (1, start + thickness))]
        trimmed = round(v['flange_r'], 9) if 'flange_r' in v else None
        edges = {(r, x) for r, x in edges if r != trimmed}
    nut, _, bore, at = sketch(design, 'NutSection', v)
    nut_faces = prism_faces(nut[0], at + v['nut_t'] / 2) + [cylinder(bore[0] / 2)]
    half = v['nut_af'] / math.sqrt(3)
    outer = max(r for r, _ in edges)
    bodies = [{'name': 'Bolt', 'closed': True, 'bbox': {'min': [0, -outer, -outer], 'max': [length, outer, outer]}},
              {'name': 'Nut', 'closed': True, 'bbox': {'min': [at, -half, -half], 'max': [at + v['nut_t'], half, half]}}]
    command_ = command(design, 'solid.thread')
    if command_['extent'] == 'full':
        run = [x for r, x in edges if abs(r - major) < 1e-9]
        start, end = min(run), max(run)
    else:
        start, end = 0.0, number(command_['length'], v)
    thread = {'designation': v['thread_size'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': start, 'end': end}
    return {'bodies': bodies}, (faces, nut_faces), ([ring(r, x) for r, x in sorted(edges)], []), [thread]


def results(code, measured):
    return {r[1]: r[0] for r in checker.evaluate(GEN.parse(code), *measured).rows}


def failed(code, measured):
    return {name for name, ok in results(code, measured).items() if not ok}


def valid_codes():
    return [line.code for line in GEN.codes() if line.valid]


class Printed(unittest.TestCase):
    """Typed again from p.3181."""

    def test_square_end_table(self):
        columns = 'M pitch l d E F H SR J K r B e T load_kn mass_g L'.split()
        printed = {'12': '12 1.75 10 8 6 1 8 8 8 10 0.5 19 21.9 10 23.6 75 80',
                   '16': '16 2 12 13 6 1.6 10 14 10 13 1 24 27.7 13 44 171 98',
                   '20': '20 2.5 13.5 15 6.5 2 12 16 12 16 1 30 34.6 16 68.6 252 100',
                   '24': '24 3 14 18 8 2.5 14 18 14 18 1.2 36 41.6 19 98.8 436 112',
                   '24F': '24 1.5 14 18 8 2.5 14 18 14 18 1.2 36 41.6 19 98.8 436 112',
                   '30F': '30 1.5 16 22 10 3 17 24 16 25 1.2 46 53.1 24 123.3 680 130'}
        data = cat.SIZES['squared-bolt']
        self.assertEqual({k: [float(data[k][c]) for c in columns] for k in data},
                         {k: [float(x) for x in v.split()] for k, v in printed.items()})

    def test_hexagon_and_flanged_tables(self):
        columns = 'A B d SR T L'.split()
        self.assertEqual({k: [r[c] for c in columns] for k, r in cat.SIZES['hex-bolt'].items()},
                         {'12': [8, 19, 8, 8, 10, 136], '16': [10, 24, 13, 14, 13, 136], '20': [13, 30, 15, 16, 16, 136]})
        columns = 'L1 d E SR r B T'.split()
        self.assertEqual({k: [r[c] for c in columns] for k, r in cat.SIZES['flanged-bolt'].items()},
                         {'12': [20, 12, 6, 10, 1, 19, 10], '16': [25, 16, 8, 14, 2, 24, 13], '20': [34, 20, 10, 16, 2, 30, 16]})

    def test_selectable_lengths(self):
        self.assertEqual({k: [int(x) for x in v] for k, v in cat.LENGTHS.items()},
                         {'FJKBF12': [60, 100], 'FJKBF16': [80, 100, 120], 'FJKBF20': [120],
                          'FJKCF12': [60, 80, 100], 'FJKCF16': [80, 100, 120], 'FJKCF20': [100, 120],
                          'FJKF12': [60, 80, 100], 'FJKF16': [80, 100, 120], 'FJKF20': [100, 120]})


class Shape(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for code in valid_codes():
            with self.subTest(code=code):
                self.assertEqual(failed(code, built(code)), set())

    def test_the_square_cut_never_only_touches_the_end_face_or_the_chamfer(self):
        """J = H on M12 to M24: a 30 degree chamfer from J would only touch the four flats, so it is left out there."""
        for code in valid_codes():
            if GEN.parse(code).design != 'squared-bolt':
                continue
            design, v = values(code)
            end = sketch(design, 'BoltProfile', v)[0][0][2][1]      # radius of the end face
            with self.subTest(code=code):
                self.assertGreater(abs(end - v['sq_af'] / 2), .2)
        found = results('FJKB12', built('FJKB12'))
        self.assertEqual({found['J end face diameter'], found['30 degree chamfer on the square end'], found['K diameter across the trimmed corners']},
                         {'GAP', True})
        self.assertIs(results('FJKBB30', built('FJKBB30'))['J end face diameter'], True)

    def test_the_flange_is_not_united_onto_the_round_at_the_pilot(self):
        """The round at the pilot root is tangent to the flange face: it is drawn in one profile with the flange, then trimmed to a hexagon."""
        self.assertEqual([c['params']['operation'] for c in recipe('flanged-bolt')
                          if c['command'] == 'solid.extrude' and c['params']['name'] == 'Flange'], ['cut'])
        design, v = values('FJKF16-100')
        profile = [p for line in sketch(design, 'BoltProfile', v)[0] for p in line]
        self.assertIn((v['face_x'], v['nut_af'] / math.sqrt(3) + 1), profile)

    def test_the_arcs_have_the_printed_radii_and_are_tangent(self):
        def circle(a, b, c):
            (ax, ay), (bx, by), (cx, cy) = a, b, c
            d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
            x = sum((px * px + py * py) * (qy - ry) for (px, py), (_, qy), (_, ry) in ((a, b, c), (b, c, a), (c, a, b))) / d
            y = sum((px * px + py * py) * (rx - qx) for (px, py), (qx, _), (rx, _) in ((a, b, c), (b, c, a), (c, a, b))) / d
            return (x, y), math.dist((x, y), a)

        for code in ('FJKB12', 'FJKB20', 'FJKBB30', 'FJKF12-60', 'FJKF20-120', 'FJKC16'):
            design, v = values(code)
            arcs = [circle(*a) for a in sketch(design, 'BoltProfile', v)[1]]
            with self.subTest(code=code):
                center, radius = arcs[-1]
                self.assertAlmostEqual(radius, v['sr'], 6)
                self.assertAlmostEqual(center[0], v['length'] - v['sr'], 6)
                self.assertAlmostEqual(center[1], 0, 6)
                if design == 'hex-bolt':
                    continue
                (root, r1), (edge, r2) = arcs[0], arcs[1]
                self.assertAlmostEqual(r1, v['round_r'], 6)
                self.assertAlmostEqual(r2, v['round_r'], 6)
                self.assertAlmostEqual(root[1] - r1, v['pilot_d'] / 2, 6)      # touches the pilot from outside
                self.assertAlmostEqual(edge[1] + r2, v['pilot_d'] / 2, 6)      # and from inside at the tip
                self.assertAlmostEqual(math.dist(edge, center), v['sr'] - r2, 6)

    def test_the_loose_nut_sits_on_the_thread_at_every_length(self):
        for code in valid_codes():
            measured = built(code)
            nut, thread = measured[0]['bodies'][1]['bbox'], measured[3][0]
            with self.subTest(code=code):
                self.assertGreaterEqual(nut['min'][0], thread['start'])
                self.assertLessEqual(nut['max'][0], thread['end'])

    def test_a_wrong_or_swapped_value_fails(self):
        cases = {'FJKB24': [dict(sq_l=18, pilot_d=14), dict(sq_af=18), dict(face_d=18, max_d=14), dict(foot=2.5), dict(sr=19),
                            dict(round_r=1), dict(nut_t=36, nut_af=19)],
                 'FJKBB30': [dict(sq_af=16, face_d=17), dict(thread_size='M30')],
                 'FJKC20': [dict(head_af=15), dict(head_l=6, foot=10), dict(pilot_d=16, sr=15), dict(nut_af=16, nut_t=30)],
                 'FJKF16-100': [dict(l1=8), dict(foot=13, nut_t=8), dict(round_r=1), dict(pilot_d=14), dict(nut_af=13, nut_t=24)]}
        for code, changes in cases.items():
            for changed in changes:
                with self.subTest(code=code, changed=changed):
                    self.assertTrue(failed(code, built(code, **changed)))

    def test_the_bolt_turned_end_for_end_fails(self):
        for code in ('FJKB12', 'FJKC12', 'FJKF12-60'):
            measurement, faces, edges, threads = built(code)
            length = GEN.parse(code).length
            turned = [{k: [length - p[0], p[1], p[2]] for k, p in e.items()} for e in edges[0]]
            with self.subTest(code=code):
                self.assertIn('d pilot diameter', failed(code, (measurement, faces, (turned, []), threads)))

    def test_a_missing_nut_or_a_nut_with_a_flat_on_top_fails(self):
        measurement, faces, edges, threads = built('FJKB12')
        self.assertTrue(failed('FJKB12', ({'bodies': measurement['bodies'][:1]}, (faces[0], []), edges, threads)))
        turned = [dict(f, plane_normal=[0, f['plane_normal'][2], f['plane_normal'][1]],
                       centroid=[f['centroid'][0], f['centroid'][2], f['centroid'][1]]) if 'plane_normal' in f else f for f in faces[1]]
        self.assertIn('B loose nut across flats, corners up and down',
                      failed('FJKB12', (measurement, (faces[0], turned), edges, threads)))

    def test_a_cylinder_face_with_a_normal_is_not_a_flat(self):
        measurement, faces, edges, threads = built('FJKBF12-60')
        corner = dict(cylinder(5), plane_normal=[0, 1, 0], centroid=[2.5, 4.97, 0])
        self.assertEqual(failed('FJKBF12-60', (measurement, (faces[0] + [corner], faces[1]), edges, threads)), set())

    def test_scaled_and_unreachable_values_are_never_passes(self):
        for code, names in (('FJKC12', ['cone from the hexagon to the thread, axial length', 'thread end chamfer, axial length']),
                            ('FJKBB30', ['K diameter', 'F height of the spherical tip'])):
            found = results(code, built(code))
            for name in names:
                self.assertEqual(found[name], 'GAP', name)

    def test_recipe_rows_and_statics(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)
            rows = [c['params']['name'] for c in recipe(design) if c['command'] == 'config.row']
            self.assertEqual(rows, list(cat.SIZES[design]))


class Readers(unittest.TestCase):
    def read(self, code):
        design, message = rhai_reader.read(GEN.dir, code)
        rhai = (None, message) if design is None else (READERS[design].parse(code)[0]['properties']['part_number'], None)
        try:
            return rhai, (GEN.parse(code).code, None)
        except ValueError as error:
            return rhai, (None, str(error))

    def test_the_two_readers_agree_on_every_size_and_length(self):
        for typ in cat.TYPES:
            for size in ('8', '10', '12', '16', '20', '24', '30', '012', '12100', '1660', '2000'):
                for length in ('', '0', '6', '60', '80', '98', '100', '112', '120', '130', '136', '150', '60.0', '060'):
                    code = typ + size + ('-' + length if length else '')
                    rhai, python = self.read(code)
                    with self.subTest(code=code):
                        self.assertEqual(rhai, python)

    def test_refusals_name_the_right_code(self):
        for code, words in {'FJKB30': 'FJKBB30', 'FJKBB16': 'did you mean FJKB16', 'FJKB12-80': 'did you mean FJKB12?',
                            'FJKB12-100': 'did you mean FJKBF12-100?', 'FJKC12-80': 'did you mean FJKCF12-80?',
                            'FJKBF12-80': 'did you mean FJKB12 (L 80)?', 'FJKBF12100': 'did you mean FJKBF12-100?',
                            'FJKBF12': 'L is missing', 'FJKBF24-112': 'FJKB24', 'FJKF16-60': 'listed: 80, 100, 120',
                            'FJKBS12-60': 'fixed at 80 mm'}.items():
            with self.subTest(code=code):
                _, (number_, message) = self.read(code)
                self.assertIsNone(number_)
                self.assertIn(words, message)
        for code in ('FJKBS12-60', 'FJKBB20-60'):
            self.assertNotIn('did you mean', self.read(code)[1][1])

    def test_one_separator_and_lower_case(self):
        for code in ('fjkb12', 'FJKB-12', 'FJKCF 16-80'):
            rhai, python = self.read(code)
            self.assertEqual(rhai, python)
            self.assertIsNotNone(python[0])


if __name__ == '__main__':
    unittest.main()
