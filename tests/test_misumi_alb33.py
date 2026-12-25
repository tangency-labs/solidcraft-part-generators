"""MISUMI ALB33 and ALB44 L blocks: the printed values, the check, the recipe rows and the two code readers."""
import copy
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

ID = 'misumi.alb33.side-hole-block'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
VALID = [line.code for line in GEN.codes() if line.valid]


# 2019 US pp.1895-1898, typed from the page: type -> page, holes, A range, B range, the single B that is refused, least B with N.
PRINTED = {'33HS': ('1895', 3, (65, 120), (50, 120), None, None), '33VS': ('1896', 3, (65, 120), (65, 120), 50, None),
           '44HS': ('1897', 4, (80, 120), (65, 120), None, None), '44VS': ('1898', 4, (80, 120), (80, 120), 65, 85)}
DOWELS = {'6F': (6, .01, .022), '6H': (6, 0, .008), '8F': (8, .013, .028), '8H': (8, 0, .009)}
EXAMPLES = ('SALB33HS25-T17-A74-B62-M8-D8F-MA8-DA8F', 'SALB33VS25-T17-A74-B65-M8-D8F-MA8-DA8F', 'ALB44HS25-T17-A80-B100-M10-D8F-MA8-DA8F')


def number(value, names):
    if not isinstance(value, str):
        return float(value)
    return float(eval(value, {'__builtins__': {}, 'sqrt': math.sqrt, 'min': min, 'max': max}, names))


