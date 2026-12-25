"""MISUMI ANR NC blocks: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.anr.nc-block'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
VALID = [line.code for line in GEN.codes() if line.valid]


# 2019 US pp.1927-1930, typed from the page: (page, side holes, holes, thickness, dowel) -> numbers of A 80 and of A 120, M before N, 4140 before 304.
PRINTED = {('1927', False, 3, 25, '8F7'): ('130 131 132 133', '134 135 136 137'), ('1927', False, 3, 20, '8F7'): ('600 601 602 603', '604 605 606 607'),
           ('1928', True, 3, 25, '8F7'): ('230 231', '232 233'), ('1928', True, 3, 20, '8F7'): ('320 321', '322 323'),
           ('1929', False, 4, 25, '8F7'): ('140 141 142 143', '144 145 146 147'), ('1929', False, 4, 20, '6F7'): ('440 441 442 443', '444 445 446 447'),
           ('1929', False, 4, 20, '8F7'): ('301 302 303 304', '305 306 307 308'), ('1930', True, 4, 25, '8F7'): ('240 241', '242 243'),
           ('1930', True, 4, 20, '6F7'): ('540 541', '542 543'), ('1930', True, 4, 20, '8F7'): ('311 312', '313 314')}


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
    def test_every_number_of_the_tables(self):
        wanted = {}
        for (page, side, holes, size, dowel), columns in PRINTED.items():
            for a, column in zip((80, 120), columns):
                for i, spec in enumerate(column.split()):
                    chosen = (('M10', 'N11') if size == 25 else ('M8', 'N9'))[i // 2]
                    wanted[f'ANR-{spec}'] = (page, 'side' if side else 'through', holes, size, a, chosen, dowel, ('4140', '304')[i % 2])
        self.assertEqual({k: (r['page'], r['form'], r['holes'], r['series'], r['A'], r['selection'], r['dowel'], r['material'])
                          for k, r in cat.SPECS.items()}, wanted)
        self.assertEqual(len(wanted), 60)
        self.assertEqual(sorted(VALID), sorted(wanted))

    def test_holes_and_places(self):
        self.assertEqual(cat.DRAWING, {'long': 100.0, 'edge': 9.0, 'selection_1': 15.0, 'dowel_2': 30.0, 'selection_2': 45.0})
        self.assertEqual({k: (r['edge_x'], r['thickness'], r['side_depth']) for k, r in cat.SERIES.items()}, {'25': (12.5, 25, 25), '20': (10, 20, 20)})
        self.assertEqual({k: (r['nominal'], r['lower'], r['upper']) for k, r in cat.DOWELS.items()}, {'8F7': (8, .013, .028), '6F7': (6, .01, .022)})
        self.assertEqual({k: (r['kind'], r['diameter']) for k, r in cat.SELECTION.items()},
                         {'M10': ('tapped', 8.5), 'M8': ('tapped', 6.8), 'N11': ('through', 11), 'N9': ('through', 9)})


class Shape(unittest.TestCase):
    def test_a_wrong_dimension_fails(self):
        for code, change, row in (('ANR-140', {'height_a': 81}, 'A, bottom edge to top edge'), ('ANR-140', {'left_x': 88}, '100.0, the long side'),
                                  ('ANR-140', {'depth_y': 24}, '25.0 or 20.0, the thickness'), ('ANR-140', {'sel_1': 16}, 'selection hole at 15.00: Z of its axis'),
                                  ('ANR-140', {'dowel_2': 29}, 'dowel hole at 30.000: Z of its axis'), ('ANR-140', {'dowel_d': 8}, 'first dowel hole: diameter'),
                                  ('ANR-240', {'sel_2': 44}, 'selection hole at 45.00: Z of its axis'), ('ANR-240', {'depth_y': 99}, '100.0, the long side'),
                                  ('ANR-240', {'bore_y': 24}, 'first dowel hole: ends of the bore, Y'), ('ANR-240', {'bore_y': 101}, 'selection hole at 15.00: thread ends, Y'),
                                  ('ANR-142', {'sel_d': 9}, 'selection hole at 15.00: diameter')):
            with self.subTest(code=code, change=change):
                self.assertIn(row, failed(code, built(code, **change).replies()))

    def test_the_hole_line_belongs_near_the_right_edge(self):
        wrong = failed('ANR-140', built('ANR-140', left_x=12.5, right_x=87.5).replies())
        self.assertIn('flat faces that look to -X, X', wrong)
        self.assertIn('flat faces that look to +X, X', wrong)

    def test_swapped_letters_fail(self):
        turned = moved(built('ANR-140').replies(), lambda p: [p[2], p[1], p[0]])                 # A where the 100.0 side belongs
        self.assertIn('A, bottom edge to top edge', failed('ANR-140', turned))
        self.assertIn('first dowel hole: diameter', failed('ANR-142', built('ANR-142', sel_d=8.0205, dowel_d=11).replies()))

    def test_the_mirror_image_fails(self):
        for code in ('ANR-130', 'ANR-140'):
            for k in (0, 2):
                self.assertTrue(failed(code, mirrored(built(code).replies(), k)), (code, k))
        for code in ('ANR-230', 'ANR-240'):
            for k in (1, 2):
                self.assertTrue(failed(code, mirrored(built(code).replies(), k)), (code, k))

    def test_a_through_block_is_no_side_hole_block(self):
        self.assertTrue(failed('ANR-240', built('ANR-140').replies()))
        self.assertTrue(failed('ANR-140', built('ANR-240').replies()))

    def test_a_missing_or_wrong_thread_fails(self):
        bodies, faces, edges, threads = built('ANR-240').replies()
        self.assertIn('threads', failed('ANR-240', (bodies, faces, edges, threads[:1])))
        threads[0]['designation'] = 'M8'
        self.assertIn('selection hole at 15.00: thread', failed('ANR-240', (bodies, faces, edges, threads)))

    def test_the_tap_drill_is_never_a_pass(self):
        self.assertEqual(results('ANR-240')['selection hole at 15.00: tap drill'], checker.GAP)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_spellings(self):
        for code in ('ANR-140', 'anr-140', 'ANR140', 'ANR 140', 'ANR-140'):
            self.assertEqual(self.same(code), ('ANR-140', None))

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 6)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_number_up_to_999(self):
        for n in range(1000):
            code = f'ANR-{n:03}'
            self.assertEqual(self.same(code)[0], code if code in cat.SPECS else None)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1927)
        for _ in range(600):
            code = rng.choice(['ANR', 'ANR', 'anr', 'ANI', 'AR']) + rng.choice(['-', '-', '', ' ', '--', '.']) + rng.choice(VALID)[4:]
            at = rng.randrange(len(code))
            code = rng.choice([code, code[:at] + code[at + 1:], code[:at] + rng.choice('-0O8MA.') + code[at:], code + rng.choice('-M0H')])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        reader = READERS['anr-nc-block']
        for code in VALID:
            reply = reader.parse(code)[0]
            again = reader.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['part_type'] + '-' + again['spec'], code)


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
