"""HIWIN QR: readers, refusals, recipes and the checker, without SolidCraft.

`Model` builds bounds and faces straight from a design recipe (sketch profiles, cylinders, boxes), so the checker is run against what
the recipe says, and against damaged and mirrored copies of it. It is not a solid kernel: it knows only the features these recipes use.
"""
import copy
import dataclasses
import json
import math
import re
import unittest

from runtime import registry
from runtime.check import GAP
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'hiwin.qr.guideway')
CAT, LAYOUT, CHECK = GEN.module('guideway'), GEN.module('layout'), GEN.module('check')
DESIGN = {'block': 'qr-block', 'assembly': 'qr-set'}


def evaluate(text, values):
    text = re.sub(r'(\d) mm\b', r'\1', str(text))
    text = re.sub(r'\bif\(', 'when(', text)
    scope = {'when': lambda c, a, b: a if c else b, 'ge': lambda a, b: a >= b, 'sqrt': math.sqrt}
    return eval(text, {'__builtins__': {}}, {**scope, **values})


def recipe(design):
    path = GEN.dir / 'parametric' / design / f'{design}.recipe.json'
    return [(c['command'], c['params']) for c in json.loads(path.read_text())['commands']]


class Model:
    def __init__(self, code):
        part = CAT.parse(code)
        design = DESIGN[part.kind]
        answer = rhai_reader.readers(GEN.dir)[design].parse(code)[0]
        commands = recipe(design)
        rows = {p['name']: p['values'] for c, p in commands if c == 'config.row'}
        given = {**{k[6:]: v for k, v in rows[answer['configuration']].items() if k.startswith('param:')}, **answer['parameters']}
        self.values = {}
        for command, p in commands:
            if command == 'parameters.add' and p['unit'] != 'text':
                self.values[p['name']] = float(given[p['name']]) if p['name'] in given else evaluate(p['expression'], self.values)
        off = {k[9:] for k, v in rows[answer['configuration']].items() if k.startswith('suppress:') and v}
        for command, p in commands:
            if command == 'config.rule':
                for rule in p['rules']:
                    cond = rule['condition']
                    wanted = True
                    if cond['type'] == 'not':
                        cond, wanted = cond['condition'], False
                    if (self.values[cond['parameter']] == float(cond['expression'])) == wanted:
                        (off.add if rule['effect']['value'] else off.discard)(rule['effect']['feature'])
        self.part, self.off, self.bodies, self.faces, self.polygons = part, off, {}, {}, []
        self.run(commands)

    def number(self, x):
        return float(evaluate(x, self.values))

    def grow(self, name, lo, hi):
        box = self.bodies.get(name)
        self.bodies[name] = (lo, hi) if box is None else ([min(a, b) for a, b in zip(box[0], lo)],
                                                         [max(a, b) for a, b in zip(box[1], hi)])

    def plane(self, body, normal, centroid):
        self.faces.setdefault(body, []).append({'plane_normal': list(normal), 'centroid': list(centroid), 'surface_type': 'plane'})

    def cylinder(self, body, radius, axis, origin):
        self.faces.setdefault(body, []).append({'cylinder': {'radius': radius, 'axis': list(axis), 'origin': list(origin)}})

    def run(self, commands):
        sketch = None
        cylinders, holes = [], {}
        for command, p in commands:
            name = p.get('name')
            if command == 'sketch.create':
                sketch = {'origin': p['plane']['origin'], 'points': []}
            elif command == 'sketch.line':
                sketch['points'] = [(self.number(a), self.number(b)) for a, b in p['points']]
            elif command == 'sketch.point':
                sketch['point'] = p['point']
            elif command == 'solid.extrude' and name not in self.off and p['operation'] == 'new':
                x = self.number(sketch['origin'][0])
                length = self.number(p['distance'])
                points, body = sketch['points'], p['body_name']
                self.polygons.append((name, points))
                ys, zs = [a for a, _ in points], [b for _, b in points]
                self.grow(body, [x, min(ys), min(zs)], [x + length, max(ys), max(zs)])
                area = sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(points, points[1:] + points[:1]))
                for (ay, az), (by, bz) in zip(points, points[1:] + points[:1]):
                    ny, nz = bz - az, ay - by
                    size = math.hypot(ny, nz) * (1 if area > 0 else -1)
                    self.plane(body, (0, ny/size, nz/size), (x + length/2, (ay + by)/2, (az + bz)/2))
            elif command == 'solid.cylinder' and name not in self.off:
                base = [self.number(v) for v in p['base']]
                radius, height = self.number(p['diameter'])/2, self.number(p['height'])
                axis = 'XYZ'.index(p['axis'])
                if p['operation'] == 'new':
                    lo = [v - (0 if i == axis else radius) for i, v in enumerate(base)]
                    hi = [v + (height if i == axis else radius) for i, v in enumerate(base)]
                    self.grow(p['body_name'], lo, hi)
                    continue
                cylinders.append((name, p['targets'][0], radius, axis, base, height))
            elif command == 'solid.box' and name not in self.off:
                corner = [self.number(v) for v in p['corner']]
                size = [self.number(p[k]) for k in ('length', 'width', 'height')]
                far = [a + b for a, b in zip(corner, size)]
                if p['operation'] == 'new':
                    self.grow(p['body_name'], corner, far)
                else:
                    self.plane(p['targets'][0], (0, 0, -1), ((corner[0] + far[0])/2, (corner[1] + far[1])/2, far[2]))
            elif command == 'solid.hole':
                holes[name] = (p, self.number(sketch['origin'][2]), self.number(sketch['point'][0]))
            elif command == 'solid.pattern.rectangular' and name not in self.off:
                count, pitch = int(self.number(p['count1'])), self.number(p['spacing1'])
                seed = p['features'][0]
                if seed in holes:
                    q, top, x0 = holes[seed]
                    depth = self.number(q['cb_depth'])
                    for i in range(count):
                        x = x0 + i*pitch
                        self.cylinder('Rail', self.number(q['diameter'])/2, (0, 0, 1), (x, 0, 0))
                        self.cylinder('Rail', self.number(q['cb_diameter'])/2, (0, 0, 1), (x, 0, top - depth))
                        self.plane('Rail', (0, 0, 1), (x, 0, top - depth))
                else:
                    first = next(c for c in cylinders if c[0] == seed)
                    for i in range(1, count):
                        base = [first[4][0] + i*pitch, *first[4][1:]]
                        cylinders.append((name, first[1], first[2], first[3], base, first[5]))
        for name, body, radius, axis, base, height in cylinders:
            unit = [1 if i == axis else 0 for i in range(3)]
            self.cylinder(body, radius, unit, base)
            if axis != 2:
                continue
            lo, hi = self.bodies[body]

            def covered(z):
                return any(o[1] == body and o[3] == 2 and o[0] != name and abs(o[4][0] - base[0]) < 1e-9
                           and abs(o[4][1] - base[1]) < 1e-9 and o[4][2] < z - 1e-9 < o[4][2] + o[5] - 1e-9
                           or o[1] == body and o[3] == 2 and o[0] != name and abs(o[4][0] - base[0]) < 1e-9
                           and abs(o[4][1] - base[1]) < 1e-9 and abs(o[4][2] + o[5] - z) < 1e-9 for o in cylinders)
            bottom, top = base[2], base[2] + height
            channel = self.values['rail_h'] + .3       # nothing has a floor inside the rail channel
            if lo[2] + .005 < bottom < hi[2] - .005 and not covered(bottom) and not (bottom < channel and abs(base[1]) < radius):
                self.plane(body, (0, 0, 1), (base[0], base[1], bottom))
            if lo[2] + .005 < top < hi[2] - .005:
                self.plane(body, (0, 0, -1), (base[0], base[1], top))

    def measurement(self):
        return {'bodies': [{'name': n, 'closed': True, 'bbox': {'min': lo, 'max': hi}} for n, (lo, hi) in self.bodies.items()]}