def commands(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def crossings(outline, k, value):
    """Where the line at `value` passes the sides of the outline (X, Z points), along X (k = 0) or Z (k = 1)."""
    other, hits = 1 - k, []
    for a, b in zip(outline, outline[1:] + outline[:1]):
        if (a[other] - value) * (b[other] - value) < 0:
            hits.append(a[k] + (b[k] - a[k]) * (value - a[other]) / (b[other] - a[other]))
    return sorted(hits)


class Solid:
    """The recipe's own steps as plain geometry: one prism along Y, round bores and threads."""

    def __init__(self, steps, values, suppressed, homes=()):
        at = lambda v: number(v, values)
        self.bores, self.threads, self.homes, plane = {}, [], dict(homes), None
        for step in steps:
            p = step['params']
            if p.get('name') in suppressed:
                continue
            if step['command'] == 'solid.box':
                x, y, z = map(at, p['corner'])
                dx, dy, dz = at(p['length']), at(p['width']), at(p['height'])
                self.outline, self.reach = [(x, z), (x + dx, z), (x + dx, z + dz), (x, z + dz)], (y, y + dy)
            elif step['command'] == 'sketch.create':
                plane = p['plane']
                assert (plane['x_dir'], plane['y_dir']) == ([0, 0, 1], [1, 0, 0])            # so the sketch looks along +Y
            elif step['command'] == 'sketch.line':
                assert p['closed']
                self.outline = [(at(b) + at(plane['origin'][0]), at(a) + at(plane['origin'][2])) for a, b in p['points']]
            elif step['command'] == 'solid.extrude':
                start = at(plane['origin'][1])
                self.reach = (start, start + at(p['distance']))
            elif step['command'] == 'solid.cylinder':
                self.bores[p['name']] = (p['axis'], [at(v) for v in p['base']], at(p['height']), at(p['diameter']) / 2)
            elif step['command'] == 'solid.thread':
                self.threads.append((p['designation'], p['name']))

    def wall(self, name):
        """(low, high) of the wall a bore leaves along its axis, and which of its two ends stop inside the material."""
        axis, base, height, radius = self.bores[name]
        k = 'XYZ'.index(axis)
        low, high = base[k], base[k] + height
        if axis == 'Y':
            inside = {self.reach}
            assert all(len(crossings(self.outline, 0, base[2] + d)) >= 2 for d in (-radius, 0, radius))
        else:
            inside = set()
            for d in (-radius, 0, radius):                # the whole circle meets the same two flat faces
                hits = crossings(self.outline, k // 2, (base[2] if axis == 'X' else base[0]) + d)
                inside.add(next((a, b) for a, b in zip(hits[::2], hits[1::2]) if a < high and b > low))
            assert self.reach[0] < base[1] - radius and base[1] + radius < self.reach[1]
        assert len({(round(a, 6), round(b, 6)) for a, b in inside}) == 1, (name, inside)
        a, b = next(iter(inside))
        assert low < a or high > b, f'{name} opens nowhere'
        return (max(low, a), min(high, b)), (low > a, high < b)

    def bore_at(self, point):
        """The bore whose wall holds the point."""
        found = []
        for name, (axis, base, _, radius) in self.bores.items():
            k = 'XYZ'.index(axis)
            u, v = [i for i in range(3) if i != k]
            low, high = self.wall(name)[0]
            if abs(math.hypot(point[u] - base[u], point[v] - base[v]) - radius) < 1e-6 and low < point[k] < high:
                found.append(name)
        assert len(found) == 1, (point, found)
        return found[0]

    def replies(self):
        """What inspect.measure, model.faces, model.edges and model.threads answer."""
        faces, edges, threads = [], [], []
        pairs = list(zip(self.outline, self.outline[1:] + self.outline[:1]))
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in pairs) / 2
        turn, middle = math.copysign(1, area), sum(self.reach) / 2
        for a, b in pairs:
            dx, dz = b[0] - a[0], b[1] - a[1]
            size = math.hypot(dx, dz) * turn
            faces.append(flat([dz / size, 0, -dx / size], [(a[0] + b[0]) / 2, middle, (a[1] + b[1]) / 2]))
        faces += [flat([0, -1, 0], [0, self.reach[0], 0]), flat([0, 1, 0], [0, self.reach[1], 0])]
        volume = abs(area) * (self.reach[1] - self.reach[0])
        for name, (axis, base, _, radius) in self.bores.items():
            k = 'XYZ'.index(axis)
            u, v = [i for i in range(3) if i != k]
            (low, high), stops = self.wall(name)
            volume -= math.pi * radius ** 2 * (high - low)
            along = [float(i == k) for i in range(3)]
            faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': put(base, k, low), 'axis': along}})
            for place, inside, sign in ((low, stops[0], 1), (high, stops[1], -1)):
                near, far = put(base, k, place), put(base, k, place)
                near[u] += radius
                far[u] -= radius
                edges.append({'start': near, 'mid': far, 'end': near})
                if inside:
                    faces.append(flat([sign * c for c in along], put(base, k, place)))
        for size, thread in self.threads:
            name = self.homes[thread]
            axis, base = self.bores[name][:2]
            k = 'XYZ'.index(axis)
            low, high = self.wall(name)[0]
            threads.append({'designation': size, 'axis_point': put(base, k, low), 'axis': [float(i == k) for i in range(3)],
                            'start': 0, 'end': high - low})
        return [{'name': 'Main', 'closed': True, 'volume_mm3': volume}], faces, edges, threads


def flat(normal, center):
    return {'surface_type': 'plane', 'plane_normal': normal, 'centroid': center}


def put(point, k, value):
    out = [float(v) for v in point]
    out[k] = value
    return out


def moved(replies, turn):
    """The same answers with every point and direction passed through `turn`."""
    bodies, faces, edges, threads = copy.deepcopy(replies)
    for face in faces:
        if 'cylinder' in face:
            face['cylinder'].update(origin=turn(face['cylinder']['origin']), axis=turn(face['cylinder']['axis']))
        else:
            face.update(plane_normal=turn(face['plane_normal']), centroid=turn(face['centroid']))
    edges = [{name: turn(point) for name, point in edge.items()} for edge in edges]
    for thread in threads:
        thread.update(axis_point=turn(thread['axis_point']), axis=turn(thread['axis']))
    return bodies, faces, edges, threads


def mirrored(replies, k):
    """The mirror image: every coordinate along axis k changes sign."""
    return moved(replies, lambda p: [-v if i == k else v for i, v in enumerate(p)])


def history(steps):
    """(step index, parameter texts, suppressed features) before every step."""
    values, suppressed = {}, set()
    for i, step in enumerate(steps):
        yield i, dict(values), set(suppressed)
        p = step['params']
        if step['command'] in ('parameters.add', 'parameters.change'):
            values[p['name']] = p['expression']
        elif step['command'] == 'timeline.suppress':
            (suppressed.add if p['suppressed'] else suppressed.discard)(p['feature'])


def numbers(values, steps):
    texts = {s['params']['name'] for s in steps if s['command'] == 'parameters.add' and s['params']['unit'] == 'text'}
    return {k: number(v, {}) for k, v in values.items() if k not in texts}


def homes(steps):
    """{thread: the bore its wall point picks at that step}: SolidCraft keeps the face, also when a row moves or resizes it."""
    return {steps[i]['params']['name']: Solid(steps[:i], numbers(values, steps), suppressed).bore_at(steps[i]['params']['faces'][0]['point'])
            for i, values, suppressed in history(steps) if steps[i]['command'] == 'solid.thread'}


def built(code, **changes):
    """The part SolidCraft should build for `code`; `changes` replaces parameters, to make a wrong part."""
    design = rhai_reader.read(GEN.dir, code)[0]
    reply = READERS[design].parse(code)[0]
    steps = commands(design)
    *_, (_, values, _) = history(steps)
    row = next(s['params']['values'] for s in steps if s['command'] == 'config.row' and s['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')})
    values.update({k: str(v) for k, v in reply['parameters'].items()})
    suppressed = {k.removeprefix('suppress:') for k, v in row.items() if k.startswith('suppress:') and v}
    values = numbers(values, steps) | changes
    return Solid(steps, values, suppressed, homes(steps))


