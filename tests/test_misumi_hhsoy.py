"""MISUMI offset, stepped, spring and torque hinges: printed values, drawn sizes, the evaluated recipes against the check, both readers."""
import csv
import functools
import json
import math
import random
import re
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_depth
from tests import hinge_recipe as solid, rhai_reader

ID = 'misumi.hhsoy.hinge'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGNS = tuple(sorted(p.name for p in (GEN.dir / 'parametric').iterdir() if p.is_dir()))
READERS = rhai_reader.readers(GEN.dir)
LINES = (GEN.dir / 'codes.txt').read_text().splitlines()
CODES = [line for line in LINES if line and line[0] not in '#!']

# 2019 US pp.3260 and 3261, typed from the page.
PRINTED = {
    'offset': ('L L1 L2 L3 W W1 P1 P2 P3 N t E', {
        '40': (40, 5, 20, 15, 35, 23, 15, 20, 5, 4.2, 1.5, 6.3), '50': (50, 5.5, 26, 18.5, 35, 23, 18.5, 26, 5.5, 4.2, 1.5, 6.3),
        '75': (75, 23, 40, 12, 50, 30, 12, 40, 23, 5, 2, 8.8)}),
    'stepped': ('L W K P J S N', {'5': (41, 36, 8, 25, 7.5, 21, 5.5), '6': (48, 48, 9, 30, 8, 32, 6.5)}),
    'double': ('T T1', {'1.2': (1.2, 8.2), '2.3': (2.3, 9.3), '3.2': (3.2, 10), '5': (5, 12)}),
    'spring': ('L W C C1 t', {'20': (20, 14, 1, 2.2, .5), '25': (25, 32, 3, 5.8, 1.2), '38': (38, 32, 3, 6.5, 1.5), '51': (51, 38, 3, 6.5, 1.5)}),
    'torque': ('L W P J S T E R', {'3': (32, 36, 18, 7.5, 21, 1.2, 4.25, 7.5), '7': (40, 48, 26, 8, 32, 1.2, 4.75, 8.5),
                                  '15': (50, 48, 36, 8, 32, 2, 6.5, 12)}),
    'adjustable': ('S P1 P2 J', {'6': (32, 16, 16, 13.5), '8-6': (37, 16, 21, 13.5), '8': (42, 21, 21, 8.5)}),
}


def recipe(design):
    return solid.commands(GEN.dir / 'parametric' / design / f'{design}.recipe.json')


