"""MISUMI sliders: the printed values, the check (exchanged letters, a plate or head turned over), both recipes and their code readers."""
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

ID = 'misumi.hfafst.slider'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = ['hfafst-key', 'hfafst-tee']
PLANES = {'XY': ([0, 0, 0], [1, 0, 0], [0, 1, 0]), 'YZ': ([0, 0, 0], [0, 1, 0], [0, 0, 1])}
# Typed from 2019 US p.2909: F, S, T, E, B, L, P, W, M.
KEY = {'HFAFSTA5': (3, 5.8, None, None, None, 35, 20, 18, 3), 'HFAFSTA5L': (3, 5.8, None, None, None, 70, 55, 18, 3), 'HFAFSTA6': (4, 7.8, None, None, None, 40, 24, 24, 4),
       'HFAFSTA6L': (4, 7.8, None, None, None, 80, 66, 24, 4), 'HFAFSTA8': (6, 9.8, None, None, None, 50, 30, 30, 5), 'HFAFSTA8L': (6, 9.8, None, None, None, 100, 80, 30, 5)}
TEE = {'HFAFSTB5': (2.5, 5.8, 3.5, 3, 10, 35, 20, 18, 3), 'HFAFSTB5L': (2.5, 5.8, 3.5, 3, 10, 70, 55, 18, 3), 'HFAFSTB6': (2.5, 7.8, 5.3, 3.5, 14.1, 40, 24, 24, 4),
       'HFAFSTB6L': (2.5, 7.8, 5.3, 3.5, 14.1, 80, 66, 24, 4), 'HFAFSTB8': (6.3, 9.8, 4.5, 2.5, 19, 50, 30, 30, 5), 'HFAFSTB8L': (6.3, 9.8, 4.5, 2.5, 19, 100, 80, 30, 5)}
PRINTED = {**KEY, **TEE}
LETTERS = ('key_f', 'key_s', 'head_t', 'head_e', 'head_b', 'length', 'hole_p', 'width', 'thread_m')


