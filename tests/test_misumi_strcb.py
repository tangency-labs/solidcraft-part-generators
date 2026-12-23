"""MISUMI stopper bolts, stopper screws and locating bolts: the printed values, the two code readers, and the check on the shape
the recipes draw (worked out here from the sketch points, with no SolidCraft)."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from runtime.check import GAP
from tests import rhai_reader

ID = 'misumi.strcb.stopper-bolt'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
ROOT3 = math.sqrt(3)
HEXAGON = checker.HEXAGON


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


def recipe(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


class Shape:
    """What SolidCraft would report for the recipe with the row and parameters the reader gives, changed by `change`."""

    def __init__(self, code, change=None):
        design, message = rhai_reader.read(GEN.dir, code)
        assert design, message
        reply = READERS[design].parse(code)[0]
        commands = recipe(design)
        row = next(c['params'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
        given = {k.removeprefix('param:'): v for k, v in row['values'].items()}
        given.update(reply['parameters'])
        given.update(change or {})
        self.suppressed = given.get('suppress:SocketCut', False)
        self.values = {}
        for c in commands:
            if c['command'] == 'parameters.add':
                p = c['params']
                value = given.get(p['name'], p['expression'])
                self.values[p['name']] = str(value) if p['unit'] == 'text' else self.at(value)
        self.sketches, name = {}, None
        for c in commands:
            if c['command'] == 'sketch.create':
                name, offset = c['params']['name'], c['params'].get('offset', 0)
                self.sketches[name] = dict(offset=self.at(offset), lines=[], arcs=[])
            elif c['command'] == 'sketch.line':
                self.sketches[name]['lines'] += [[self.at(x), self.at(y)] for x, y in c['params']['points']]
            elif c['command'] == 'sketch.arc.three_point':
                self.sketches[name]['arcs'].append([[self.at(x), self.at(y)] for x, y in
                                                    (c['params'][k] for k in ('start', 'through', 'end'))])
        self.commands = commands

    def at(self, value):
        if not isinstance(value, str):
            return float(value)
        return float(eval(value, {'__builtins__': {}}, dict(self.values, sqrt=math.sqrt, abs=abs)))

    def command(self, name):
        return next((c['params'] for c in self.commands if c['params'].get('name') == name and c['command'].startswith('solid.')), None)

    def hexagon(self, sketch):
        return 2 * abs(self.sketches[sketch]['lines'][0][1]) * ROOT3 / 2

    def flats(self, af, x, inward=False):
        sign = -1 if inward else 1
        return [{'plane_normal': [0, sign * y, sign * z], 'centroid': [x, y * af / 2, z * af / 2], 'surface_type': 'plane'}
                for y, z in HEXAGON]

    def corners(self, af, x0, x1):
        out = []
        for k in range(6):
            y, z = af / ROOT3 * math.sin(k * math.pi / 3), af / ROOT3 * math.cos(k * math.pi / 3)
            out.append({'start': [x0, y, z], 'mid': [(x0 + x1) / 2, y, z], 'end': [x1, y, z]})
        return out

    @staticmethod
    def ring(x, r):
        return {'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]}

    @staticmethod
    def cylinder(x, r):
        return {'cylinder': {'radius': r, 'origin': [x, 0, 0], 'axis': [1, 0, 0]}}

    def profile(self):
        sketch = self.sketches.get('BoltProfile') or self.sketches['ScrewProfile']
        return sketch, sketch['lines'] + [p for arc in sketch['arcs'] for p in (arc[0], arc[2])]

    def bolt(self):
        sketch, vertices = self.profile()
        half = self.values['thread_d'] / 2
        limit = self.values.get('head_r', 1e9)
        rings = {(round(x, 9), round(r, 9)) for x, r in vertices if 1e-9 < r < limit - 1e-9}
        edges = [self.ring(x, r) for x, r in sorted(rings)]
        ends = [x for x, r in vertices if abs(r - half) < 1e-9]
        faces = [self.cylinder(min(ends), half)]
        total = max(x for x, _ in vertices)
        if 'HeadSection' in self.sketches:
            af = self.hexagon('HeadSection')
            corner = af / ROOT3
            if 'thread_end' in self.values and 'tip_z' not in self.values:        # the crown of a round head
                (x1, r1) = sketch['arcs'][0][2]
                centre = (x1 * x1 + r1 * r1) / (2 * x1)
                start = centre - math.sqrt(centre * centre - corner * corner)
            else:                                                                  # the cone on the outer face
                lines = sketch['lines']
                index = next(i for i, p in enumerate(lines) if abs(p[0]) < 1e-9 and p[1] > 0)
                (xa, ra), (xb, rb) = lines[index], lines[index + 1]
                start = xa + (xb - xa) * (corner - ra) / (rb - ra)
            faces += self.flats(af, (start + self.values['head_h']) / 2)
            edges += self.corners(af, start, self.values['head_h'])
        cut = self.command('SocketCut')
        if cut and not self.suppressed:
            af, x0 = self.hexagon('SocketSection'), self.sketches['SocketSection']['offset']
            x1 = x0 + self.at(cut['distance'])
            faces += self.flats(af, (x0 + x1) / 2, inward=True)
            edges += self.corners(af, x0, x1)
        return faces, edges, total

    def thread(self):
        p = self.command('BoltThread')
        _, vertices = self.profile()
        ends = [x for x, r in vertices if abs(r - self.values['thread_d'] / 2) < 1e-9]
        end = max(ends)
        start = min(ends) if p['extent'] == 'full' else end - self.at(p['length'])
        return {'designation': self.values['thread_size'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': start, 'end': end}

    def nut(self):
        lines = self.sketches['NutProfile']['lines']
        half, limit = self.values['thread_d'] / 2, self.values['head_r']
        af = self.hexagon('NutSection')
        corner = af / ROOT3
        low, high = min(x for x, _ in lines), max(x for x, _ in lines)
        (xa, ra), (xb, rb) = lines[2], lines[3]
        far = xa + (xb - xa) * (corner - ra) / (rb - ra)
        faces = [self.cylinder(low, half)] + self.flats(af, (low + far) / 2)
        edges = [self.ring(x, r) for x, r in lines if r < limit - 1e-9] + self.corners(af, low, far)
        return faces, edges, low, high

    def measured(self):
        faces, edges, total = self.bolt()
        half = max(self.values.get('hex_b', 0) / ROOT3, self.values['thread_d'] / 2)
        bodies = [{'closed': True, 'bbox': {'min': [0, -half, -half], 'max': [total, half, half]}}]
        all_faces, all_edges = [faces], [edges]
        if 'NutProfile' in self.sketches:
            nut_faces, nut_edges, low, high = self.nut()
            bodies.append({'closed': True, 'bbox': {'min': [low, -half, -half], 'max': [high, half, half]}})
            all_faces.append(nut_faces)
            all_edges.append(nut_edges)
        return {'bodies': bodies}, all_faces, all_edges, [self.thread()]


def rows(code, measurement):
    return checker.evaluate(GEN.parse(code), *measurement).rows


def failed(code, measurement):
    return [r[1] for r in rows(code, measurement) if r[0] is False]


def mirrored(measurement):
    body, faces, edges, threads = measurement
    total = body['bodies'][0]['bbox']['max'][0]
    flip = lambda p: [total - p[0], p[1], p[2]]
    bodies = [dict(b, bbox={'min': flip(b['bbox']['max']), 'max': flip(b['bbox']['min'])}) for b in body['bodies']]
    edges = [[{k: flip(v) for k, v in e.items()} for e in part] for part in edges]
    faces = [[dict(f, centroid=flip(f['centroid'])) if 'centroid' in f else f for f in part] for part in faces]
    threads = [dict(t, axis=[-1, 0, 0], axis_point=[total, 0, 0]) for t in threads]
    return {'bodies': bodies}, faces, edges, threads


VALID = [c.code for c in GEN.codes() if c.valid]


class Printed(unittest.TestCase):
    def test_stopper_rows(self):
        # M: B, H, (l), (r), l1, B1, L range; 2019 US p.1697, typed from the page.
        printed = {3: (5.5, 2, 1, .1, None, None, 10, 30), 4: (7, 2.8, 2.1, .2, 2.2, 2, 15, 60), 5: (8, 3.5, 2.4, .2, 2.8, 2.5, 15, 60),
                   6: (10, 4, 3, .3, 3, 3, 20, 60), 8: (13, 5.5, 3.7, .4, 4, 4, 25, 60), 10: (17, 7, 4.5, .5, 5, 5, 30, 70),
                   12: (19, 8, 5.2, .5, 6, 6, 35, 80)}
        self.assertEqual({m: tuple(r[k] for k in ('B', 'H', 'l', 'r', 'l1', 'B1', 'length_min', 'length_max'))
                          for m, r in cat.STOPPER.items()}, printed)

    def test_round_head_and_tip_rows(self):
        head = {4: (2.8, 8, .2, 2.1, 2.2, 2, 7), 5: (3.5, 8, .2, 2.4, 2.8, 2.5, 8), 6: (4, 10, .3, 3, 3, 3, 10),
                8: (5.5, 12, .4, 3.7, 4, 4, 13), 10: (7, 16, .5, 4.5, 5, 5, 17), 12: (8, 20, .5, 5.2, 6, 6, 19),
                16: (10, 25, .6, 6, None, None, 24)}
        self.assertEqual({m: tuple(r[k] for k in ('H', 'SR2', 'r', 'l1', 'l2', 'B1', 'B')) for m, r in cat.ROUND_HEAD.items()}, head)
        tip = {4: (3, 2, 3), 5: (3, 3, 4), 6: (3.5, 4.5, 4), 8: (5, 6, 5), 10: (5.5, 7, 5), 12: (7, 9, 8), 16: (9, 12, 10)}
        self.assertEqual({m: (r['Z'], r['d'], r['SR1']) for m, r in cat.ROUND_TIP.items()}, tip)
        self.assertEqual({m: (r['T'], r['T1']) for m, r in cat.NUT.items()},
                         {4: (3.2, 4), 5: (4, 4), 6: (5, 4), 8: (6.5, 5), 10: (8, 6), 12: (10, 6), 16: (13, 8)})

    def test_screw_rows_pitches_and_lengths(self):
        # p.1697 Stopper Screws: M: pitch, B1, l, (d), L.
        printed = {4: (.5, 2, 2.5, 2.5, '20 25 30 35 40'), 5: (.5, 2.5, 3, 3.5, '20 25 30 35 40'), 6: (.75, 3, 3.5, 4, '30 35 40 45 50 60'),
                   8: (.75, 4, 5, 4.5, '30 35 40 45 50 60'), 10: (1, 5, 6, 7, '40 45 50 60 70'), 12: (1, 6, 8, 8.5, '40 45 50 60 70 80')}
        self.assertEqual({m: (r['pitch'], r['B1'], r['l'], r['d'], ' '.join(cat.lengths_of('STSCC', str(m)))) for m, r in cat.SCREW.items()},
                         printed)
        fine = {3: None, 4: .5, 5: .5, 6: .75, 8: .75, 10: 1, 12: 1}
        coarse = {3: .5, 4: .7, 5: .8, 6: 1, 8: 1.25, 10: 1.5, 12: 1.75, 16: 2}
        self.assertEqual({m: r['pitch_fine'] for m, r in cat.STOPPER.items()}, fine)
        self.assertEqual({m: r['pitch_coarse'] for m, r in cat.STOPPER.items()}, {m: coarse[m] for m in fine})
        for table in (cat.ROUND_HEAD, cat.ROUND_TIP):
            self.assertEqual({m: (r['pitch_fine'], r['pitch_coarse']) for m, r in table.items()},
                             {m: (fine.get(m) or 1.5, coarse[m]) for m in table})

    def test_locating_bolt_lengths(self):
        # p.1696 L tables, typed from the page.
        short = {4: '20', 5: '20', 6: '20 25 30 40 50', 8: '25 30 40 50 60', 10: '30 40 50 60 70', 12: '40 50 60 70 80'}
        long = '30 35 40 50 60 70 80'
        head = {4: '10 15 20 25 30 35 40', 5: '10 15 20 25 30 35 40 50', 6: '15 20 25 30 35 40 50',
                8: '15 20 25 30 35 40 50 60 70 80', 10: long, 12: long, 16: '50 60 70 80'}
        tip = dict(head)
        tip.update({4: '15 20 25 30 35 40', 5: '15 20 25 30 35 40 50'})
        for typ, table in (('STCB', head), ('STBB', head), ('STCA', tip), ('STBA', tip), ('STCBM', short), ('STBBS', short),
                           ('SSTBB', short), ('STCCM', short), ('STBC', short), ('STCAM', short), ('STBAS', short)):
            with self.subTest(typ=typ):
                self.assertEqual({int(m): ' '.join(cat.lengths_of(typ, m)) for m in cat.sizes(typ)}, table)

    def test_round_tip_heads(self):
        printed = {4: (7, 8.1, 2.8, 2.1, .2), 5: (8, 9.2, 3.5, 2.4, .2), 6: (10, 11.5, 4, 3, .3), 8: (13, 15, 5.5, 3.7, .4),
                   10: (17, 19.6, 7, 4.5, .5), 12: (19, 21.9, 8, 5.2, .5), 16: (24, 27.7, 10, 6, .6)}
        self.assertEqual({m: tuple(r[k] for k in ('B', 'C', 'H', 'l1', 'r')) for m, r in cat.ROUND_TIP.items()}, printed)
        self.assertEqual({m: r['C'] for m, r in cat.ROUND_HEAD.items()}, {m: v[1] for m, v in printed.items()})
        self.assertEqual({m: r['C'] for m, r in cat.STOPPER.items() if m > 3},
                         {m: v[1] for m, v in printed.items() if m < 16})

    def test_scaled_chamfers(self):
        down = lambda v: math.floor(v * 10 + 1e-9) / 10
        for m, row in cat.CHAMFERS.items():
            if m in cat.STOPPER:
                s = cat.STOPPER[m]
                self.assertEqual(row['stopper'], down(3.1 * min(s['H'] / 22.2, s['l'] / 11.1)), m)
                # the face is drawn steeper than 45 degrees: the leg across the axis is its own drawn length
                self.assertEqual(row['stopper_radial'], down(4.4 * min(s['H'] / 22.2, s['l'] / 11.1)), m)
            if m in cat.ROUND_HEAD:
                h = cat.ROUND_HEAD[m]
                self.assertEqual(row['round_head'], down(3.3 * min(h['H'] / 19.3, h['l1'] / 8.35)), m)
            if row['stopper_socket'] is not None:
                s = cat.STOPPER[m]
                self.assertEqual(row['stopper_socket'], down(3.1 * min(s['H'] / 22.2, s['l'] / 11.1, s['l1'] / 12.5)), m)
                self.assertEqual(row['stopper_socket_radial'],
                                 down(4.4 * min(s['H'] / 22.2, s['l'] / 11.1, s['l1'] / 12.5)), m)
            if row['round_head_socket'] is not None:
                h = cat.ROUND_HEAD[m]
                self.assertEqual(row['round_head_socket'], down(1.7 * min(h['H'] / 15.9, h['l1'] / 10, h['l2'] / 10.6)), m)
            if row['screw_socket_end'] is not None:
                self.assertEqual(row['screw_socket_end'], down(2.5 * cat.SCREW[m]['l'] / 23.3), m)


class Readers(unittest.TestCase):
    def test_listed_codes(self):
        for line in GEN.codes():
            with self.subTest(code=line.code):
                got, message = python(line.code)
                self.assertEqual(solidcraft(line.code), (got, message))
                if line.valid:
                    self.assertIsNotNone(got, message)
                else:
                    self.assertIsNone(got)
                    self.assertEqual(message, line.note)

    def test_every_type_size_and_length_reads_the_same(self):
        for typ in cat.TYPES:
            for size in ('3', '4', '6', '12', '16', '20'):
                listed = cat.lengths_of(typ, size)
                tried = listed[:1] + listed[-1:] + ['10', '15', '20', '23', '80', '85', 'LC20', 'LC33', 'LC030', '']
                for length in tried:
                    code = typ + size + ('-' + length if length else '')
                    with self.subTest(code=code):
                        self.assertEqual(solidcraft(code), python(code))

    def test_refusals_name_the_near_code(self):
        for code, near in (('STRCB3-20', 'STRB3-20'), ('STRB6-23', 'STRB6-LC23'), ('STCC6-20', 'STCCM6-20'),
                           ('STCBM4-15', 'STCB4-15'), ('SSTBB16-50', 'STBB16-50'), ('STRB6-LC60', 'STRB6-60')):
            with self.subTest(code=code):
                self.assertIn(f'did you mean {near}?', python(code)[1])
                self.assertIsNotNone(python(near)[0])


class Check(unittest.TestCase):
    def test_every_listed_code_passes_on_the_recipes_own_points(self):
        for code in VALID:
            with self.subTest(code=code):
                found = rows(code, Shape(code).measured())
                self.assertEqual([r[1:4] for r in found if r[0] is False], [])
                self.assertGreater(sum(1 for r in found if r[0] is True), 8)
                self.assertTrue(any(r[0] == GAP for r in found))

    def test_the_stopper_tip_is_drawn_with_both_legs(self):
        for code, legs in (('STRB12-35', (1.1, 1.5)), ('STRCC12-35', (1.1, 1.5)), ('STRB3-10', (0.2, 0.3))):
            with self.subTest(code=code):
                shape = Shape(code)
                _, vertices = shape.profile()
                total = max(x for x, _ in vertices)
                half = shape.values['thread_d'] / 2
                start = max(x for x, r in vertices if abs(r - half) < 1e-9)
                end = max(r for x, r in vertices if abs(x - total) < 1e-9)
                self.assertAlmostEqual(total - start, legs[0])
                self.assertAlmostEqual(half - end, legs[1])

    def test_the_mirror_image_fails(self):
        for code in ('STRB6-30', 'STRCC8-40', 'STSCC10-60', 'STCB6-20', 'STBC8-30', 'STBA10-50'):
            with self.subTest(code=code):
                self.assertTrue(failed(code, mirrored(Shape(code).measured())))

    def test_swapped_letters_fail(self):
        for code, a, b in (('STRCC6-30', 'head_h', 'neck_l'), ('STRCC4-30', 'sock_b', 'sock_l'), ('STSCC6-30', 'sock_b', 'sock_l'),
                           ('STSCC8-40', 'sock_l', 'tip_d'), ('STBC6-30', 'head_h', 'neck_l'), ('STBA8-40', 'tip_z', 'pilot_d'),
                           ('STBA6-30', 'pilot_d', 'sr'), ('STBB10-50', 'sr', 'hex_b'), ('STCB8-40', 'nut_t', 'head_h')):
            with self.subTest(code=code, swapped=(a, b)):
                values = Shape(code).values
                self.assertTrue(failed(code, Shape(code, {a: values[b], b: values[a]}).measured()))

    def test_wrong_thread_nut_and_socket_fail(self):
        self.assertTrue(failed('STRCB6-30', Shape('STRCB6-30', {'thread_size': 'M6'}).measured()))
        self.assertTrue(failed('STBB6-30', Shape('STBB6-30', {'nut_t': 4}).measured()))         # T1 on a coarse type
        self.assertTrue(failed('STRB6-30', Shape('STRB6-30', {'suppress:SocketCut': False}).measured()))
        self.assertTrue(failed('STRC6-30', Shape('STRC6-30', {'suppress:SocketCut': True}).measured()))


if __name__ == '__main__':
    unittest.main()