def vertices(body):
    """The corners of the straight faces, as edges of no length: a place is one when the material around it changes along all three axes."""
    xs, ys, zs = solid.coordinates(body)
    zs = sorted(set(zs) | {z for _, step in body.steps for z in step.stations['z']})
    around, out = (-solid.E, solid.E), []
    for x in xs:
        for y in ys:
            for z in zs:
                cell = {(i, j, k): body.inside(x + around[i], y + around[j], z + around[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
                if all(any(v != cell[tuple(1 - n if a == axis else n for a, n in enumerate(at))] for at, v in cell.items()) for axis in range(3)):
                    out.append({'start': [x, y, z], 'mid': [x, y, z], 'end': [x, y, z]})
    return out


@functools.lru_cache(None)
def upright_walls(body, t=1.2):
    """The flat faces across x above the leaf: where the solid begins or ends along a line across it, the barrel's surface apart."""
    (x0, y0, _), (x1, y1, _) = solid.bounds(body)
    y, out = (y0 + y1) / 2, []
    for z in (t + .3, ):
        xs = [x0 + .0137 + i * .05 for i in range(int((x1 - x0) / .05))]
        for a, b in zip(xs, xs[1:]):
            if body.inside(a, y, z) != body.inside(b, y, z):
                low, high = a, b
                for _ in range(40):
                    middle = (low + high) / 2
                    low, high = (middle, high) if body.inside(middle, y, z) == body.inside(a, y, z) else (low, middle)
                out.append((low, -1 if body.inside(b, y, z) else 1, z))
    return [{'plane_normal': [n, 0, 0], 'centroid': [x, y, z]} for x, n, z in out]


def _built(design, configuration, changes, with_volume):
    steps = recipe(design)
    bodies = solid.build(steps, solid.parameters(steps, configuration, dict(changes)))
    faces, edges, measured = {}, {}, []
    for name, body in bodies.items():
        faces[name], edges[name] = solid.faces_and_edges(body)
        if design == 'torque-hinge':
            axis_h, radius = (float(solid.parameters(steps, configuration, dict(changes))[k]) for k in ('axis_h', 'barrel_d'))
            leaf = float(solid.parameters(steps, configuration, dict(changes))['leaf_t'])
            faces[name] = faces[name] + [f for f in upright_walls(body, leaf)          # not the barrel's own surface
                                         if abs(math.hypot(f['centroid'][0], f['centroid'][2] - axis_h) - radius / 2) > 1e-3]
        edges[name] = edges[name] + vertices(body)
        low, high = solid.bounds(body)
        measured.append({'name': name, 'closed': True, 'bbox': {'min': low, 'max': high},
                         'volume_mm3': solid.volume(body, .15) if with_volume else None})
    return {'bodies': measured}, faces, edges


def built(code, with_volume=False, **changes):
    """What SolidCraft measures on the design, configuration row and parameters that the reader gives for `code`; `changes`: other values."""
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        raise AssertionError(message)
    return _built(design, READERS[design].parse(code)[0]['configuration'], tuple(sorted(changes.items())), with_volume)


def row(code):
    design = cat.parse(code).design
    name = READERS[design].parse(code)[0]['configuration']
    values = next(c['params'] for c in recipe(design) if c['command'] == 'config.row' and c['params']['name'] == name)['values']
    return {k.removeprefix('param:'): v for k, v in values.items()}


def failures(code, measured):
    rows = checker.evaluate(cat.parse(code), *measured).rows
    return [r[1] for r in rows if not r[0] and (measured[0]['bodies'][0]['volume_mm3'] is not None or not r[1].endswith(': volume'))]


def python(code):
    try:
        return cat.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READERS[design].parse(code)[0]['properties']['part_number'], None


class Printed(unittest.TestCase):
    def test_size_tables(self):
        for family, (letters, sizes) in PRINTED.items():
            self.assertEqual(list(cat.SIZES[family]), list(sizes), family)
            for key, values in sizes.items():
                self.assertEqual(tuple(cat.SIZES[family][key][k] for k in letters.split()), values, (family, key))

    def test_the_letters_add_up(self):
        for key, r in cat.SIZES['offset'].items():
            self.assertEqual((r['L1'] + r['L2'] + r['L3'], r['P1'] + r['P2'] + r['P3']), (r['L'], r['L']), key)
            self.assertEqual(r['W'] - r['W1'], 2 * cat.DRAWING[f"offset_{r['shape'].lower()}_edge"], key)
        for key, r in cat.SIZES['stepped'].items():
            self.assertEqual((2 * r['K'] + r['P'], 2 * r['J'] + r['S']), (r['L'], r['W']), key)
        for key, r in cat.SIZES['torque'].items():
            self.assertEqual((2 * 7 + r['P'], 2 * r['J'] + r['S']), (r['L'], r['W']), key)
        for key, r in cat.SIZES['adjustable'].items():
            self.assertEqual((r['P1'] + r['P2'], cat.DRAWING['adj_w'] / 2 - r['P1']), (r['S'], r['J']), key)

    def test_drawn_sizes_follow_from_the_readings(self):
        """Smallest result against every printed length named for the reading, rounded down to 0.1 mm."""
        with (GEN.dir / 'data/readings.csv').open(newline='') as f:
            marks = {(m['figure'], m['name']): m for m in csv.DictReader(f)}
        for (family, key), values in cat.DRAWN.items():
            figure, sizes = cat.printed(family, key)
            for name, value in values.items():
                mark = marks[figure, name]
                exact = min(float(mark['points']) / float(marks[figure, a]['points']) * sizes[a]
                            for a in mark['against'].split() if sizes.get(a) is not None)
                self.assertTrue(exact - .1 < value <= exact + 1e-9, (family, key, name, exact, value))
        self.assertEqual(cat.DRAWN['offset', '40'], {'pin_d': 2.9, 'clearance': .5})
        self.assertEqual(cat.DRAWN['offset', '75'], {'pin_d': 4, 'clearance': .7, 'corner_r': 2.6})
        self.assertEqual(cat.DRAWN['adjustable', '8-6'], {'end': 16.9, 'gap': 1})


class Geometry(unittest.TestCase):
    def test_every_size_passes_its_check_with_volume(self):
        """With a volume in the replies too: it depends on scaled lengths, so it is listed and not compared."""
        for code in CODES:
            with self.subTest(code=code):
                self.assertEqual(failures(code, built(code, with_volume=True)), [])

    def test_scaled_lengths_and_volume_are_listed_as_gaps(self):
        rows = checker.evaluate(cat.parse('HHSOY75'), *built('HHSOY75')).rows
        gaps = ' | '.join(r[1] for r in rows if r[0] == checker.GAP)
        for what in ('volume', 'bore diameter', 'corner radius', 'upright face at a scaled x', 'knuckle end', 'Pin: diameter'):
            self.assertIn(what, gaps)

    def test_the_mirror_image_fails(self):
        for code in CODES:
            with self.subTest(code=code):
                measured, faces, edges = built(code)
                bodies, turned_faces, turned_edges = [], {}, {}
                for b in measured['bodies']:
                    n = b['name']
                    turned_faces[n], turned_edges[n], box = solid.mirrored(faces[n], edges[n], b['bbox'])
                    bodies.append(dict(b, bbox=box))
                self.assertTrue(failures(code, ({'bodies': bodies}, turned_faces, turned_edges)))

    def test_exchanged_leaves_fail(self):
        for code in CODES:
            if code.startswith('HHPT') and not code.startswith('HHPTF'):
                continue                                     # one body
            with self.subTest(code=code):
                swap = {'Left leaf': 'Right leaf', 'Right leaf': 'Left leaf'}
                measured, faces, edges = built(code)
                turned = ({'bodies': [dict(m, name=swap.get(m['name'], m['name'])) for m in measured['bodies']]},
                          {swap.get(k, k): v for k, v in faces.items()}, {swap.get(k, k): v for k, v in edges.items()})
                self.assertTrue(failures(code, turned))

    def test_swapped_letters_fail(self):
        for code, a, b in (
                ('HHSOY40', 'left_low', 'right_low'), ('HHSOY40', 'left_pitch', 'hole_x'), ('HHSOY75', 'left_low', 'right_low'),
                ('HHSOY50', 'left_low', 'left_pitch'), ('HHSOY75', 'hole_x', 'left_pitch'),
                ('HHPSSD6', 'edge_to_hole', 'hole_low'), ('HHPSSD6', 'hole_low', 'hole_pitch'), ('HHPSSD5', 'axis_h', 'drop'),
                ('HHSD1.2', 'left_drop', 'axis_h'), ('HHSD5', 'hole_x', 'hole_pitch'),
                ('HHSP38', 'hole_x', 'hole_pitch'), ('HHSP20', 'axis_h', 'pin_d'),
                ('HHPT7', 'axis_h', 'barrel_d'), ('HHPT7', 'edge_to_hole', 'hole_low'), ('HHPT15', 'hole_span', 'hole_pitch'),
                ('HHPTF8-6', 'left_x', 'right_x'), ('HHPTF8', 'leaf_t', 'cb_floor'), ('HHPTF6', 'hole_low', 'hole_pitch'), ('HHPTF6', 'hole_d', 'cb_d')):
            with self.subTest(code=code, a=a, b=b):
                values = {c['params']['name']: c['params']['expression'] for c in recipe(cat.parse(code).design) if c['command'] == 'parameters.add'}
                values.update(row(code))
                self.assertNotEqual(float(values[a]), float(values[b]))
                self.assertTrue(failures(code, built(code, **{a: values[b], b: values[a]})))

    def test_a_small_error_in_any_row_value_fails(self):
        for code in ('HHSOY50', 'HHSOY75', 'HHPSSD6', 'HHSD2.3', 'HHSP51', 'HHSP20', 'HHPT15', 'HHPTF8-6'):
            family = cat.TYPES[cat.parse(code).part_type]['family']
            scaled = {'clearance', 'knuckle_l', 'end_l', 'inner_l', 'gap_l', 'barrel_l', 'web_x'}
            scaled |= {'offset': {'pin_d', 'corner_r'}, 'double': {'corner_r'}}.get(family, set())
            for name, value in row(code).items():
                with self.subTest(code=code, name=name):
                    found = failures(code, built(code, **{name: f'{float(value) + .05:g}'}))
                    if name in scaled:                       # not printed: never counted
                        self.assertEqual(found, [])
                    else:
                        self.assertTrue(found)

    def test_the_offset_of_the_holes_has_its_side(self):
        """Seen from the front: on 40 and 50 the left holes are the low ones, on 75 the high ones."""
        for code, sign in (('HHSOY40', -1), ('HHSOY50', -1), ('HHSOY75', 1)):
            holes = {b.name: [h.y for h in b.holes] for b in cat.parse(code).bodies}
            self.assertEqual(math.copysign(1, holes['Left leaf'][0] - holes['Right leaf'][0]), sign, code)


class Codes(unittest.TestCase):
    def same(self, code):
        ours, theirs = python(code), solidcraft(code)
        self.assertEqual(ours, theirs, code)
        return ours

    def test_every_type_and_size_is_built_once(self):
        self.assertEqual(sorted(CODES), sorted(t + s for t in cat.TYPES for s in cat.sizes(t)))
        self.assertEqual(len(CODES), 22)
        for code in CODES:
            self.assertEqual(self.same(code), (code, None))
            self.assertEqual(rhai_reader.read(GEN.dir, code)[0], cat.parse(code).design)

    def test_other_spellings(self):
        for code in ('hhsd3.2', 'HHSD-3.2', 'HHSD 3.2'):
            self.assertEqual(self.same(code), ('HHSD3.2', None))
        self.assertEqual(self.same('HHPTF-8-6'), ('HHPTF8-6', None))

    def test_refusals_state_their_reason(self):
        lines = [line for line in LINES if line.startswith('!')]
        self.assertGreater(len(lines), 10)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message))

    def test_near_codes_name_the_right_one(self):
        for code, named in (('HHSD12', 'HHSD1.2'), ('HHSD3', 'HHSD3.2'), ('HHPTF86', 'HHPTF8-6'), ('HHPT7-SST', 'HHPT7'), ('HHSP38-SET', 'HHSP38')):
            message = self.same(code)[1]
            self.assertTrue(message and re.search(rf'(?<!\S){re.escape(named)}(?=$|\?| )', message), message)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(3260)
        numbers = sorted({s for t in cat.TYPES for s in cat.sizes(t)})
        for _ in range(900):
            code = (rng.choice([*cat.TYPES, 'hhsoy', 'HHPTX']) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice([*numbers, '10', '86', '4'])
                    + rng.choice(['', '', '', '-SET', '-SST', '-B', '-', 'SET']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BFS0.5') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in CODES:
            self.assertEqual(registry.find(code).id, ID, code)


class Package(unittest.TestCase):
    def test_the_pin_that_no_leaf_is_printed_to_hold_is_declared(self):
        """p.3260 draws the pin of HHSOY, HHPSSD, HHSD and HHSP and names no leaf for it."""
        declared = " ".join(tomllib.loads((GEN.dir / "generator.toml").read_text())["guarantee"]["not_guaranteed"])
        self.assertIn("which leaf holds the pin", declared)

    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), [[str(v) for v in r] for r in rows], (design, name))

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [], design)
            self.assertNotIn('g', [c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add'])
        self.assertEqual(len({(GEN.dir / 'parametric' / d / 'generator.rhai').read_text() for d in DESIGNS}), 1)

    def test_a_design_reads_back_as_its_code(self):
        for code in CODES:
            values = READERS[cat.parse(code).design].parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['size_code'], code)

    def test_proof_page(self):
        proof = GEN.module('proof')
        for code in ('HHSOY75', 'HHSD5', 'HHPT3', 'HHPTF8'):
            build = {'properties': {'bodies': built(code)[0]['bodies']}}
            for line in proof.dimensions(code, None, None, build):
                self.assertLessEqual(abs(line['ours'] - line['printed']), line['tol'] + 1e-9, (code, line['item']))
            self.assertTrue(proof.drawing(code)['schematic'] and proof.notes(code, None, None))


if __name__ == '__main__':
    unittest.main()
