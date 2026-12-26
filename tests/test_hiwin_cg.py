"""HIWIN CG: readers, refusals, recipes and the checker, without SolidCraft.

`Model` builds bounds and faces straight from a design recipe (sketch profiles, cylinders, boxes), so the checker is run against what
the recipe says, and against damaged and mirrored copies of it. It is not a solid kernel: it knows only the features these recipes use.
"""
import dataclasses
import json
import math
import re
import unittest

from runtime import registry
from runtime.check import GAP
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'hiwin.cg.guideway')
CAT, LAYOUT, CHECK = GEN.module('guideway'), GEN.module('layout'), GEN.module('check')
DESIGN = {'block': 'cg-block', 'rail': 'cg-rail', 'assembly': 'cg-set'}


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


class CenterThreads(unittest.TestCase):
    def test_center_thread_depth_is_the_shallowest_scaling(self):
        """Not printed: the drawn 8.32 pt scaled by every printed dimension of the web, the smallest per size, rounded down."""
        module = GEN.module('guideway')
        drawn = {'H': 61.89, 'T': 13.02, 'T1': 16.89, 'H2': 11.60, 'H3': 10.70}
        for size in ('15', '20', '25', '30', '35', '45'):
            row = module.BLOCKS[f'CGW{size}CC']
            least = min(8.32 / pt * float(row[name]) for name, pt in drawn.items())
            self.assertEqual(float(module.CENTER['CGW' + size]['depth']), math.floor(least * 10) / 10, size)


class Readers(unittest.TestCase):
    def test_the_three_designs_carry_one_reader(self):
        readers = {design: (GEN.dir / f'parametric/{design}/generator.rhai').read_text().rsplit('fn design_name()', 1)[0]
                   for design in ('cg-block', 'cg-rail', 'cg-set')}
        self.assertEqual(len(set(readers.values())), 1)

    def test_python_and_rhai_agree(self):
        codes = every_block() + [m + 'ZAH+DD+CS' for m in CAT.BLOCKS]
        codes += [f'CGR{s}{m}{int(2*float(r["E"]) + 3*float(r["P"]))}P' for s, r in CAT.RAILS.items() for m in 'RT'
                  if (3*float(r['P'])) % 1 == 0]
        codes += ['CGH25CA2R1600ZAPII+DD+CS', 'CGW15CC1T160Z0C', 'CGL30HA4R760ZBSPIV+DD', 'CGH15CA4R280Z0H+CS',
                  'CGQ15CA', 'CGH17CAZAP', 'CGL20CAZAP', 'CGH15HAZAP', 'CGH15CCZAP', 'CGH25CAZAP+CS', 'CGH25CAZBP', 'CGH25CAZASP',
                  'CGH15CA5R400ZAP', 'CGH15CA4R160ZAP', 'CGR15T160H+CS', 'CGR15R160P+RC', 'CGH15CAZAP+ZZ', 'CGH25CA2R1600ZAPI',
                  'CGH15CAEZAP', 'CGH15CA2R160EZAP', 'CGR15R160EP', 'CGH15CA2X400ZAP', 'CGR45R100P', 'CGR45R9999P', 'CGR15R150P',
                  'CGR15R4020P', 'CGR25R1180400P', 'CGH25CA2R1400000ZAP', 'CGR15R160Z', 'CGH15CA2R400ZAP+DD+CS+X']
        for code in codes:
            with self.subTest(code=code):
                try:
                    CAT.parse(code)
                    wanted = None
                except ValueError as error:
                    wanted = str(error)
                design, answer = rhai_reader.read(GEN.dir, code)
                if wanted is None:
                    part = CAT.parse(code)
                    self.assertEqual(design, DESIGN[part.kind], answer)
                    got = rhai_reader.readers(GEN.dir)[design].parse(code)[0]
                    self.assertEqual(got['configuration'], LAYOUT.row_name(part))
                    for name, value in LAYOUT.parameters(part).items():
                        self.assertAlmostEqual(float(got['parameters'][name]), float(value), places=9, msg=name)
                else:
                    self.assertIsNone(design)
                    if answer != 'no template':       # a prefix outside the design's series
                        self.assertEqual(answer, wanted)

    def test_every_block_and_rail_length_is_read(self):
        """The templates ask for a size and the model letters: every printed block form and every rail length still matches one design."""
        codes = [m + z + a + end for m in CAT.BLOCKS for z in ('Z0', 'ZA') for a in 'CHP' for end in ('', '+DD', '+DD+CS')]
        for size, row in CAT.RAILS.items():
            pitch, end, most = float(row['P']), float(row['E']), int(CAT.RAIL_LENGTHS[size]['max_length'])
            lengths = [2 * end + n * pitch for n in range(1, int((most - 2 * end) / pitch) + 1)]
            codes += [f'CGR{size}{m}{int(x)}P' for x in lengths if x % 1 == 0 for m in 'RT']
        for code in codes:
            with self.subTest(code=code):
                self.assertEqual(rhai_reader.read(GEN.dir, code), (DESIGN[CAT.parse(code).kind], None))

    def test_codes_without_model_letters_are_left_to_other_makers(self):
        """CGL-380 and CGR-380 are conveyor guide codes of MISUMI."""
        for code in ('CGL-380', 'CGR-380', 'CGL-1000', 'CGR-150', 'CGL380', 'CGR380'):
            with self.subTest(code=code):
                self.assertEqual(rhai_reader.read(GEN.dir, code), (None, 'no template'))

    def test_a_code_that_stops_after_the_model_letters_says_what_is_missing(self):
        """Somebody who does not know the preload, accuracy or length yet gets the message, not silence."""
        for code, word in (('CGH25CA', 'preload'), ('CGL30HA', 'preload'), ('CGW30HC', 'preload'), ('CGR25R', 'rail length'), ('CGR25T', 'rail length')):
            for written in (code, code.lower()):
                with self.subTest(code=written):
                    design, message = rhai_reader.read(GEN.dir, written)
                    self.assertIsNone(design)
                    self.assertIn(word, message)
                    with self.assertRaises(ValueError) as caught:
                        CAT.parse(written)
                    self.assertEqual(message, str(caught.exception))

    def test_lower_case_reads_the_same(self):
        for code in ('CGH25CAZAC', 'CGL25HAZ0H', 'CGW25CCZAP+DD+CS', 'CGR25R280P+CS', 'CGR25T280H', 'CGH25CA2R1600ZAPII+DD+CS'):
            with self.subTest(code=code):
                read = {name: reader.parse(code) for name, reader in rhai_reader.readers(GEN.dir).items()}
                lower = {name: reader.parse(code.lower()) for name, reader in rhai_reader.readers(GEN.dir).items()}
                drop = lambda got: got and ({k: v for k, v in got[0].items() if k != 'fields'} if got[0] else None, got[1])
                self.assertEqual({n: drop(g) for n, g in read.items()}, {n: drop(g) for n, g in lower.items()})
                self.assertEqual(rhai_reader.read(GEN.dir, code.lower()), (DESIGN[CAT.parse(code).kind], None))

    def test_a_refused_length_names_one_that_is_accepted(self):
        for code in ('CGR15R150P', 'CGR15R4020P', 'CGR45R100P', 'CGR45T9999H', 'CGH25CA2R1010ZAP', 'CGR30R90P'):
            with self.subTest(code=code), self.assertRaises(ValueError) as caught:
                CAT.parse(code)
            self.assertIn('Write ', str(caught.exception))
            CAT.parse(str(caught.exception).rsplit('Write ', 1)[1])


