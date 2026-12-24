"""MISUMI toggle clamps: printed values, both code readers, the check, the recipes and the codes."""
import copy
import dataclasses
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

ID = 'misumi.mc01.toggle-clamp'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
STEPS = {d: json.loads((GEN.dir / 'parametric' / d / (d + '.recipe.json')).read_text())['commands'] for d in READERS}


def codes(valid=True):
    return [c.code for c in GEN.codes() if c.valid == valid]


def python(code):
    try:
        return GEN.parse(code), None
    except ValueError as error:
        return None, str(error)


def number(text, values):
    if isinstance(text, (int, float)):
        return float(text)
    return float(eval(text, {'__builtins__': {}}, values))


def build(design, code):
    """(measurement, faces by body, threads) of one configuration row of a recipe: the untrimmed surfaces of every feature that the row
    does not suppress. No CAD kernel; it holds positions, not the solid."""
    steps = STEPS[design]
    row = next(c['params']['values'] for c in steps if c['command'] == 'config.row' and c['params']['name'] == code)
    values = {}
    for c in steps:
        if c['command'] == 'parameters.add' and c['params']['unit'] != 'text':
            name = c['params']['name']
            values[name] = number(row.get('param:' + name, c['params']['expression']), values)
    n = lambda e: number(e, values)
    off = lambda name: row.get('suppress:' + name, False)
    faces, points, threads, sketches = {}, {}, [], {}
    sketch = None

    def plane(body, axis, at, centroid):
        normal = [0, 0, 0]
        normal[axis] = 1
        centroid = list(centroid)
        centroid[axis] = at
        faces[body].append({'plane_normal': normal, 'centroid': centroid})

    def cylinder(body, axis, origin, radius):
        direction = [0, 0, 0]
        direction[axis] = 1
        faces[body].append({'cylinder': {'axis': direction, 'origin': list(origin), 'radius': radius}, 'centroid': list(origin)})

    def body_of(p):
        body = p.get('body_name') or p['targets'][0]
        faces.setdefault(body, [])
        points.setdefault(body, [])
        return body

    for c in steps:
        kind, p = c['command'], c['params']
        if kind == 'sketch.create':
            sketch = sketches[p['name']] = {'z': n(p['offset']), 'lines': [], 'arcs': []}
        elif kind == 'sketch.line':
            sketch['lines'].append([[n(x) for x in q] for q in p['points']])
        elif kind == 'sketch.arc.three_point':
            sketch['arcs'].append([[n(x) for x in p[k]] for k in ('start', 'through', 'end')])
        elif kind == 'solid.box' and not off(p['name']):
            body = body_of(p)
            lo = [n(x) for x in p['corner']]
            hi = [lo[0] + n(p['length']), lo[1] + n(p['width']), lo[2] + n(p['height'])]
            assert all(a < b for a, b in zip(lo, hi)), (code, p['name'], lo, hi)
            middle = [(a + b) / 2 for a, b in zip(lo, hi)]
            for axis in range(3):
                plane(body, axis, lo[axis], middle)
                plane(body, axis, hi[axis], middle)
            points[body] += [lo, hi]
        elif kind == 'solid.cylinder' and not off(p['name']):
            body = body_of(p)
            axis = 'XYZ'.index(p['axis'])
            base, radius = [n(x) for x in p['base']], n(p['diameter']) / 2
            assert radius > 0 and n(p['height']) > 0, (code, p['name'])
            cylinder(body, axis, base, radius)
            if p['operation'] != 'cut':
                for end in (0, n(p['height'])):
                    for sign in (-1, 1):
                        points[body].append([base[i] + (end if i == axis else sign * radius) for i in range(3)])
        elif kind == 'solid.cone' and not off(p['name']):
            body = body_of(p)
            base, height = [n(x) for x in p['base']], n(p['height'])
            for z, d in ((0, p['diameter']), (height, p['top_diameter'])):
                for sign in (-1, 1):
                    points[body].append([base[0] + sign * n(d) / 2, base[1] + sign * n(d) / 2, base[2] + z])
        elif kind == 'solid.extrude' and not off(p['name']):
            body, s = body_of(p), sketches[p['sketch']]
            middle_z = s['z'] + n(p['distance']) / 2
            for a, b in s['lines']:
                assert a != b, (code, p['name'], 'zero-length line')
                plane(body, 1, a[1], [(a[0] + b[0]) / 2, a[1], middle_z])
            for start, through, end in s['arcs']:
                y = (start[1] + end[1]) / 2
                cylinder(body, 2, [start[0], y, s['z']], abs(end[1] - start[1]) / 2)
        elif kind == 'solid.thread' and not off(p['name']):
            row_text = next(x['params']['values'] for x in steps if x['command'] == 'config.row' and x['params']['name'] == code)
            rod = next(f['cylinder'] for f in faces['Spindle'] if 'cylinder' in f)
            threads.append({'designation': row_text['param:thread'], 'axis': rod['axis'], 'axis_point': rod['origin']})
    bodies = [{'name': name, 'closed': True, 'bbox': {'min': [min(q[i] for q in pts) for i in range(3)],
                                                      'max': [max(q[i] for q in pts) for i in range(3)]}}
              for name, pts in points.items()]
    return {'bodies': bodies}, faces, threads


