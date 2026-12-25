"""MISUMI anchor stands: the printed values, the check (exchanged W and V, turned base, missing holes), the recipe and its code reader."""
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

ID = 'misumi.hftank.anchor-stand'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGN = GEN.dir / 'parametric/hftank-stand'
RECIPE = json.loads((DESIGN / 'hftank-stand.recipe.json').read_text())['commands']
# Typed from 2019 US p.2934: anchor holes, A, W, V, number of M6 holes.
PRINTED = {'HFTANK6-3030': (4, 150, 31, None, 4), 'HFTANK6-3060': (4, 150, 62, 31, 6), 'HFTANK8-4040': (4, 170, 41, None, 4), 'HFTANK8-4080': (4, 170, 82, 41, 6),
           'HFTANM6-3030': (2, 150, 31, None, 4), 'HFTANM6-3060': (2, 150, 62, 31, 6), 'HFTANM8-4040': (2, 170, 41, None, 4), 'HFTANM8-4080': (2, 170, 82, 41, 6)}


def solids(code, change=None):
    """The active solids of the recipe with the row the reader gives for `code`, every number worked out."""
    reply, message = READERS['hftank-stand'].parse(code)
    assert message is None, message
    numbers = {c['params']['name']: float(c['params']['expression']) for c in RECIPE if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    row = next(c['params']['values'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    numbers.update({k[6:]: float(v) for k, v in row.items() if k.startswith('param:')})
    numbers.update(change or {})
    off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}

    def at(v):
        if isinstance(v, list):
            return [at(x) for x in v]
        return float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)

    out, outline = {}, []
    for command in RECIPE:
        name, p = command['command'], command['params']
        if name == 'sketch.line':
            outline = at(p['points'])
        elif name == 'solid.extrude':
            out[p['name']] = {'outline': outline, 'top': at(p['distance'])}
        elif name == 'solid.box':
            corner = at(p['corner'])
            out[p['name']] = {'low': corner, 'high': [a + at(p[k]) for a, k in zip(corner, ('length', 'width', 'height'))]}
        elif name == 'solid.cylinder' and p['name'] not in off:
            out[p['name']] = {'base': at(p['base']), 'radius': at(p['diameter']) / 2, 'length': at(p['height']), 'axis': 'XYZ'.index(p['axis'])}
    return out, numbers


def plane(normal, centroid):
    return {'surface_type': 'plane', 'plane_normal': list(normal), 'centroid': list(centroid)}


def built(code, change=None):
    """inspect.measure and model.faces of that recipe."""
    parts, numbers = solids(code, change)
    outline, top, tube, cavity = parts['Base']['outline'], parts['Base']['top'], parts['Tube'], parts['Cavity']
    faces = []
    for a, b in zip(outline, outline[1:] + outline[:1]):
        size = math.dist(a, b)
        faces.append(plane(((b[1] - a[1]) / size, (a[0] - b[0]) / size, 0), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, top / 2)))
    faces.append(plane((0, 0, -1), (0, 0, 0)))
    beside = tube['high'][0] < max(p[0] for p in outline) - 1e-6                    # the tube stands inside the base: one ring, else two halves
    faces += [plane((0, 0, 1), (0, 0, top))] if beside else [plane((0, 0, 1), (0, y, top)) for y in (-50, 50)]
    faces += [plane((0, 0, 1), (0, 0, cavity['low'][2])), plane((0, 0, 1), (0, 0, tube['high'][2]))]
    for box in (tube, cavity):
        for axis in (0, 1):
            for end in ('low', 'high'):
                faces.append(plane([int(i == axis) for i in range(3)], [box[end][axis] if i == axis else 76 if i == 2 else 0 for i in range(3)]))
    for name, p in parts.items():
        if 'radius' in p:
            axis = p['axis']
            middle = [v + p['length'] / 2 if i == axis else v for i, v in enumerate(p['base'])]
            faces.append({'surface_type': 'cylinder', 'centroid': middle, 'cylinder': {'radius': p['radius'], 'origin': list(p['base']), 'axis': [int(i == axis) for i in range(3)]}})
    low = [min(min(p[i] for p in outline), tube['low'][i]) for i in (0, 1)] + [0]
    high = [max(max(p[i] for p in outline), tube['high'][i]) for i in (0, 1)] + [tube['high'][2]]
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
        self.assertEqual({k: tuple(s[n] for n in ('anchors', 'base_a', 'tube_w', 'tube_v', 'taps')) for k, s in cat.STANDS.items()}, PRINTED)
        self.assertEqual([t['mass_g'] for t in cat.TYPES.values()], [1350, 1650, 1900, 2210, 800, 1000, 1100, 1400])

    def test_drawing(self):
        for key, s in cat.STANDS.items():
            self.assertEqual([s[k] for k in ('base_t', 'corner_c', 'hole_d', 'hole_edge', 'wall', 'tap_d')], [6, 5, 13, 20, 3.2, 6], key)
            self.assertEqual((s['total_h'], s['tube_h'], s['tap_down'], s['tap_up']), (146, 140, 30, 110), key)
            self.assertEqual((s['base_t'] + s['tube_h'], s['tap_down'] + s['tap_up']), (s['total_h'], s['tube_h']), key)

    def test_set_screws(self):
        for key, t in cat.TYPES.items():
            self.assertEqual(t['screws'], f"MSSF6-{12 if '6-' in key else 16} x {PRINTED[key][4]}", key)