class Shapes(unittest.TestCase):
    def test_every_accepted_block_and_rail_passes_its_own_check_with_simple_profiles(self):
        codes = [m + 'ZAP+DD' for m in CAT.BLOCKS] + [m + 'Z0C' for m in CAT.BLOCKS]
        for size, rail in CAT.RAILS.items():
            length = int(2*float(rail['E']) + 4*float(rail['P']))
            codes += [f'CGR{size}R{length}P+CS', f'CGR{size}T{length}H']
        codes += ['CGH25CA2R1600ZAPII+DD+CS', 'CGW45HC4T1095Z0H', 'CGL15CA3R580Z0P+CS', 'CGW30CA1R440ZAC+DD']
        for code in codes:
            with self.subTest(code=code):
                model = Model(code)
                for name, points in model.polygons:
                    self.assertIsNone(crosses(points), name)
                self.assertEqual(failures(model.part, model.measurement(), model.faces), [])

    def test_a_dimension_that_is_not_printed_is_never_counted(self):
        for code, table, key, name in (('CGH25CAZAP', CAT.SHAPES, 'CGH', 'inset_w'), ('CGH25CAZAP', CAT.SHAPES, 'CGH', 'chamfer_w'),
                                       ('CGH25CAZAP', CAT.SHAPES, 'CGH', 'groove_h'), ('CGW25CCZAP', CAT.CENTER, 'CGW25', 'depth')):
            with self.subTest(code=code, name=name):
                model = Model(code)                          # built with the drawn value, checked against another one
                row = dict(table[key])
                try:
                    table[key] = {**row, name: str(float(row[name]) * 1.3)}
                    self.assertEqual(failures(model.part, model.measurement(), model.faces), [])
                finally:
                    table[key] = row

    def test_the_mirror_image_fails(self):
        for code in ('CGH25CAZAP', 'CGL30CAZAP', 'CGW35CCZAP', 'CGW20CAZAP'):
            with self.subTest(code=code):
                model = Model(code)
                found = failures(model.part, *mirrored(model.measurement(), model.faces))
                self.assertTrue(any('left (+Y)' in name for name in found), found)
                self.assertTrue(any('right (-Y)' in name for name in found), found)

    def test_swapped_letters_fail(self):
        swaps = {'CGH30HAZAP': (('B', 'C'), ('K1', 'K2'), ('H', 'W'), ('T', 'H1'), ('B', 'B1'), ('G', 'K2')),
                 'CGW45CCZAP': (('C', 'C1'), ('T', 'T1'), ('B', 'B1'), ('K1', 'K2'))}
        for code, pairs in swaps.items():
            model = Model(code)
            row = dict(CAT.BLOCKS[model.part.model])
            for a, b in pairs:
                with self.subTest(code=code, swapped=a + '/' + b):
                    try:
                        CAT.BLOCKS[model.part.model] = {**row, a: row[b], b: row[a]}
                        self.assertNotEqual(row[a], row[b])
                        self.assertTrue(failures(model.part, model.measurement(), model.faces))
                    finally:
                        CAT.BLOCKS[model.part.model] = row

    def test_a_wrong_table_value_fails(self):
        for code, key in (('CGH45CAZAP', 'tap_depth'), ('CGW25CCZAP', 'T1'), ('CGW25CCZAP', 'H2')):
            model = Model(code)
            row = dict(CAT.BLOCKS[model.part.model])
            try:
                CAT.BLOCKS[model.part.model] = {**row, key: str(float(row[key]) + 1)}
                self.assertTrue(failures(model.part, model.measurement(), model.faces), (code, key))
            finally:
                CAT.BLOCKS[model.part.model] = row

    def test_the_wrong_part_fails(self):
        model = Model('CGR25R640P')
        for other in (dataclasses.replace(model.part, mounting='T'), dataclasses.replace(model.part, size='30')):
            self.assertTrue(failures(other, model.measurement(), model.faces))


if __name__ == '__main__':
    unittest.main()