BUILT = {code: build(GEN.parse(code).design, code) for code in codes()}


def failures(part, built):
    return [r[1] for r in checker.evaluate(part, *built).rows if r[0] is False]


def changed(code, **values):
    part = GEN.parse(code)
    return dataclasses.replace(part, size=dict(part.size, **values))


def mirrored(built):
    measurement, faces, threads = copy.deepcopy(built)
    for body in measurement['bodies']:
        lo, hi = body['bbox']['min'], body['bbox']['max']
        lo[0], hi[0] = -hi[0], -lo[0]
    for group in faces.values():
        for face in group:
            face['centroid'][0] *= -1
            if 'cylinder' in face:
                face['cylinder']['origin'][0] *= -1
    return measurement, faces, threads


class Printed(unittest.TestCase):
    def test_base_plates(self):
        """p.1780-1781 and p.1791 typed a second time: width, depth, thickness, slot end pitches, row pitch, slot width and length."""
        want = {'MC01-1': (23.8, 23.8, 1.5, 11.1, 15.9, 15.9, 4.4, 6.8), 'MC01-2B': (23.8, 23.8, 1.5, 11.1, 15.9, 15.9, 4.4, 6.8),
                'MC01-3': (37, 36, 2, 25.4, 27, 22, 5.5, 6.3), 'MC01-4': (38.3, 35, 3, 20.8, 25.4, 22.2, 6.7, 9),
                'MC01-10': (57, 57.2, 4, 41.3, 41.3, 41.3, 8.3, 8.3), 'MC01H-3': (37, 36, 2, 25.4, 27, 22, 5.5, 6.3),
                'MC01H-4': (38, 35, 3, 20.8, 25.4, 22.2, 6.7, 9), 'MC04-6': (24, 28, 1.5, 9, 14, 19.5, 4, 6.5),
                'MC04-7': (33, 44, 3, 18, 18, 30, 6.2, 6.2), 'MC04-8': (43, 50, 3, 24, 24, 33, 8.5, 8.5),
                'MC04-9': (33, 64, 3, 17, 17, 48, 6.2, 6.2)}
        for code, sizes in want.items():
            row = cat.FLANGE[code]
            self.assertEqual(tuple(row[k] for k in ('base_w', 'base_d', 'base_t', 'px_in', 'px_out', 'py', 'hole_w', 'hole_l')), sizes, code)
            self.assertAlmostEqual((row['px_out'] - row['px_in']) / 2, row['hole_l'] - row['hole_w'], msg=code)

    def test_arms(self):
        """arm underside, arm thickness, reach, thread."""
        want = {'MC01-1': (9.7, 3, 23, 'M4'), 'MC01-2': (7.6, 6.8, 21.1, 'M4'), 'MC01-2B': (25, 6.8, 40, 'M5'), 'MC01-3': (25.1, 12.7, 56.9, 'M6'),
                'MC01-4': (34.9, 13, 71.4, 'M8'), 'MC01-10': (44.5, 19, 108, 'M10'), 'MC01H-3': (41.6, 12.7, 56.9, 'M6'),
                'MC01H-4': (54, 13, 71.5, 'M8'), 'MC04-6': (27, 5, 29, 'M4'), 'MC04-8': (38, 16, 63, 'M8'), 'MC04-9': (30, 16, 72.5, 'M8')}
        for code, values in want.items():
            self.assertEqual(tuple(cat.FLANGE[code][k] for k in ('arm_z', 'arm_t', 'reach', 'thread')), values, code)
        self.assertEqual((cat.FLANGE['MC04-7']['arm_z'], cat.FLANGE['MC04-7']['arm_t'], cat.FLANGE['MC04-7']['spindle_x']), (21.5, 13, 27.9))

    def test_long_arm(self):
        """p.1790: plate width, gap, plate, hole pitch, hole height, hole, arm height above the plate bottom, arm, reach, handle height."""
        want = {'MC04-1LS': (25.4, 4, 2, 15.9, 4.75, 4.4, 27.25, 8, 51, 85.7), 'MC04-2LS': (25.4, 6, 3, 12.7, 6.35, 5.2, 34.5, 9.6, 57.7, 116),
                'MC04-3LS': (34.9, 6, 3, 19, 7.1, 7.2, 46.8, 16, 114, 156), 'MC04-4LS': (49.2, 8, 3, 31.8, 9.5, 8.7, 67.2, 19, 179.6, 229)}
        keys = ('base_w', 'gap', 'plate_t', 'hole_px', 'hole_z', 'hole_d', 'arm_z', 'arm_t', 'reach', 'grip_z1')
        for code, values in want.items():
            self.assertEqual(tuple(cat.STRAIGHT[code][k] for k in keys), values, code)

    def test_scaled_names_are_columns(self):
        for row in list(cat.FLANGE.values()) + list(cat.STRAIGHT.values()):
            for name in (row['scaled'] + ';' + (row['reference'] or '')).split(';'):
                if name:
                    self.assertIn(name, row, row['key'])

    def test_stainless_without_pad(self):
        self.assertEqual([c for c, r in cat.FLANGE.items() if r['tip'] == 'none'], ['MC01-S3', 'MC01-S4'])