def failures(part, measurement, faces):
    return [row[1] for row in CHECK.evaluate(part, measurement, faces).rows if row[0] not in (True, GAP)]


def mirrored(measurement, faces):
    def flip(v):
        return [v[0], -v[1], v[2]]
    bodies = [{**b, 'bbox': {'min': [b['bbox']['min'][0], -b['bbox']['max'][1], b['bbox']['min'][2]],
                             'max': [b['bbox']['max'][0], -b['bbox']['min'][1], b['bbox']['max'][2]]}}
              for b in measurement['bodies']]
    out = {}
    for name, listed in faces.items():
        out[name] = [{**f, **({'plane_normal': flip(f['plane_normal']), 'centroid': flip(f['centroid'])} if 'plane_normal' in f else
                              {'cylinder': {**f['cylinder'], 'axis': flip(f['cylinder']['axis']), 'origin': flip(f['cylinder']['origin'])}})}
                     for f in listed]
    return {'bodies': bodies}, out


def crosses(points):
    def side(a, b, c):
        return (b[0] - a[0])*(c[1] - a[1]) - (b[1] - a[1])*(c[0] - a[0])
    edges = list(zip(points, points[1:] + points[:1]))
    for i, (a, b) in enumerate(edges):
        if math.dist(a, b) < 1e-6:
            return f'edge {i} has no length'
        for j in range(i + 2, len(edges) - (i == 0)):
            c, d = edges[j]
            if side(a, b, c)*side(a, b, d) < -1e-12 and side(c, d, a)*side(c, d, b) < -1e-12:
                return f'edges {i} and {j} cross'
    return None


