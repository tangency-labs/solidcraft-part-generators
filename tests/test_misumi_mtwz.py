"""MISUMI MTWZ and MTUZ: readers, refusals, recipes and the checker, without SolidCraft.

`Model` builds bounds and faces straight from a design recipe (sketch profiles, cylinders, the slot box), so the checker is run against
what the recipe says, and against damaged and mirrored copies of it. It is not a solid kernel: it knows only the features these use.
"""
import copy
import json
import math
import re
import unittest

from runtime import registry, rhai_static
from runtime.check import GAP
from tests import rhai_reader, thread_picks

GEN = next(g for g in registry.generators() if g.id == 'misumi.mtwz.support-unit')
CAT, CHECK = GEN.module('catalogue'), GEN.module('check')
DESIGN = {'fixed': 'mtwz', 'support': 'mtuz'}
FIXED = [f'MTWZ{v}{q}{s}' for v in ('', '-S', '-CP', '-LP') for q in CAT.SIZES for s in ('', '-SET')
         if not (v == '-LP' and q in ('8', '10'))]
CODES = FIXED + [f'MTUZ{q}' for q in CAT.SIZES]


CLAMP = 'clamp screw thread M6 from the slit to the side face'


def evaluate(text, values):
    text = re.sub(r'(\d) mm\b', r'\1', str(text))
    return eval(text, {'__builtins__': {}}, dict(values))