def commands(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def solids(code, change=None):
    """The sketches and solids of the recipe with the row the reader gives for `code`, every number worked out."""
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    recipe, reply = commands(design), READERS[design].parse(code)[0]
    numbers = {c['params']['name']: float(c['params']['expression']) for c in recipe if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    row = next(c['params']['values'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    numbers.update({k[6:]: float(v) for k, v in row.items()})
    numbers.update(change or {})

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
            current['pieces'] += [(a, b) for a, b in zip(points, points[1:] + (points[:1] if p.get('closed') else []))]
        elif name == 'solid.extrude':
            out[p['name']] = {'sketch': sketches[p['sketch']], 'length': at(p['distance'])}
        elif name == 'solid.cylinder':
            out[p['name']] = {'base': at(p['base']), 'radius': at(p['diameter']) / 2, 'length': at(p['height']), 'axis': 'XYZ'.index(p['axis'])}
    return out, numbers


def plane(normal, centroid):
    return {'surface_type': 'plane', 'plane_normal': list(normal), 'centroid': list(centroid)}


def wall(radius, origin, axis, centroid):
    return {'surface_type': 'cylinder', 'centroid': list(centroid), 'cylinder': {'radius': radius, 'origin': list(origin), 'axis': list(axis)}}


def built(code, change=None):
    """inspect.measure and model.faces of that recipe: the walls and ends of the three extrusions and the two holes."""
    parts, _ = solids(code, change)
    faces, points = [], []
    for name, p in parts.items():
        if 'sketch' not in p:
            faces.append(wall(p['radius'], p['base'], (0, 0, 1), [*p['base'][:2], p['base'][2] + p['length'] / 2]))
            continue
        s, length = p['sketch'], p['length']
        space = lambda q, d: [s['origin'][i] + q[0] * s['u'][i] + q[1] * s['v'][i] + d * s['normal'][i] for i in range(3)]
        for a, b in s['pieces']:
            faces.append(plane(cross([y - x for x, y in zip(space(a, 0), space(b, 0))], s['normal']), space([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], length / 2)))
            points += [space(a, d) for d in (0, length)]
        faces += [plane(s['normal'], space((0, 0), d)) for d in (0, length)]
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
        self.assertEqual({k: tuple(s[n] for n in LETTERS) for k, s in cat.SLIDERS.items()}, PRINTED)
        for key, s in cat.SLIDERS.items():
            self.assertEqual((s['plate_h'], s['end_c'], s['key_c']), (5, 2, 2 if key in KEY else None), key)

    def test_scaled_corners(self):
        """2.12 points against S (10.35), W (31.68) and B (20.06) with the printed lengths of the same number."""
        self.assertEqual(set(cat.SCALED), set(TEE))
        for key, value in cat.SCALED.items():
            s = cat.SLIDERS[key]
            least = min(2.12 * s['key_s'] / 10.35, 2.12 * s['width'] / 31.68, 2.12 * s['head_b'] / 20.06)
            self.assertAlmostEqual(value, math.floor(least * 10) / 10, 9, key)

    def test_room(self):
        for key, s in cat.SLIDERS.items():
            self.assertLess(s['hole_p'] + s['thread_m'], s['length'] - 4, key)
            self.assertLess(s['thread_m'], s['key_s'], key)
            if key in TEE:
                self.assertGreater(s['head_b'] - 2 * s['head_e'], s['thread_m'], key)
                self.assertGreater(s['head_t'], s['head_e'], key)


class Recipe(unittest.TestCase):
    def test_solids_overlap(self):
        """The web starts inside the plate, below the chamfered edges, and ends inside the straight part of the head."""
        for code in PRINTED:
            parts, n = solids(code)
            start, end = parts['Web']['sketch']['origin'][2], parts['Web']['sketch']['origin'][2] + parts['Web']['length']
            self.assertTrue(0 < start < n['plate_h'] - n['end_c'], code)
            floor = n['plate_h'] + n['key_f']
            self.assertTrue(floor < end < floor + n['head_t'] - n['head_e'] if code in TEE else abs(end - floor) < 1e-9, code)

    def test_holes_pass_the_whole_slider(self):
        for code in PRINTED:
            top = built(code)[0]['bodies'][0]['bbox']['max'][2]
            for name in ('LeftHole', 'RightHole'):
                hole = solids(code)[0][name]
                self.assertEqual(hole['base'][2], -1, code)
                self.assertAlmostEqual(hole['base'][2] + hole['length'], top + 1, 9, code)


class Check(unittest.TestCase):
    def test_every_code_passes(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(failed(line.code), [], line.code)

    def test_every_size_is_checked(self):
        for code in PRINTED:
            for name, value in solids(code)[1].items():
                names = failed(code, built(code, {name: value + .1}))
                self.assertEqual(bool(names), not (name == 'key_c' and code in TEE), (code, name))

    def test_every_other_slider_fails(self):
        for code in PRINTED:
            for other in PRINTED:
                self.assertEqual(bool(failed(code, built(other))), code != other, (code, other))

    def test_exchanged_letters_fail(self):
        for code in PRINTED:
            n = solids(code)[1]
            for a, b in [('length', 'width'), ('key_f', 'plate_h')] + ([('head_t', 'head_e'), ('head_b', 'key_s'), ('head_t', 'key_f')] if code in TEE else []):
                self.assertTrue(failed(code, built(code, {a: n[b], b: n[a]})), (code, a, b))

    def test_a_slider_turned_over_or_sideways_fails(self):
        for code in PRINTED:
            top = built(code)[0]['bodies'][0]['bbox']['max'][2]
            self.assertTrue(failed(code, moved(code, lambda p: [p[0], p[1], top - p[2]])), code)
            self.assertTrue(failed(code, moved(code, lambda p: [p[1], p[0], p[2]])), code)

    def test_chamfers_on_the_back_of_the_plate_fail(self):
        for code in PRINTED:
            measurement, faces = built(code)
            for f in faces:
                if f['surface_type'] == 'plane' and abs(f['plane_normal'][0]) > 1e-6 and abs(f['plane_normal'][2]) > 1e-6:
                    f['centroid'][2], f['plane_normal'][2] = 5 - f['centroid'][2], -f['plane_normal'][2]
            self.assertEqual(sum('of the plate, on the side of the web' in n for n in failed(code, (measurement, faces))), 2, code)

    def test_a_slider_is_its_own_mirror_image(self):
        for code in PRINTED:
            for axis in (0, 1):
                self.assertEqual(failed(code, moved(code, lambda p: [-v if i == axis else v for i, v in enumerate(p)])), [], (code, axis))

    def test_a_missing_or_extra_hole_fails(self):
        for code in PRINTED:
            measurement, faces = built(code)
            self.assertTrue(failed(code, (measurement, [f for f in faces if 'cylinder' not in f])), code)
            self.assertIn('no other round face', failed(code, (measurement, [*faces, wall(1.7, (3, 4, 5), (0, 0, 1), (3, 4, 5))])), code)

    def test_what_is_only_drawn_is_never_a_pass(self):
        for code in PRINTED:
            rows = checker.evaluate(GEN.parse(code), *built(code)).rows
            self.assertEqual([r[1] for r in rows if label(r[0]) == 'GAP'], (['slope of the head', 'corners of the web'] if code in TEE else []) + ['thread'], code)

    def test_an_empty_measurement_fails(self):
        for code in PRINTED:
            self.assertTrue(failed(code, ({'bodies': []}, [])), code)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_printed_code(self):
        for code in PRINTED:
            self.assertEqual(self.same(code), (code, None))
            self.assertEqual(self.same(code.lower()), (code, None))
            self.assertEqual(registry.find(code).id, ID)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertEqual(len(lines), 13)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message), code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2909)
        for _ in range(500):
            code = rng.choice([*PRINTED, *cat.REFUSED, 'HFAFST', 'HFAFSTA', 'HFAFSTC6']) + rng.choice(['', '-', ' ', '_', '--']) + rng.choice(['', '', 'L', 'l', 'SET', 'L-', 'X' * 21, 'L+'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0L ') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not an ordering code', code)
            else:
                self.assertEqual(theirs, ours, code)


class Package(unittest.TestCase):
    def test_the_two_designs(self):
        self.assertEqual(sorted(p.name for p in (GEN.dir / 'parametric').iterdir()), DESIGNS)
        for design, rows in zip(DESIGNS, (KEY, TEE)):
            folder = GEN.dir / 'parametric' / design
            self.assertEqual(tomllib.loads((folder / 'generator.toml').read_text())['id'], design)
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual([c['params']['name'] for c in commands(design) if c['command'] == 'config.row'], list(rows))

    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)


if __name__ == '__main__':
    unittest.main()