class Codes(unittest.TestCase):
    def test_accepted_by_one_design(self):
        self.assertEqual(len(codes()), 23)
        for code in codes():
            part, message = python(code)
            self.assertIsNotNone(part, message)
            self.assertEqual(rhai_reader.read(GEN.dir, code), (part.design, None), code)

    def test_refused_with_the_same_words(self):
        for code in codes(False):
            part, message = python(code)
            self.assertIsNone(part, code)
            self.assertEqual(rhai_reader.read(GEN.dir, code), (None, message), code)

    def test_right_code_is_named(self):
        for code, right in (('MC04-1', 'MC04-1LS'), ('MC01H-S3', 'MC01H-3'), ('MC01-S10', 'MC01-10'), ('MC01-2LS', 'MC04-2LS')):
            self.assertIn(right, python(code)[1])

    def test_spellings(self):
        self.assertEqual(GEN.parse('mc01h 4').code, 'MC01H-4')
        self.assertEqual(GEN.parse('MC042LS').code, 'MC04-2LS')


class Check(unittest.TestCase):
    def test_every_recipe_row_passes(self):
        for code in codes():
            self.assertEqual(failures(GEN.parse(code), BUILT[code]), [], code)

    def test_mirrored_clamp_fails(self):
        for code in codes():
            self.assertTrue(failures(GEN.parse(code), mirrored(BUILT[code])), code)

    def test_swapped_and_wrong_values_fail(self):
        wrong = (('MC01-4', dict(base_w=35, base_d=38.3)), ('MC01-4', dict(px_in=15.9, px_out=20.5)), ('MC01-3', dict(py=27)),
                 ('MC01-3', dict(arm_z=12.7, arm_t=25.1)), ('MC01-10', dict(reach=63)), ('MC01-1', dict(spindle_x=23)),
                 ('MC01-1', dict(block_top=23)), ('MC04-6', dict(slot_in=6, slot_len=16.3)), ('MC04-7', dict(spindle_len=0, stud_top=21.5)),
                 ('MC04-8', dict(grip_z1=86)), ('MC04-2LS', dict(hole_px=6.35, hole_z=12.7)), ('MC04-2LS', dict(to_right=57.7)),
                 ('MC04-3LS', dict(gap=3, plate_t=6)), ('MC04-4LS', dict(to_left=50)), ('MC04-4LS', dict(spindle_len=63)),
                 ('MC01-2', dict(thread='M5', thread_d=5)))
        for code, values in wrong:
            self.assertTrue(failures(changed(code, **values), BUILT[code]), (code, values))

    def test_scaled_values_are_never_passed(self):
        rows = checker.evaluate(GEN.parse('MC01H-3'), *BUILT['MC01H-3']).rows
        for text in ('spindle stud top', 'pivot height, top of the linkage', 'arm hole for the spindle', 'spindle axis', 'overall length'):
            for row in rows:
                if row[1].startswith(text):
                    self.assertEqual(row[0], checker.GAP, row[1])


    def test_unprinted_positions_are_gaps(self):
        """p.1791 MC04-8: 52.2 + 10.8 = the reach 63 and meet at the arm bend, so neither places the slot; the inner end center is
        63 - 17/2 - 42.9 from the base edge. No bolt bottom at base level has a printed dimension of its own."""
        for code in ('MC04-8', 'MC04-S8'):
            row = cat.FLANGE[code]
            self.assertAlmostEqual(row['slot_in'], 63 - 17 / 2 - 42.9)
            self.assertAlmostEqual(52.2 + 10.8, row['reach'])
            rows = checker.evaluate(GEN.parse(code), *BUILT[code]).rows
            self.assertEqual([r[0] for r in rows if r[1] == 'arm slot, inner end'], [checker.GAP], code)
        for code, row in cat.FLANGE.items():
            if row['tip_bottom'] == 0:
                for r in checker.evaluate(GEN.parse(code), *BUILT[code]).rows:
                    if r[1] == 'spindle head or pad bottom above the base':
                        self.assertEqual(r[0], checker.GAP, code)


class Recipes(unittest.TestCase):
    def test_thread_point_lies_on_the_rod(self):
        for design, steps in STEPS.items():
            thread = next(c['params'] for c in steps if c['command'] == 'solid.thread')
            point = thread['faces'][0]['point']
            build_row = steps[-1]['params']['row']
            _, faces, _ = build(design, build_row)
            rod = next(f['cylinder'] for f in faces['Spindle'] if 'cylinder' in f)
            self.assertAlmostEqual(math.dist(point[:2], rod['origin'][:2]), rod['radius'], msg=design)
            self.assertTrue(all(isinstance(v, (int, float)) for v in point))

    def test_round_cuts_are_suppressed_before_the_slot_rows_would_double_them(self):
        steps = STEPS['mc01-flange-clamp']
        names = [c['params'].get('feature') for c in steps if c['command'] == 'timeline.suppress']
        for tag in ('LeftNear', 'LeftFar', 'RightNear', 'RightFar'):
            self.assertIn('Hole' + tag, names)
        self.assertIn('ArmHole', names)


if __name__ == '__main__':
    unittest.main()