class Model:
    def __init__(self, code):
        part = CAT.parse(code)
        design = DESIGN[part.kind]
        answer = rhai_reader.readers(GEN.dir)[design].parse(code)[0]
        path = GEN.dir / 'parametric' / design / f'{design}.recipe.json'
        commands = [(c['command'], c['params']) for c in json.loads(path.read_text())['commands']]
        rows = {p['name']: p['values'] for c, p in commands if c == 'config.row'}
        given = {**{k[6:]: v for k, v in rows[answer['configuration']].items() if k.startswith('param:')}, **answer['parameters']}
        self.values = {}
        for command, p in commands:
            if command == 'parameters.add' and p['unit'] != 'text':
                self.values[p['name']] = float(given[p['name']]) if p['name'] in given else evaluate(p['expression'], self.values)
        off = {k[9:] for k, v in rows[answer['configuration']].items() if k.startswith('suppress:') and v}
        self.part, self.bodies, self.faces, self.cuts, self.threads, self.spans = part, {}, {}, [], [], []
        self.run([(c, p) for c, p in commands if p.get('name') not in off])
        if 'PlateBlock' in off:
            self.cuts = [c for c in self.cuts if c[0] != 'Stop plate']
        self.floors()

    def number(self, x):
        return float(evaluate(x, self.values))

    def grow(self, name, lo, hi):
        box = self.bodies.get(name)
        self.bodies[name] = (lo, hi) if box is None else ([min(a, b) for a, b in zip(box[0], lo)],
                                                         [max(a, b) for a, b in zip(box[1], hi)])

    def plane(self, body, normal, centroid):
        self.faces.setdefault(body, []).append({'plane_normal': list(normal), 'centroid': list(centroid), 'surface_type': 'plane'})

    def run(self, commands):
        sketch = None
        for command, p in commands:
            if command == 'sketch.create':
                sketch = {'x': self.number(p['plane']['origin'][0])}
            elif command == 'sketch.line':
                sketch['points'] = [(self.number(a), self.number(b)) for a, b in p['points']]
            elif command == 'solid.extrude':
                x, length, points, body = sketch['x'], self.number(p['distance']), sketch['points'], p['body_name']
                ys, zs = [a for a, _ in points], [b for _, b in points]
                self.grow(body, [x, min(ys), min(zs)], [x + length, max(ys), max(zs)])
                area = sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(points, points[1:] + points[:1]))
                for (ay, az), (by, bz) in zip(points, points[1:] + points[:1]):
                    ny, nz = bz - az, ay - by
                    size = math.hypot(ny, nz) * (1 if area > 0 else -1)
                    self.plane(body, (0, ny/size, nz/size), (x + length/2, (ay + by)/2, (az + bz)/2))
            elif command == 'solid.cylinder':
                base = [self.number(v) for v in p['base']]
                radius, height, axis = self.number(p['diameter'])/2, self.number(p['height']), 'XYZ'.index(p['axis'])
                if p['operation'] == 'new':
                    lo = [v - (0 if i == axis else radius) for i, v in enumerate(base)]
                    hi = [v + (height if i == axis else radius) for i, v in enumerate(base)]
                    self.grow(p['body_name'], lo, hi)
                else:
                    self.cuts.append((p['targets'][0], radius, axis, base, height))
            elif command == 'solid.box':
                corner = [self.number(v) for v in p['corner']]
                size = [self.number(p[k]) for k in ('length', 'width', 'height')]
                far = [a + b for a, b in zip(corner, size)]
                for y, way in ((corner[1], 1), (far[1], -1)):
                    self.plane(p['targets'][0], (0, way, 0), ((corner[0] + far[0])/2, y, (corner[2] + far[2])/2))
            elif command == 'solid.thread':
                body, pick = p['faces'][0]['body'], [self.number(v) for v in p['faces'][0]['point']]
                _, _, axis, base, height = [c for c in self.cuts if c[0] == body][-1]                 # its hole is the cut just before it
                length = p['length'] if p['extent'] == 'length' else height - 1                       # the clamp tap opens into the 2 wide slit
                self.threads.append((body, pick, length))
                outside = base[axis] + height                                                         # every thread is taken from the + side
                self.spans.append((body, {'designation': p['designation'], 'axis': [1 if i == axis else 0 for i in range(3)],
                                          'axis_point': [0 if i == axis else v for i, v in enumerate(base)],
                                          'start': outside - length, 'end': outside}))

    def floors(self):
        for body, radius, axis, base, height in self.cuts:
            unit = [1 if i == axis else 0 for i in range(3)]
            middle = [base[i] + unit[i]*height/2 for i in range(3)]
            self.faces.setdefault(body, []).append({'cylinder': {'radius': radius, 'axis': unit, 'origin': base}, 'centroid': middle})
            lo, hi = self.bodies[body]
            for end, way in ((base[axis], 1), (base[axis] + height, -1)):
                if not lo[axis] + .005 < end < hi[axis] - .005:
                    continue
                covered = any(o[0] == body and o[2] == axis and o[1] >= radius - 1e-9
                              and all(abs(o[3][i] - base[i]) < 1e-9 for i in range(3) if i != axis)
                              and o[3][axis] < end - way*1e-6 < o[3][axis] + o[4]
                              for o in self.cuts if o != (body, radius, axis, base, height))
                if not covered:
                    point = list(base)
                    point[axis] = end
                    self.plane(body, [way*v for v in unit], point)

    def replies(self):
        return [copy.deepcopy(t) for body, t in self.spans if body in self.bodies]

    def measurement(self):
        return {'bodies': [{'name': n, 'closed': True, 'bbox': {'min': lo, 'max': hi}} for n, (lo, hi) in self.bodies.items()]}


def failures(part, measurement, faces, threads):
    return [row[1] for row in CHECK.evaluate(part, measurement, faces, threads).rows if row[0] not in (True, GAP)]


def mirrored(measurement, faces, threads):
    def flip(v):
        return [v[0], -v[1], v[2]]
    bodies = [{**b, 'bbox': {'min': [b['bbox']['min'][0], -b['bbox']['max'][1], b['bbox']['min'][2]],
                             'max': [b['bbox']['max'][0], -b['bbox']['min'][1], b['bbox']['max'][2]]}}
              for b in measurement['bodies']]
    out = {}
    for name, listed in faces.items():
        out[name] = [{**f, **({'plane_normal': flip(f['plane_normal']), 'centroid': flip(f['centroid'])} if 'plane_normal' in f else
                              {'cylinder': {**f['cylinder'], 'axis': flip(f['cylinder']['axis']), 'origin': flip(f['cylinder']['origin'])},
                               'centroid': flip(f['centroid'])})}
                     for f in listed]
    return {'bodies': bodies}, out, [{**t, 'axis': flip(t['axis']), 'axis_point': flip(t['axis_point'])} for t in threads]