def results(code, replies=None):
    rows = checker.evaluate(GEN.parse(code), *(replies or built(code).replies()))
    return {r[1]: r[0] for r in rows.rows}


def failed(code, replies):
    return {name for name, ok in results(code, replies).items() if not ok}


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


class Printed(unittest.TestCase):
    def test_types_and_ranges(self):
        for family, (page, holes, a, b, open_, least) in PRINTED.items():
            for prefix, material in (('ALB', 'A-36 steel'), ('SALB', '303/304 stainless steel')):
                row = cat.TYPES[prefix + family]
                self.assertEqual((row['page'], row['holes'], (row['a_min'], row['a_max']), (row['b_min'], row['b_max']), row['b_open'], row['n_b_min']),
                                 (page, holes, a, b, open_, least), prefix + family)
                self.assertEqual((row['widths'], row['t_min'], row['t_max'], row['material'], row['form']), ('20|25', 10, 20, material, family[2:]))
        self.assertEqual(len(cat.TYPES), 8)

    def test_holes_and_places(self):
        self.assertEqual({k: (r['nominal'], r['lower'], r['upper']) for k, r in cat.DOWELS.items()},
                         {p + k: v for p in ('D', 'DA') for k, v in DOWELS.items()})
        self.assertEqual({k: (r['thread'], r['diameter']) for k, r in cat.SELECTION.items()},
                         {'N9': (None, 9), 'N11': (None, 11), 'M8': ('M8', 6.8), 'M10': ('M10', 8.5),
                          'NA9': (None, 9), 'NA11': (None, 11), 'MA8': ('M8', 6.8), 'MA10': ('M10', 8.5)})
        self.assertEqual({k: (r['top'], r['base']) for k, r in cat.HOLES.items()}, {'3': (40.0, '10|25|40'), '4': (55.0, '10|25|40|55')})
        self.assertEqual(cat.DRAWING, {'leg': 20.0, 'hole_line': 10.0, 'selection': 15.0, 'dowel_2': 30.0, 'selection_2': 45.0, 'chamfer': 1.5})

    def test_the_samples_build_every_row(self):
        for design, reader in READERS.items():
            rows = {s['params']['name'] for s in commands(design) if s['command'] == 'config.row'}
            made = {reply[0]['configuration'] for code in VALID if (reply := reader.parse(code))}
            self.assertEqual(rows, made, design)
            self.assertEqual(len(rows), 32)