def every_block():
    return [m + 'Z0' + 'P' for m in CAT.BLOCKS]


def with_row(model, change):
    """Run one check with a changed catalog row."""
    row = dict(CAT.BLOCKS[model])
    try:
        CAT.BLOCKS[model] = change(row)
        yield
    finally:
        CAT.BLOCKS[model] = row


class Readers(unittest.TestCase):
    def test_python_and_rhai_agree(self):
        codes = every_block() + [m + 'ZAH+DD' for m in CAT.BLOCKS] + [m + '1R1000ZAH+KK' for m in CAT.BLOCKS]
        codes += ['QRH25CA2R1600ZAPII+ZZ', 'QRW20CC1T160Z0H', 'QRL30HA4R760ZBSPIV+DD', 'QRH20CA1R100Z0H', 'QRH45CA1R150Z0H',
                  'QRQ20CA', 'QRH15CAZAP', 'QRH20HAZAP', 'QRW20CAZAP', 'QRH20CCZAP', 'QRH25CAZAC', 'QRH25CAZBP', 'QRH25CAZASP',
                  'QRH25CA5R1600ZAP', 'QRH25CA4R220ZAP', 'QRH25CAZAP+CS', 'QRH25CAZAP+E2', 'QRH25CAZAP+ZZ/E2', 'QRH25CAZAP+RC',
                  'QRH25CA2R1600ZAPI', 'QRH25CAEZAP', 'QRH25CA2R220EZAP', 'QRH25CA2X400ZAP', 'QRH20CA1R70Z0H', 'QRH45CA1R100Z0H',
                  'QRH20CA1R150Z0H', 'QRH20CA1R4020Z0H', 'RGR25R1240P', 'QRR25R1240P', 'QRH25CA2R400ZAP+DD+X']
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
                    self.assertEqual(got['configuration'], LAYOUT.row_name(part))
                    for name, value in LAYOUT.parameters(part).items():
                        self.assertAlmostEqual(float(got['parameters'][name]), float(value), places=9, msg=name)
                else:
                    self.assertIsNone(design)
                    if answer != 'no template':       # a prefix outside the design's series
                        self.assertEqual(answer, wanted)

    def test_only_offered_codes(self):
        for code in ('QRH20HAZAH', 'QRH25CAZAC', 'QRH25CAZAP+CS', 'QRH15CAZAH', 'QRH20CA1R70Z0H', 'RGR25R1240P'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                CAT.parse(code)

    def test_a_refused_length_names_one_that_is_accepted(self):
        for code in ('QRH20CA1R150Z0H', 'QRH20CA1R70Z0H', 'QRH45CA1R100Z0H', 'QRH45CA1R9999Z0H', 'QRH25CA2R1010ZAP'):
            with self.subTest(code=code), self.assertRaises(ValueError) as caught:
                CAT.parse(code)
            self.assertIn('Write ', str(caught.exception))
            CAT.parse(str(caught.exception).rsplit('Write ', 1)[1])


class Shapes(unittest.TestCase):
    def test_every_accepted_block_passes_its_own_check_with_simple_profiles(self):
        codes = [m + 'ZAP+DD' for m in CAT.BLOCKS] + [m + 'Z0H' for m in CAT.BLOCKS]
        for size, rail in CAT.RAILS.items():
            length = int(2*float(rail['E']) + 10*float(rail['P']))
            codes += [f'QRH{size}CA1R{length}Z0H', f'QRL{size}CA1T{length}Z0H']
        codes += ['QRH25CA2R1600ZAPII+KK', 'QRW45HC4T1095Z0H', 'QRL20CA3R580Z0P+ZZ', 'QRW30CC1R440ZAH+DD']
        for code in codes:
            with self.subTest(code=code):
                model = Model(code)
                for name, points in model.polygons:
                    self.assertIsNone(crosses(points), name)
                self.assertEqual(failures(model.part, model.measurement(), model.faces), [])

    def test_the_mirror_image_fails_on_the_side_step(self):
        for code in ('QRH25CAZAP', 'QRL30CAZAP', 'QRW35CCZAP', 'QRW20CCZAP'):
            with self.subTest(code=code):
                model = Model(code)
                found = failures(model.part, *mirrored(model.measurement(), model.faces))
                self.assertTrue(any('left (+Y)' in name for name in found), found)
                self.assertTrue(any('right (-Y)' in name for name in found), found)

    def test_swapped_letters_fail(self):
        swaps = {'QRH30HAZAP': (('B', 'C'), ('K1', 'K2'), ('H', 'W'), ('T', 'H1'), ('B', 'B1'), ('G', 'K2'), ('H2', 'H3')),
                 'QRW45CCZAP': (('C', 'C1'), ('T', 'T1'), ('B', 'B1'), ('K1', 'K2'))}
        for code, pairs in swaps.items():
            model = Model(code)
            for a, b in pairs:
                with self.subTest(code=code, swapped=a + '/' + b):
                    self.assertNotEqual(model.part.spec[a], model.part.spec[b])
                    for _ in with_row(model.part.model, lambda row: {**row, a: row[b], b: row[a]}):
                        self.assertTrue(failures(model.part, model.measurement(), model.faces))

    def test_a_wrong_table_value_fails(self):
        for code, key in (('QRH45CAZAP', 'tap_depth'), ('QRL20CAZAP', 'H'), ('QRW25CCZAP', 'T1'), ('QRW25CCZAP', 'H2')):
            model = Model(code)
            for _ in with_row(model.part.model, lambda row: {**row, key: str(float(row[key]) + 1)}):
                self.assertTrue(failures(model.part, model.measurement(), model.faces), (code, key))

    def test_the_bottom_chamfer_is_read_as_a_plane_and_never_counted(self):
        """The hole relief of QRW breaks out through the slope, which moves the face's centroid along it."""
        model = Model('QRW45CCZ0H')
        low = model.measurement()['bodies'][0]['bbox']['min'][2]

        def slopes(faces):
            return [f for name, listed in faces.items() if name != 'Rail' for f in listed
                    if 'plane_normal' in f and f['plane_normal'][2] < -.7 and abs(f['plane_normal'][1]) > .7
                    and f['centroid'][2] < low + 16 and abs(f['centroid'][1]) > 44]

        def rows(faces):
            return [r for r in CHECK.evaluate(model.part, model.measurement(), faces).rows if 'bottom chamfer' in r[1]]

        def moved(by_y, by_z):
            faces = copy.deepcopy(model.faces)
            for f in slopes(faces):
                out = 1 if f['plane_normal'][1] > 0 else -1
                f['centroid'] = [f['centroid'][0], f['centroid'][1] + out*by_y, f['centroid'][2] + by_z]
            return faces

        self.assertEqual(len(slopes(model.faces)), 2)
        self.assertEqual([(r[0], r[3]) for r in rows(moved(.4, .4))], [(GAP, '0.0000')]*2)      # up the slope
        self.assertEqual([(r[0], r[3]) for r in rows(moved(.4, -.4))], [(GAP, '0.5657')]*2)     # off the drawn plane: shown
        gone = copy.deepcopy(model.faces)
        for name in gone:
            gone[name] = [f for f in gone[name] if f not in slopes(model.faces)]
        self.assertEqual([r[0] for r in rows(gone)], [False, False])                            # no chamfer still fails

    def test_scaled_values_are_shown_and_never_counted(self):
        """A value scaled from a drawing may differ without failing; the feature it belongs to must still be there."""
        model = Model('QRW45CCZ0H')
        shape = CHECK.SHAPES['QRW']
        names = ('base grooves', 'set-in wall', 'two grooves in the top face', 'center thread depth', 'center pocket diameter',
                 'bottom chamfer')

        def rows(faces=model.faces):
            return {r[1]: r for r in CHECK.evaluate(model.part, model.measurement(), faces).rows}

        for name, row in rows().items():
            if any(n in name for n in names):
                self.assertEqual(row[0], GAP, name)
        for key in ('inset_w', 'groove_u1', 'groove_h'):
            old = shape[key]
            try:
                shape[key] = str(float(old)*1.3)
                self.assertEqual(failures(model.part, model.measurement(), model.faces), [], key)
            finally:
                shape[key] = old
        drawn = CHECK.CENTER['QRW45']
        for key in ('depth', 'pocket_m'):
            old = drawn[key]
            try:
                drawn[key] = str(float(old)*1.1)
                self.assertEqual(failures(model.part, model.measurement(), model.faces), [], key)
            finally:
                drawn[key] = old

    def test_a_missing_scaled_feature_still_fails(self):
        def without(code, body, gone):
            model = Model(code)
            faces = {n: [f for f in listed if not (n == body and gone(f))] for n, listed in model.faces.items()}
            self.assertLess(len(faces[body]), len(model.faces[body]))
            return failures(model.part, model.measurement(), faces)

        def shallow(code, body, way):
            """The faces within a tenth of the height of the face they are cut into (`way` +1 the top, -1 the base)."""
            model = Model(code)
            box = next(b['bbox'] for b in model.measurement()['bodies'] if b['name'] == body)
            end, tall = box['max' if way > 0 else 'min'][2], box['max'][2] - box['min'][2]
            return lambda f: ('plane_normal' in f and f['plane_normal'][2]*way > .999999
                              and .005 < abs(f['centroid'][2] - end) < .1*tall)

        rail = 'QRH25CA1R640Z0P'
        self.assertIn('base grooves of the rail section, distance from the drawn depth',
                      without(rail, 'Rail', shallow(rail, 'Rail', -1)))
        flange = 'QRW45CCZ0H'
        self.assertIn('two grooves in the top face, distance from the drawn positions',
                      without(flange, 'Block 1', shallow(flange, 'Block 1', 1)))
        nominal = float(CAT.parse(flange).spec['nominal_M'])
        self.assertIn('center pocket diameter', without(flange, 'Block 1', lambda f: 'cylinder' in f
                      and f['cylinder']['radius'] > nominal/2 + .1 and abs(f['cylinder']['axis'][2]) > .9))
        model = Model(flange)
        half = float(model.part.spec['W'])/2
        set_in = half - float(CHECK.SHAPES['QRW']['inset_w'])*2*half
        self.assertTrue(any('set-in wall' in n for n in without(flange, 'Block 1', lambda f: 'plane_normal' in f
                            and f['plane_normal'][1] > .999999 and abs(f['centroid'][1] - set_in) < .005)))

    def test_center_thread_depth(self):
        depths = {s: LAYOUT.center_depth(CAT.parse(f'QRW{s}CCZ0H')) for s in CAT.SIZES}
        self.assertEqual(depths, {'20': 2.7, '25': 3.9, '30': 4.1, '35': 5.7, '45': 6.4})

    def test_the_wrong_part_fails(self):
        model = Model('QRH25CA1R640Z0P')
        for other in (dataclasses.replace(model.part, mounting='T'), dataclasses.replace(model.part, dust='ZZ'),
                      dataclasses.replace(model.part, model='QRL25CA')):
            self.assertTrue(failures(other, model.measurement(), model.faces))


if __name__ == '__main__':
    unittest.main()