class Recipe(unittest.TestCase):
    def test_bases(self):
        """HFTANM: A by W + 6.4, the long side beside V."""
        for code, x, y in (('HFTANK6-3060', 150, 150), ('HFTANM6-3030', 37.4, 150), ('HFTANM6-3060', 68.4, 150), ('HFTANM8-4040', 47.4, 170), ('HFTANM8-4080', 88.4, 170)):
            box = built(code)[0]['bodies'][0]['bbox']
            for got, want in zip(box['max'], (x / 2, y / 2, 146)):
                self.assertAlmostEqual(got, want, 9, code)

    def test_cuts_pass_both_faces(self):
        """Every hole overshoots its wall by 1 mm, and no hole of one wall reaches the next."""
        for code in PRINTED:
            parts, n = solids(code)
            for name, p in parts.items():
                if 'radius' in p:
                    self.assertAlmostEqual(p['length'], (n['base_t'] if 'Base' in name else n['wall']) + 2, 9, (code, name))
            self.assertEqual(sum('Tap' in name for name in parts), PRINTED[code][4], code)
            self.assertEqual(sum('BaseHole' in name for name in parts), PRINTED[code][0], code)
            self.assertGreater(parts['Cavity']['high'][2], parts['Tube']['high'][2], code)
            self.assertLess(parts['Tube']['low'][2], parts['Base']['top'], code)


class Check(unittest.TestCase):
    def test_every_code_passes(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(failed(line.code), [], line.code)

    def test_every_size_is_checked(self):
        for code in PRINTED:
            numbers = solids(code)[1]
            for name, value in numbers.items():
                if name == 'tap_x' and PRINTED[code][4] == 4 or name == 'hole_x' and PRINTED[code][0] == 2:
                    continue                                                    # both holes move apart by it; tested below
                self.assertTrue(failed(code, built(code, {name: value + .1})), (code, name))

    def test_holes_off_the_center_line_fail(self):
        self.assertTrue(failed('HFTANM6-3030', built('HFTANM6-3030', {'hole_x': .1})))
        self.assertTrue(failed('HFTANM6-3030', built('HFTANM6-3030', {'tap_x': .1})))

    def test_exchanged_w_and_v_fail(self):
        for code in PRINTED:
            n = solids(code)[1]
            if n['tube_w'] != n['tube_v']:
                self.assertTrue(failed(code, built(code, {'tube_w': n['tube_v'], 'tube_v': n['tube_w']})), code)

    def test_a_turned_base_fails(self):
        for code in PRINTED:
            n = solids(code)[1]
            if n['base_x'] != n['base_y']:
                turned = built(code, {'base_x': n['base_y'], 'base_y': n['base_x'], 'hole_x': n['hole_y'], 'hole_y': n['hole_x']})
                self.assertTrue(failed(code, turned), code)

    def test_every_other_stand_fails(self):
        for code in PRINTED:
            for other in PRINTED:
                self.assertEqual(bool(failed(code, built(other))), code != other, (code, other))

    def test_a_stand_upside_down_fails(self):
        for code in PRINTED:
            self.assertTrue(failed(code, moved(code, lambda p: [p[0], p[1], 146 - p[2]])), code)

    def test_a_stand_is_its_own_mirror_image(self):
        for code in PRINTED:
            for axis in (0, 1):
                self.assertEqual(failed(code, moved(code, lambda p: [-v if i == axis else v for i, v in enumerate(p)])), [], (code, axis))

    def test_a_missing_face_or_hole_fails(self):
        for code in ('HFTANK8-4080', 'HFTANM6-3030'):
            measurement, faces = built(code)
            for at in [i for i, f in enumerate(faces) if 'cylinder' in f]:
                self.assertTrue(failed(code, (measurement, faces[:at] + faces[at + 1:])), (code, at))
            extra = {'surface_type': 'cylinder', 'centroid': [3, 4, 5], 'cylinder': {'radius': 1.7, 'origin': [3, 4, 5], 'axis': [0, 0, 1]}}
            self.assertIn('no other round face', failed(code, (measurement, [*faces, extra])), code)

    def test_a_base_with_a_hole_under_the_tube_fails(self):
        for code in PRINTED:
            measurement, faces = built(code)
            floor = next(i for i, f in enumerate(faces) if f['centroid'] == [0, 0, 6])
            self.assertTrue(any(n.startswith('the base closes the tube') for n in failed(code, (measurement, faces[:floor] + faces[floor + 1:]))), code)

    def test_thread_and_mass_are_never_a_pass(self):
        rows = checker.evaluate(GEN.parse('HFTANK6-3030'), *built('HFTANK6-3030')).rows
        self.assertEqual([r[1] for r in rows if label(r[0]) == 'GAP'], ['thread', 'mass'])

    def test_an_empty_measurement_fails(self):
        self.assertTrue(failed('HFTANK6-3030', ({'bodies': []}, [])))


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
        rng = random.Random(2934)
        for _ in range(500):
            code = rng.choice([*PRINTED, *cat.REFUSED, 'HFTANK', 'HFTANK5', 'HFTANL6-3030']) + rng.choice(['', '-', ' ', '_', '--']) + rng.choice(['', 'SET', 'set', 'SST', '3030', '3030SET', '4040-SET', 'SET-', 'X' * 21, 'S+T'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0K ') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not an ordering code', code)
            else:
                self.assertEqual(theirs, ours, code)


class Package(unittest.TestCase):
    def test_the_design(self):
        self.assertEqual([p.name for p in (GEN.dir / 'parametric').iterdir()], ['hftank-stand'])
        self.assertEqual(tomllib.loads((DESIGN / 'generator.toml').read_text())['id'], 'hftank-stand')
        self.assertEqual(recipe_static.check(DESIGN), [])
        self.assertEqual({c['params']['name'] for c in RECIPE if c['command'] == 'config.row'}, set(PRINTED))

    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('hftank-stand').items():
            with (DESIGN / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), rows, name)


if __name__ == '__main__':
    unittest.main()
