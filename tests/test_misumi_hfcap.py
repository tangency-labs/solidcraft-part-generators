"""MISUMI press-in extrusion end caps (2019 US p.2721): the printed values, the two code readers, the recipe outlines and the check."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.hfc.end-cap')
cat, checker = GEN.module('catalogue'), GEN.module('check')
CAPS = list(cat.SIZES)
NO_COLOR = '{0}: the color is part of the code: {0}-B (black) or {0}-S (light gray) (2019 US catalog p.2721)'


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
    """(vertices, radius per vertex, thickness, pin lengths) of the recipe row the reader picks."""
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    reply = rhai_reader.readers(GEN.dir)[design].parse(code)[0]
    commands = json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']
    values = {c['params']['name']: c['params']['expression'] for c in commands if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items()})

    def at(v):
        if not isinstance(v, str):
            return float(v)
        return -float(values[v[1:]]) if v.startswith('-') else float(values[v])
    points = [(at(x), at(y)) for x, y in next(c['params'] for c in commands if c['command'] == 'sketch.line')['points']]
    radii = [0.0] * len(points)
    for c in commands:
        if c['command'] == 'sketch.fillet':
            for name in c['params']['points']:          # l<i>.end is the vertex after the i-th line
                radii[int(name[1:-4]) % len(points)] = float(values[c['params']['radius']])
    pins = int(values.get('pin_count', 3))
    return points, radii, float(values['thickness']), [float(values[f'pin{i}_h']) for i in range(1, pins + 1)]


def measured(points, radii, t, pins):
    faces = [{'plane_normal': [0, 0, -1], 'centroid': [0, 0, 0]}, {'plane_normal': [0, 0, 1], 'centroid': [0, 0, t]},
             *({'plane_normal': [0, 0, 1], 'centroid': [0, 0, t + h]} for h in pins),
             {'cylinder': {'radius': 1.0, 'origin': [0, 0, t], 'axis': [0, 0, 1]}, 'centroid': [0, 0, t + max(pins) / 2]}]
    for i, p in enumerate(points):
        q = points[(i + 1) % len(points)]
        d = math.dist(p, q)
        faces.append({'plane_normal': [(q[1] - p[1]) / d, (p[0] - q[0]) / d, 0], 'centroid': [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, t / 2]})
        if radii[i]:
            a = points[i - 1]
            u = [(a[k] - p[k]) / math.dist(a, p) for k in (0, 1)]
            v = [(q[k] - p[k]) / d for k in (0, 1)]
            turn = math.copysign(1, u[0] * v[1] - u[1] * v[0])
            reach = radii[i] / math.tan(math.acos(u[0] * v[0] + u[1] * v[1]) / 2)
            center = [p[0] + reach * u[0] - turn * radii[i] * u[1], p[1] + reach * u[1] + turn * radii[i] * u[0], 0]
            faces.append({'cylinder': {'radius': radii[i], 'origin': center, 'axis': [0, 0, 1]}, 'centroid': [center[0], center[1], t / 2]})
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    body = {'closed': True, 'bbox': {'min': [min(xs), min(ys), 0], 'max': [max(xs), max(ys), t + max(pins)]}}
    return {'bodies': [body]}, faces


def failures(code, shape):
    return [r[1] for r in checker.evaluate(GEN.parse(code), *measured(*shape)).rows if not r[0]]


class Printed(unittest.TestCase):
    def test_outlines_thickness_and_radii(self):
        got = {k: (r['width'], r['height'], r['thickness'], r['corner_r'], r['big_r']) for k, r in cat.SIZES.items() if r['shape'] != 'angle'}
        self.assertEqual(got, {'HFC5-2020': (20, 20, 2.5, 1, 1), 'HFC5-2040': (20, 40, 3, 1, 1), 'HFC5-2060': (60, 20, 3, 1.5, 1.5),
                               'HFC5-4040': (40, 40, 3, 1, 1), 'HFC5-4060': (60, 40, 3, 1, 1), 'HFC5-404020': (40, 40, 3, 1, 1),
                               'HFC5-2525': (25, 25, 2.5, 1, 1), 'HFC5-2550': (50, 25, 3, 1, 1), 'HFCR5-2020': (20, 20, 3, 1, 15)})
        self.assertEqual({k: (cat.SIZES[k]['angle'], cat.SIZES[k]['h_ref']) for k in cat.ANGLED},
                         {'HFC30A5': (30, 23.29), 'HFC45A5': (45, 23.73), 'HFC60A5': (60, 23.29)})

    def test_the_mitre_gives_the_three_reference_heights(self):
        for key in cat.ANGLED:
            points, radii, t, _ = built(f'{key}-B')
            a = math.radians(cat.SIZES[key]['angle'])
            top = points[4][1] - math.cos(a) - math.sin(a) + 1          # the R1 round under the sharp apex
            self.assertAlmostEqual(top, cat.SIZES[key]['h_ref'], delta=.006, msg=key)

    def test_extrusions(self):
        for key, r in cat.SIZES.items():
            want = {'HFCR5-2020': 'HFSR5-2020'}.get(key) or (f'HFS{key[3:-2]}A5-20' if r['shape'] == 'angle' else 'HFS' + key[3:])
            self.assertEqual(r['extrusion'], want, key)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def refused(self, code, message):
        self.assertEqual(self.same(code), (None, message))

    def test_every_cap_in_both_colors(self):
        for key in CAPS:
            for color in 'BS':
                self.assertEqual(self.same(f'{key}-{color}'), (f'{key}-{color}', None))
                self.assertEqual(self.same(f'{key}-{color}'.lower()), (f'{key}-{color}', None))
        self.assertEqual({line.code for line in GEN.codes() if line.valid}, {f'{k}-{c}' for k in CAPS for c in 'BS'})

    def test_the_sample_refusals(self):
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                code, message = line[1:].split('  # ')
                self.refused(code, message)

    def test_a_code_without_a_color(self):
        for key in CAPS:
            self.refused(key, NO_COLOR.format(key))

    def test_missing_hyphens(self):
        for key in CAPS:
            family, _, number = key.partition('-')
            self.refused(f'{key}S', f'{key}S: did you mean {key}-S?')
            if number:
                self.refused(f'{family}{number}-B', f'{family}{number}-B: did you mean {key}-B?')

    def test_other_text(self):
        for code in ('HFC6-3030-B', 'HFC90A5-B', 'HFS5-2020-B'):
            self.assertIsNone(python(code)[0], code)
            self.assertIsNone(solidcraft(code)[0], code)


class Shape(unittest.TestCase):
    def test_every_recipe_row_passes_its_check(self):
        for key in CAPS:
            self.assertEqual(failures(f'{key}-B', built(f'{key}-B')), [], key)

    def test_a_mirrored_outline_fails(self):
        for key in ('HFCR5-2020', 'HFC5-404020', 'HFC30A5', 'HFC45A5', 'HFC60A5'):
            points, radii, t, pin = built(f'{key}-B')
            middle = 0
            mirrored = [(middle - x, y) for x, y in points]
            self.assertTrue(failures(f'{key}-B', (mirrored[::-1], radii[::-1], t, pin)), key)

    def test_swapped_width_and_height_fail(self):
        for key in ('HFC5-2040', 'HFC5-2060', 'HFC5-4060', 'HFC5-2550'):
            points, radii, t, pin = built(f'{key}-B')
            size = cat.SIZES[key]
            swapped = [(math.copysign(size['height'] / 2, x), size['width'] if y > 0 else 0) for x, y in points]
            swapped[2], swapped[5] = (size['height'] / 2, size['width'] / 2), (-size['height'] / 2, size['width'] / 2)
            self.assertTrue(failures(f'{key}-B', (swapped, radii, t, pin)), key)

    def test_wrong_radius_or_thickness_fails(self):
        points, radii, t, pin = built('HFC5-2060-B')
        self.assertTrue(failures('HFC5-2060-B', (points, [r and 1.0 for r in radii], t, pin)))     # the extrusion's R1
        points, radii, t, pin = built('HFC5-2020-B')
        self.assertIn('plate thickness', failures('HFC5-2020-B', (points, radii, 3.0, pin)))

    def rows(self, code, shape=None):
        return checker.evaluate(GEN.parse(code), *measured(*(shape or built(code)))).rows

    def test_reference_height_is_never_counted(self):
        for key in cat.ANGLED:
            rows = self.rows(f'{key}-B')
            h = cat.SIZES[key]['h_ref']
            gap = next(r for r in rows if r[1].startswith(f'({h})'))
            self.assertEqual(gap[0], 'GAP')
            self.assertAlmostEqual(float(gap[3]), h, delta=.006)          # measured on the part, not recomputed
            # only the lower, right and left sides are verified places; the slanted arm follows from the reference height
            self.assertEqual(len([r for r in rows if r[0] is True and ' from the origin' in r[1]]), 3, key)

    def test_a_moved_meeting_point_is_not_judged_but_the_arm_width_is(self):
        points, radii, t, pins = built('HFC45A5-B')
        longer = list(points)
        for i in (3, 4):                                                  # the end face 1 mm further along the arm
            longer[i] = (points[i][0] + math.sin(math.radians(45)), points[i][1] + math.cos(math.radians(45)))
        self.assertEqual(failures('HFC45A5-B', (longer, radii, t, pins)), [])
        wider = list(points)
        for i in (4, 5):
            wider[i] = (points[i][0] - math.cos(math.radians(45)), points[i][1] + math.sin(math.radians(45)))
        self.assertIn('slanted arm width', failures('HFC45A5-B', (wider, radii, t, pins)))

    def test_printed_pin_lengths_are_checked(self):
        for key in CAPS:
            points, radii, t, pins = built(f'{key}-B')
            if key != 'HFC5-2020':
                wrong = [h - .5 for h in pins]
                self.assertTrue(any('above the plate' in n for n in failures(f'{key}-B', (points, radii, t, wrong))), key)

    def test_2020_pins_are_the_shorter_reading_and_never_counted(self):
        self.assertEqual(built('HFC5-2020-B')[3], [2.4, 2.8, 2.8, 2.8, 2.8])
        rows = self.rows('HFC5-2020-B')
        self.assertEqual([r[0] for r in rows if 'pin' in r[1]], ['GAP', 'GAP'])

    def test_every_pin_starts_inside_the_plate(self):
        for design in ('cap', 'l-cap'):
            commands = json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']
            pins = [c['params'] for c in commands if c['command'] == 'solid.cylinder']
            self.assertEqual({p['base'][2] for p in pins}, {'thickness-0.5'})
            self.assertEqual({p['operation'] for p in pins}, {'join'})


if __name__ == '__main__':
    unittest.main()