class Readers(unittest.TestCase):
    def test_python_and_rhai_agree(self):
        codes = CODES + ['MTWZ', 'MTWZ9', 'MTWZ-S9-SET', 'MTWZ-LP8', 'MTWZ-LP10-SET', 'MTUZ9', 'MTUZ10-SET', 'MTWZS10', 'MTWZ-S-10',
                         'MTWZCP12SET', 'MTWZ15SET', 'MTWZ15-S', 'MTWZ-X10', 'MTWZ-SET', 'MTUZ', 'MTAZ10', 'mtwz-cp15-set']
        for code in codes:
            with self.subTest(code=code):
                try:
                    part, wanted = CAT.parse(code), None
                except ValueError as error:
                    wanted = str(error)
                design, answer = rhai_reader.read(GEN.dir, code)
                if wanted is None:
                    self.assertEqual(design, DESIGN[part.kind], answer)
                    got = rhai_reader.readers(GEN.dir)[design].parse(code)[0]
                    self.assertEqual(got['configuration'], CAT.row_name(part))
                    values = CAT.layout(part)
                    self.assertEqual(set(got['parameters']) - {'ordering'}, set(values))
                    for name, value in values.items():
                        self.assertAlmostEqual(float(got['parameters'][name]), float(value), places=9, msg=name)
                else:
                    self.assertIsNone(design)
                    if answer != 'no template':
                        self.assertEqual(answer, wanted)

    def test_refusals_name_the_code_that_is_offered(self):
        for code, word in (('MTWZ-LP8', 'MTWZ-CP8'), ('MTWZ-LP10-SET', 'MTWZ-CP10-SET'), ('MTUZ12-SET', 'MTWZ12-SET'),
                           ('MTWZS10', 'MTWZ-S10'), ('MTWZCP12SET', 'MTWZ-CP12-SET')):
            with self.subTest(code=code):
                with self.assertRaises(ValueError) as caught:
                    CAT.parse(code)
                self.assertIn(word, str(caught.exception))
                CAT.parse(word)


class ReaderDepth(unittest.TestCase):
    def test_readers_stay_under_solidcrafts_expression_depth(self):
        for path in GEN.dir.glob('parametric/*/generator.rhai'):
            self.assertEqual([x for x in rhai_static.nesting(path.read_text()) if x[1] >= x[2]], [], path.parent.name)


