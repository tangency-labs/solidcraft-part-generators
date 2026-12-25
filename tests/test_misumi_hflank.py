"""MISUMI L-shaped anchor stands: the printed values, the check (exchanged legs, slots from the wrong end), the recipe and its code reader."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from runtime.check import label
from tests import rhai_reader

ID = 'misumi.hflank.anchor-stand'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGN = GEN.dir / 'parametric/hflank-stand'
RECIPE = json.loads((DESIGN / 'hflank-stand.recipe.json').read_text())['commands']
PLANES = {'YZ': ([0, 0, 0], [0, 1, 0], [0, 0, 1])}
# Typed from 2019 US p.2933: width, side to the anchor hole, slot width, slot pitch, slots, mass.
SIZES = {'6-3030': (30, 15, 7, None, 2, 380), '6-3060': (60, 30, 7, 30, 4, 750), '8-4040': (40, 20, 9, None, 2, 500), '8-4080': (80, 40, 9, 40, 4, 1000)}
PRINTED = {f'HFLAN{c}{no}': size for c in 'KB' for no, size in SIZES.items()}


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def circle(a, b, c):
    """Center and radius of the circle through three points of a sketch."""
    square = lambda p: p[0] * p[0] + p[1] * p[1]
    det = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    x = (square(a) * (b[1] - c[1]) + square(b) * (c[1] - a[1]) + square(c) * (a[1] - b[1])) / det
    y = (square(a) * (c[0] - b[0]) + square(b) * (a[0] - c[0]) + square(c) * (b[0] - a[0])) / det
    return [x, y], math.dist(a, (x, y))


def solids(code, change=None):
    """The sketches and solids of the recipe with the row the reader gives for `code`, every number worked out."""
    reply, message = READERS['hflank-stand'].parse(code)
    assert message is None, message
    recipe = RECIPE
    numbers = {c['params']['name']: float(c['params']['expression']) for c in recipe if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    row = next(c['params']['values'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    numbers.update({k[6:]: float(v) for k, v in row.items() if k.startswith('param:')})
    numbers.update(change or {})
    off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}

    def at(v):
        if isinstance(v, list):
            return [at(x) for x in v]
        return float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)

    sketches, out = {}, {}
    for command in recipe:
        name, p = command['command'], command['params']
        if name == 'sketch.create':
            plane = p['plane']
            origin, u, v = PLANES[plane] if isinstance(plane, str) else (at(plane['origin']), plane['x_dir'], plane['y_dir'])
            normal = cross(u, v)
            origin = [o + at(p.get('offset', 0)) * n for o, n in zip(origin, normal)]
            current = sketches[p['name']] = {'origin': origin, 'u': u, 'v': v, 'normal': normal, 'pieces': []}
        elif name == 'sketch.line':
            points = [at(q) for q in p['points']]
            current['pieces'] += [('line', a, b) for a, b in zip(points, points[1:] + (points[:1] if p.get('closed') else []))]
        elif name == 'sketch.arc.three_point':
            current['pieces'].append(('arc', at(p['start']), at(p['end']), at(p['through'])))
        elif name.startswith('solid.') and p['name'] in off:
            continue
        elif name == 'solid.extrude':
            out[p['name']] = {'sketch': sketches[p['sketch']], 'length': at(p['distance']), 'cut': p['operation'] == 'cut'}
        elif name == 'solid.cylinder':
            out[p['name']] = {'base': at(p['base']), 'radius': at(p['diameter']) / 2, 'length': at(p['height']), 'axis': 'XYZ'.index(p['axis']), 'cut': True}
    return out, numbers


def plane(normal, centroid):
    return {'surface_type': 'plane', 'plane_normal': list(normal), 'centroid': list(centroid)}


def wall(radius, origin, axis, centroid):
    return {'surface_type': 'cylinder', 'centroid': list(centroid), 'cylinder': {'radius': radius, 'origin': list(origin), 'axis': list(axis)}}


def built(code, change=None):
    """inspect.measure and model.faces of that recipe: the walls of the profile, the hole, the flat and round walls of the slots."""
    parts, n = solids(code, change)
    faces, points = [], []
    for name, p in parts.items():
        if 'sketch' not in p:
            faces.append(wall(p['radius'], p['base'], (0, 0, 1), [*p['base'][:2], p['base'][2] + p['length'] / 2]))
            continue
        s, length = p['sketch'], p['length']
        space = lambda q, d: [s['origin'][i] + q[0] * s['u'][i] + q[1] * s['v'][i] + d * s['normal'][i] for i in range(3)]
        for kind, a, b, *through in s['pieces']:
            if kind == 'arc':
                center, radius = circle(a, through[0], b)
                faces.append(wall(radius, space(center, 0), s['normal'], space(through[0], length / 2)))
            else:
                faces.append(plane(cross([y - x for x, y in zip(space(a, 0), space(b, 0))], s['normal']), space([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], length / 2)))
                if not p['cut']:
                    points += [space(q, d) for q in (a, b) for d in (0, length)]
    faces += [plane((1, 0, 0), (x, 10, 80)) for x in (-n['width'] / 2, n['width'] / 2)]
    low, high = [min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]
    return {'bodies': [{'closed': True, 'bbox': {'min': low, 'max': high}}]}, faces


def failed(code, measured=None):
    return [r[1] for r in checker.evaluate(GEN.parse(code), *(measured or built(code))).rows if label(r[0]) == 'FAIL']


def moved(code, where):
    measurement, faces = built(code)
    box = measurement['bodies'][0]['bbox']
    ends = [where(box['min']), where(box['max'])]
    box['min'], box['max'] = [min(p) for p in zip(*ends)], [max(p) for p in zip(*ends)]
    for f in faces:
        f['centroid'] = where(f['centroid'])
        holder, keys = (f['cylinder'], ('origin', 'axis')) if 'cylinder' in f else (f, ('plane_normal',))
        for key in keys:
            holder[key] = where(holder[key])
    return measurement, faces


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READERS[design].parse(code)[0]['properties']['part_number'], None)


class Printed(unittest.TestCase):
    def test_tables(self):
        for key, (width, side, slot, pitch, slots, mass) in PRINTED.items():
            s = cat.STANDS[key]
            self.assertEqual([s[k] for k in ('width', 'hole_side', 'slot_w', 'slot_pitch', 'slots')], [width, side, slot, pitch, slots], key)
            self.assertEqual([s[k] for k in ('plate_t', 'height', 'foot', 'hole_d', 'hole_back', 'slot_long', 'lower_at', 'upper_at')], [6, 200, 70, 13, 45, 50, 50, 130], key)
            self.assertEqual((cat.TYPES[key]['mass_g'], 2 * side), (mass, width), key)
            self.assertEqual(cat.TYPES[key]['surface'], 'black oxide' if key.startswith('HFLANB') else 'trivalent chromate', key)
        self.assertEqual(list(cat.STANDS), list(PRINTED))

    def test_the_outline_agrees_with_the_printed_mass(self):
        """Steel 7.87 g/cm3 without hole and slots, within 2 percent."""
        for key, (width, *_, mass) in PRINTED.items():
            self.assertAlmostEqual(width * 6 * (200 + 70 - 6) * 7.87 / 1000 / mass, 1, delta=.02, msg=key)


class Recipe(unittest.TestCase):
    def test_slots(self):
        for code, size in PRINTED.items():
            parts, n = solids(code)
            self.assertEqual(sum('Slot' in name for name in parts), size[4], code)
            for name, p in parts.items():
                if 'Slot' in name:
                    pieces = p['sketch']['pieces']
                    for one, two in zip(pieces, pieces[1:] + pieces[:1]):
                        self.assertLess(math.dist(one[2], two[1]), 1e-9, (code, name))
                    self.assertEqual((p['sketch']['normal'], p['sketch']['origin'][1], p['length']), ([0, 1, 0], -1, n['plate_t'] + 2), (code, name))


class Check(unittest.TestCase):
    def test_every_code_passes(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(failed(line.code), [], line.code)

    def test_every_size_is_checked(self):
        for code in PRINTED:
            for name, value in solids(code)[1].items():
                self.assertTrue(failed(code, built(code, {name: value + .1})), (code, name))

    def test_other_sizes_fail(self):
        for code in PRINTED:
            for other in PRINTED:
                self.assertEqual(bool(failed(code, built(other))), code[6:] != other[6:], (code, other))

    def test_exchanged_sizes_fail(self):
        for code in PRINTED:
            n = solids(code)[1]
            for a, b in (('height', 'foot'), ('hole_back', 'slot_long'), ('lower_at', 'upper_at'), ('width', 'foot')):
                measured = built(code, {a: n[b], b: n[a]})
                if (a, b) == ('lower_at', 'upper_at'):
                    self.assertEqual(failed(code, measured), [], code)          # the same two slots, made in the other order
                else:
                    self.assertTrue(failed(code, measured), (code, a, b))

    def test_exchanged_legs_and_a_hole_from_the_tip_fail(self):
        for code in PRINTED:
            self.assertTrue(failed(code, moved(code, lambda p: [p[0], p[2], p[1]])), code)
            self.assertTrue(failed(code, built(code, {'hole_back': 70 - 45})), code)
            self.assertTrue(failed(code, built(code, {'lower_at': 200 - 180, 'upper_at': 200 - 100})), code)

    def test_a_stand_is_its_own_mirror_image(self):
        for code in PRINTED:
            self.assertEqual(failed(code, moved(code, lambda p: [-p[0], p[1], p[2]])), [], code)

    def test_a_missing_or_extra_round_face_fails(self):
        for code in ('HFLANK6-3030', 'HFLANB8-4080'):
            measurement, faces = built(code)
            for at in [i for i, f in enumerate(faces) if 'cylinder' in f]:
                self.assertTrue(failed(code, (measurement, faces[:at] + faces[at + 1:])), (code, at))
            self.assertIn('no other round face', failed(code, (measurement, [*faces, wall(1.7, (3, 4, 5), (0, 0, 1), (3, 4, 5))])), code)

    def test_bend_and_mass_are_never_a_pass(self):
        rows = checker.evaluate(GEN.parse('HFLANK6-3030'), *built('HFLANK6-3030')).rows
        self.assertEqual([r[1] for r in rows if label(r[0]) == 'GAP'], ['bend', 'mass'])

    def test_an_empty_measurement_fails(self):
        self.assertTrue(failed('HFLANK6-3030', ({'bodies': []}, [])))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_printed_code(self):
        for typ in PRINTED:
            for code in (typ, typ + '-SET'):
                self.assertEqual(self.same(code), (code, None))
                self.assertEqual(self.same(code.lower()), (code, None))
                self.assertEqual(registry.find(code).id, ID)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertEqual(len(lines), 10)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message), code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2933)
        for _ in range(500):
            code = rng.choice([*PRINTED, *cat.REFUSED, 'HFLANK', 'HFLANK5', 'HFLANC6-3030']) + rng.choice(['', '-', ' ', '_', '--']) + rng.choice(['', 'SET', 'set', 'SST', '3030', '3030SET', '4040-SET', 'SET-', 'X' * 21, 'S+T'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0K ') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not an ordering code', code)
            else:
                self.assertEqual(theirs, ours, code)


class Package(unittest.TestCase):
    def test_the_design(self):
        self.assertEqual([p.name for p in (GEN.dir / 'parametric').iterdir()], ['hflank-stand'])
        self.assertEqual(tomllib.loads((DESIGN / 'generator.toml').read_text())['id'], 'hflank-stand')
        self.assertEqual(recipe_static.check(DESIGN), [])
        self.assertEqual({c['params']['name'] for c in RECIPE if c['command'] == 'config.row'}, set(PRINTED))

    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('hflank-stand').items():
            with (DESIGN / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)


if __name__ == '__main__':
    unittest.main()