class Shape(unittest.TestCase):
    HS, VS = 'ALB44HS25-T17-A100-B90-M10-D8F-NA11-DA6H', 'ALB44VS25-T17-A100-B90-M10-D8F-NA11-DA6H'

    def test_a_wrong_dimension_fails(self):
        for code, change, row in ((self.HS, {'width_w': 24}, 'W, across the block'), (self.HS, {'thick_t': 16}, 'T, thickness of the upright leg'),
                                  (self.VS, {'thick_t': 16}, 'T, thickness of the base'), (self.HS, {'height_a': 101}, 'A, bottom to the top of the upright leg'),
                                  (self.HS, {'length_b': 89}, 'B, toe to the outer face of the upright leg'), (self.HS, {'leg': 19}, '20.0, height of the base'),
                                  (self.VS, {'leg': 21}, '20.0, thickness of the upright leg'), (self.HS, {'top': 54}, 'upright leg: dowel hole 55 below the top: Z of its axis'),
                                  (self.VS, {'base_4': 54}, 'base: selection hole 55 from the toe: X of its axis'), (self.HS, {'hole_line': 9}, 'base: dowel hole 10 from the toe: Z of its axis'),
                                  (self.HS, {'base_dowel_d': 8.0045}, 'base: dowel hole 10 from the toe: diameter'),
                                  (self.VS, {'up_sel_d': 9}, 'upright leg: selection hole 40 below the top: diameter'),
                                  (self.VS, {'chamfer': 1}, '1.5 x 45 degrees at the outer lower corner')):
            with self.subTest(code=code, change=change):
                self.assertIn(row, failed(code, built(code, **change).replies()))

    def test_swapped_letters_fail(self):
        for code in (self.HS, self.VS):
            self.assertIn('A, bottom to the top of the upright leg', failed(code, built(code, height_a=90, length_b=100).replies()))
            wrong = failed(code, built(code, base_dowel_d=6.004, up_dowel_d=8.0205).replies())
            self.assertIn('base: dowel hole 10 from the toe: diameter', wrong)
            self.assertIn('upright leg: dowel hole 55 below the top: diameter', wrong)
        self.assertTrue(failed(self.HS, built(self.HS.replace('M10', 'N11').replace('NA11', 'MA10')).replies()))

    def test_side_holes_belong_to_the_leg_the_type_names(self):
        self.assertTrue(failed(self.HS, built(self.VS).replies()))
        self.assertTrue(failed(self.VS, built(self.HS).replies()))

    def test_the_mirror_image_fails(self):
        for code in (self.HS, self.VS, *EXAMPLES):
            for k in (0, 2):
                self.assertTrue(failed(code, mirrored(built(code).replies(), k)), (code, k))

    def test_a_missing_or_wrong_thread_fails(self):
        bodies, faces, edges, threads = built(self.HS).replies()
        self.assertEqual(len(threads), 2)
        self.assertIn('threads', failed(self.HS, (bodies, faces, edges, threads[1:])))
        for thread in threads:
            thread['designation'] = 'M8'
        self.assertIn('base: selection hole 25 from the toe: thread', failed(self.HS, (bodies, faces, edges, threads)))

    def test_the_tap_drill_is_never_a_pass(self):
        self.assertEqual(results(self.HS)['base: selection hole 25 from the toe: tap drill'], checker.GAP)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples_and_spellings(self):
        for code in EXAMPLES:
            self.assertEqual(self.same(code), (code, None))
            self.assertEqual(self.same(code.lower()), (code, None))
        self.assertEqual(self.same('SALB33HS-25-T17-A74-B62-M8-D8F-MA8-DA8F'), (EXAMPLES[0], None))

    def test_the_example_of_page_1898_is_refused_with_its_reason(self):
        self.assertIn('would lie under the upright leg', self.same('SALB44VS25-T17-A80-B65-M10-D8F-MA8-DA8F')[1])

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 20)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                theirs, ours = solidcraft(code), python(code)
                self.assertEqual(ours, (None, message))
                self.assertIn(theirs, [ours, (None, 'no template')])

    def test_the_ends_of_every_range(self):
        for family, (_, _, a, b, open_, least) in PRINTED.items():
            for hole in ('M8', 'N9'):
                low = least if least and hole == 'N9' else b[0]
                for t, h, l, ok in ((10, a[0], low, True), (20, a[1], b[1], True), (9, a[0], low, False), (21, a[0], low, False), (10, a[0] - 1, low, False),
                                    (10, a[1] + 1, low, False), (10, a[0], low - 1, False), (10, a[0], b[1] + 1, False), (10, a[0], open_ or 1, False)):
                    code = f'ALB{family}20-T{t}-A{h}-B{l}-{hole}-D6H-NA9-DA6F'
                    self.assertEqual(self.same(code)[0], code if ok else None, code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1895)
        for _ in range(700):
            code = rng.choice(VALID)
            for _ in range(rng.choice([1, 1, 2])):
                at = rng.randrange(len(code))
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice('-0159ABDFHMNST. ') + code[at:],
                                   code[:at] + rng.choice('-0159ABDFHMNST') + code[at + 1:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for reader in READERS.values():
            for code in VALID:
                if reply := reader.parse(code):
                    again = reader.call('fields', reply[0]['configuration'], reply[0]['parameters'])
                    self.assertEqual(again['part_type'] + again['rest'], code)


class Recipe(unittest.TestCase):
    def test_every_sample_code_passes_its_check(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failed(code, built(code).replies()), set())

    def test_every_thread_finds_its_wall_when_the_recipe_is_built(self):
        """At its own step the hole exists with the tap drill of that size, nothing hides it, and `from` lies beyond the open end."""
        for design in READERS:
            steps = commands(design)
            for i, values, suppressed in history(steps):
                if steps[i]['command'] != 'solid.thread':
                    continue
                p = steps[i]['params']
                with self.subTest(design=design, thread=p['name']):
                    solid = Solid(steps[:i], numbers(values, steps), suppressed)
                    bore = solid.bore_at(p['faces'][0]['point'])
                    self.assertAlmostEqual(2 * solid.bores[bore][3], cat.SELECTION[p['designation']]['diameter'])
                    self.assertTrue(all(isinstance(v, (int, float)) for v in p['from'] + p['faces'][0]['point']))
                    k = 'XYZ'.index(solid.bores[bore][0])
                    (low, high), stops = solid.wall(bore)
                    self.assertTrue(p['from'][k] < low - 100 if not stops[0] else p['from'][k] > high + 100)
                    self.assertEqual(steps[i + 1], {'command': 'timeline.suppress', 'params': {'feature': p['name'], 'suppressed': True}})

    def test_the_recipe_ends_on_a_row(self):
        for design in READERS:
            steps = commands(design)
            self.assertEqual(steps[-1]['command'], 'config.activate')
            self.assertIn(steps[-1]['params']['row'], [s['params']['name'] for s in steps if s['command'] == 'config.row'])
            self.assertLessEqual(sum(s['command'] == 'parameters.add' for s in steps), 64)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in READERS:
            written = GEN.module('tables').tables(design)
            folder = GEN.dir / 'parametric' / design / 'tables'
            self.assertEqual(set(written), {p.name for p in folder.glob('*.csv')})
            for name, rows in written.items():
                with (folder / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipes_and_readers_are_sound(self):
        for design in READERS:
            package = GEN.dir / 'parametric' / design
            self.assertEqual(recipe_static.check(package), [])
            self.assertNotIn('g', [s['params']['name'] for s in commands(design) if s['command'] == 'parameters.add'])
            text = (package / 'generator.rhai').read_text()
            self.assertEqual(rhai_static.check(text), [])
            for name, depth, limit in rhai_static.nesting(text):
                self.assertLessEqual(depth, limit, name)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in VALID:
            self.assertEqual(registry.find(code).id, ID)


if __name__ == '__main__':
    unittest.main()