class Shapes(unittest.TestCase):
    def test_every_offered_code_passes_its_own_check(self):
        for code in CODES:
            with self.subTest(code=code):
                model = Model(code)
                self.assertEqual(failures(model.part, model.measurement(), model.faces, model.replies()), [])
                self.assertEqual(sorted(model.bodies), sorted(CHECK.body_names(model.part)))

    def test_threads_sit_on_a_hole_of_the_model(self):
        for code in ('MTWZ8', 'MTWZ-S8', 'MTWZ-LP15-SET'):
            model = Model(code)
            count = 2 if model.part.variant == 'N' else 3
            self.assertEqual(len([t for t in model.threads if t[0] in model.bodies]), count)
        # picked while the recipe is built, at its seed values, on the 5 mm tap holes
        commands = json.loads((GEN.dir / 'parametric/mtwz/mtwz.recipe.json').read_text())['commands']
        self.assertEqual(thread_picks.check_picks(self, commands, 'mtwz'), 3)
        for thread, _, live in thread_picks.picks(commands):
            on = [c for c in thread_picks.walls(thread_picks.pick_of(thread), live) if c['radius'] == 2.5]
            self.assertTrue(on, thread['name'])
            if thread['extent'] == 'length':
                self.assertLessEqual(thread['length'], max(c['height'] for c in on))

    def test_a_screw_thread_shorter_than_printed_fails(self):
        """The page prints a depth of 12: PASS rows. The clamp screw thread is drawn from the slit to the side face without a length: a GAP row."""
        for code in ('MTWZ8', 'MTWZ-S12', 'MTWZ-LP15-SET'):
            model = Model(code)
            threads, face = model.replies(), float(CAT.UNITS[model.part.q]['L'])
            rows = {row[1]: row[0] for row in CHECK.evaluate(model.part, model.measurement(), model.faces, threads).rows}
            self.assertEqual({rows[f'M6 thread at y {y}: {what}'] for y in (-10, 10) for what in ('size', 'starts at the stop plate face', 'depth')}, {True})
            self.assertEqual(rows.get(CLAMP), None if model.part.variant == 'N' else GAP)
            for start, end, bad in ((face - .1, face, ['depth']), (face - 11, face, ['depth']), (face - 12, face - 11.9, ['starts at the stop plate face', 'depth'])):
                cut = [dict(t, start=start, end=end) if t['axis_point'][1] == -10 else t for t in threads]
                self.assertEqual(failures(model.part, model.measurement(), model.faces, cut), [f'M6 thread at y -10: {b}' for b in bad], (code, start))
            self.assertIn('M6 thread at y 10: size', failures(model.part, model.measurement(), model.faces, threads[:1]))

    def test_the_clamp_screw_thread_reaches_the_slit_on_every_plate(self):
        """0.1.0 and 0.1.1 drew it 15.5 long on the 52 wide large plate too, where the wall is 25."""
        for code, wall in (('MTWZ-S8', 15.5), ('MTWZ-CP15', 15.5), ('MTWZ-LP12', 25), ('MTWZ-LP15-SET', 25)):
            model = Model(code)
            threads = model.replies()
            clamp = next(t for t in threads if t['axis'][1])
            self.assertEqual(clamp['end'] - clamp['start'], wall)
            for short in ({'start': clamp['end'] - 15.4}, {'end': clamp['end'] - 1}):
                cut = [dict(t, **short) if t['axis'][1] else t for t in threads]
                self.assertEqual(failures(model.part, model.measurement(), model.faces, cut), [CLAMP], code)

    def test_the_mirror_image_of_a_plate_fails(self):
        for code in ('MTWZ-S8', 'MTWZ-CP10', 'MTWZ-LP15-SET'):
            with self.subTest(code=code):
                model = Model(code)
                found = failures(model.part, *mirrored(model.measurement(), model.faces, model.replies()))
                self.assertTrue(any('right (+Y)' in name for name in found), found)
                self.assertTrue(any('left (-Y)' in name for name in found), found)

    def test_swapped_letters_fail(self):
        for code, pairs in (('MTWZ-S15', (('A', 'F'), ('B', 'T'), ('C', 'J'), ('h', 'J'), ('H', 'G'), ('L', 'R'), ('l', 'X'), ('d', 'E'))),
                            ('MTUZ10', (('A', 'F'), ('J', 'h'), ('V', 'F'), ('U', 'N'), ('T', 'd')))):
            model = Model(code)
            table = CAT.UNITS if model.part.kind == 'fixed' else CAT.SUPPORT
            row = dict(table[model.part.q])
            for a, b in pairs:
                with self.subTest(code=code, swapped=a + '/' + b):
                    self.assertNotEqual(row[a], row[b])
                    try:
                        table[model.part.q] = {**row, a: row[b], b: row[a]}
                        self.assertTrue(failures(model.part, model.measurement(), model.faces, model.replies()))
                    finally:
                        table[model.part.q] = row

    def test_the_relief_arc_leaves_the_printed_web_to_the_bore(self):
        """p.822: X (S), 5 (CP) and 8 (LP) run from the shaft bore E to the arc, not from the side face."""
        for code, web, radius, bore in (('MTWZ-S8', 4.5, 10, 6), ('MTWZ-S15', 5.5, 10, 12), ('MTWZ-CP10', 5, 10, 8),
                                        ('MTWZ-LP15', 8, 15, 12)):
            with self.subTest(code=code):
                arc = [c for c in Model(code).cuts if c[0] == 'Stop plate' and c[2] == 0 and c[3][1] > 0 and c[1] == radius]
                self.assertEqual(len(arc), 1)
                self.assertAlmostEqual(arc[0][3][1] - radius - bore/2, web)

    def test_a_wrong_table_value_fails(self):
        for code, table, key in (('MTWZ8', CAT.UNITS, 'H'), ('MTWZ12', CAT.UNITS, 'l1'), ('MTWZ-CP10', CAT.ACCESSORY, 'collar_od'),
                                 ('MTUZ15', CAT.SUPPORT, 'N'), ('MTWZ-S12', CAT.UNITS, 'R')):
            model = Model(code)
            row = dict(table[model.part.q])
            try:
                table[model.part.q] = {**row, key: str(float(row[key]) + 1)}
                self.assertTrue(failures(model.part, model.measurement(), model.faces, model.replies()), (code, key))
            finally:
                table[model.part.q] = row

    def test_end_faces_are_no_floor_and_a_floor_in_the_bore_is(self):
        row = 'support side no floor in the bearing bore'
        model = Model('MTWZ-S8-SET')
        lo, hi = model.bodies['Support side housing']
        h = float(CAT.UNITS['8']['h'])
        for x, way in ((lo[0], -1), (hi[0], 1)):                 # the end faces SolidCraft reports, centered across
            model.plane('Support side housing', (way, 0, 0), (x, 0, h + 1))
        model.faces['Support side housing'].append({'surface_type': 'cylinder', 'plane_normal': [1, 0, 0],
                                                    'centroid': [(lo[0] + hi[0])/2, 0, h]})
        self.assertNotIn(row, failures(model.part, model.measurement(), model.faces, model.replies()))
        model.plane('Support side housing', (-1, 0, 0), ((lo[0] + hi[0])/2, 0, h))
        self.assertIn(row, failures(model.part, model.measurement(), model.faces, model.replies()))

    def test_the_nut_recess_floor_is_found_off_center_and_only_at_its_depth(self):
        row = 'nut recess ends at l + l1'
        for code in ('MTWZ-S8', 'MTWZ-LP15'):
            model = Model(code)
            end = float(CAT.UNITS[model.part.q]['l']) + float(CAT.UNITS[model.part.q]['l1'])
            floors = [f for f in model.faces['Stop plate'] if f.get('plane_normal') == [-1, 0, 0]
                      and abs(f['centroid'][0] - end) < .001]
            self.assertEqual(len(floors), 1, code)
            floors[0]['centroid'][1] -= .3                        # the relief arc's bite, -S and -CP
            floors[0]['centroid'][2] -= .35                       # the slot above the bore, every plate
            self.assertNotIn(row, failures(model.part, model.measurement(), model.faces, model.replies()), code)
            floors[0]['centroid'][1] -= 1.5                       # a recess off the axis
            self.assertIn(row, failures(model.part, model.measurement(), model.faces, model.replies()), code)
            floors[0]['centroid'][1] += 1.5
            floors[0]['centroid'][0] += .5
            self.assertIn(row, failures(model.part, model.measurement(), model.faces, model.replies()), code)
            model.faces['Stop plate'].remove(floors[0])
            self.assertIn(row, failures(model.part, model.measurement(), model.faces, model.replies()), code)

    def test_the_wrong_part_fails(self):
        model = Model('MTWZ-S12')
        for code in ('MTWZ12', 'MTWZ-CP12', 'MTWZ-S12-SET', 'MTWZ-S10'):
            self.assertTrue(failures(CAT.parse(code), model.measurement(), model.faces, model.replies()), code)


if __name__ == '__main__':
    unittest.main()
