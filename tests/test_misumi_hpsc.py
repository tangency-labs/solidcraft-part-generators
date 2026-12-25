"""MISUMI HPSC photo sensor cams: the printed values, the check, the recipe rows and the two code readers."""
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

ID = 'misumi.hpsc.sensor-cam'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
VALID = [line.code for line in GEN.codes() if line.valid]


DESIGN = 'hpsc-sensor-cam'

# 2019 US p.2168, typed from the page: D -> A, B, C, S, the P with M3, the P with M4.
PRINTED = {28: (5.5, 14, 6.5, 1.5, '5 6 8', ''), 32: (5.5, 14, 8.5, 1.5, '3 4 5 6 6.35 8', ''), 40: (5.5, 20, 8.5, 2, '3 4 5 6 6.35 8', '9.5 10 12'),
           45: (7.5, 25, 8.5, 2.5, '5 6 8', '10 12 15'), 50: (7.5, 25, 8.5, 2.5, '4 5 6 6.35 8', '9.5 10 12 15'), 60: (7.5, 30, 8.5, 2.5, '', '6 6.35 8 9.5 10 12 15')}
WORDS = {'__builtins__': {}, 'sqrt': math.sqrt, 'sin': lambda a: math.sin(math.radians(a)), 'cos': lambda a: math.cos(math.radians(a))}


def number(value, names):
    if not isinstance(value, str):
        return float(value)
    return float(eval(value.removesuffix(' deg'), WORDS, names))


def commands(design=DESIGN):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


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


def state(code):
    """(parameter values, suppressed features) of the inserted part: the recipe, then its configuration row, then what the reader sends."""
    reply, steps = READERS[DESIGN].parse(code)[0], commands()
    *_, (_, values, suppressed) = history(steps)
    row = next(s['params']['values'] for s in steps if s['command'] == 'config.row' and s['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')})
    suppressed = {f for f in suppressed if f'suppress:{f}' not in row} | {k.removeprefix('suppress:') for k, v in row.items() if k.startswith('suppress:') and v}
    names = numbers(values, steps) | {k: float(v) for k, v in reply['parameters'].items() if not isinstance(v, str)}
    return names, suppressed


def solid(steps, names, suppressed):
    """({feature: its numbers}, [threads]) of the features that are on."""
    at, found, threads, points = (lambda v: number(v, names)), {}, [], []
    for step in steps:
        p = step['params']
        if step['command'] == 'sketch.create':
            points = []
        elif step['command'] in ('sketch.line', 'sketch.arc.three_point'):
            points += [[at(v) for v in q] for q in p.get('points', []) + [p.get('through'), p.get('end')] if isinstance(q, list)]
        elif p.get('name') in suppressed:
            continue
        elif step['command'] == 'solid.cylinder':
            found[p['name']] = {'base': [at(v) for v in p['base']], 'height': at(p['height']), 'radius': at(p['diameter']) / 2, 'axis': 'XYZ'.index(p['axis'])}
        elif step['command'] == 'solid.box':
            found[p['name']] = {'corner': [at(v) for v in p['corner']], 'size': [at(p[k]) for k in ('length', 'width', 'height')]}
        elif step['command'] == 'solid.extrude':
            found[p['name']] = {'points': points, 'distance': at(p['distance'])}
        elif step['command'] == 'solid.thread':
            threads.append(p | {'length': at(p['length'])})
    return found, threads


def plane(normal, center):
    return {'surface_type': 'plane', 'plane_normal': [float(v) for v in normal], 'centroid': [float(v) for v in center]}


def tube(radius, axis, origin, center):
    return {'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'axis': [float(i == axis) for i in range(3)], 'origin': origin}, 'centroid': center}


def slit_faces(box, rim, x):
    (_, y, floor), (_, wide, _) = box['corner'], box['size']
    top = math.sqrt(rim ** 2 - y ** 2)
    area = sum(math.sqrt(rim ** 2 - (y + wide * (i + .5) / 2000) ** 2) - floor for i in range(2000)) * wide / 2000
    return [plane((0, 1, 0), (x, y, (top + floor) / 2)), plane((0, -1, 0), (x, y + wide, (top + floor) / 2)), plane((0, 0, 1), (x, y + wide / 2, floor))], area


def sector_faces(points, hub, rim, x):
    """Both walls of the sketched sector and its area; the side a wall looks to follows from the middle of the outer arc."""
    inner, outer, middle, last, *_ = points
    assert math.isclose(math.hypot(*inner), hub), 'the sector must end at the outside of the hub'
    out = []
    for y, z in (outer, last):
        u = (y / math.hypot(y, z), z / math.hypot(y, z))
        side = math.copysign(1, middle[0] * z - middle[1] * y)              # +1: the open side lies toward (z, -y)
        out.append(plane((0, side * u[1], -side * u[0]), (x, (hub + rim) / 2 * u[0], (hub + rim) / 2 * u[1])))
    half = math.degrees(math.atan2(-middle[0], middle[1])) % 360
    return out, 2 * half / 360 * math.pi * (rim ** 2 - hub ** 2)


def built(code, **changes):
    """What inspect.measure, model.faces and model.threads answer for the part SolidCraft should build; `changes` makes a wrong part."""
    names, suppressed = state(code)
    parts, threads = solid(commands(), names | changes, suppressed)
    disc, hub, bore = parts['Disc'], parts['Hub'], parts['ShaftBore']
    end, x = hub['base'][0] + hub['height'], disc['base'][0] + disc['height'] / 2
    wall = disc['base'][0] + disc['height']
    faces = [plane((-1, 0, 0), (0, 0, 0)), plane((1, 0, 0), (wall, 0, 0)), plane((1, 0, 0), (end, 0, 0)), tube(disc['radius'], 0, [0, 0, 0], [x, 0, 0]),
             tube(hub['radius'], 0, [0, 0, 0], [(wall + end) / 2, 0, 0]), tube(bore['radius'], 0, [-1, 0, 0], [end / 2, 0, 0])]
    volume = math.pi * (disc['radius'] ** 2 * disc['height'] + hub['radius'] ** 2 * (end - wall) - bore['radius'] ** 2 * end)
    if 'Slit' in parts:
        more, area = slit_faces(parts['Slit'], disc['radius'], x)
        faces, volume = faces + more, volume - area * disc['height']
    if 'Sector' in parts:
        more, area = sector_faces(parts['Sector']['points'], hub['radius'], disc['radius'], x)
        faces, volume = faces + more, volume - area * disc['height']
    for name in ('ScrewDown', 'ScrewSide'):
        hole = parts[name]
        k, r = hole['axis'], hole['radius']
        middle = [hole['base'][0], 0.0, 0.0]
        middle[k] = math.copysign((hub['radius'] + bore['radius']) / 2, hole['base'][k] + hole['height'] / 2)
        faces.append(tube(r, k, hole['base'], middle))
        steps = [r * (2 * (i + .5) / 4000 - 1) for i in range(4000)]
        volume -= sum(2 * math.sqrt(r * r - y * y) * (math.sqrt(hub['radius'] ** 2 - y * y) - math.sqrt(bore['radius'] ** 2 - y * y)) for y in steps) * 2 * r / 4000
    seen = []
    for p in threads:
        k = max((1, 2), key=lambda i: abs(p['from'][i]))
        sign = math.copysign(1, p['from'][k])
        seen.append({'designation': p['designation'], 'axis_point': [parts['ScrewDown']['base'][0], 0.0, 0.0], 'axis': [sign * (i == k) for i in range(3)],
                     'start': hub['radius'], 'end': hub['radius'] - p['length']})
    return [{'name': 'Main', 'closed': True, 'volume_mm3': volume}], faces, seen


def results(code, replies=None):
    return {r[1]: r[0] for r in checker.evaluate(GEN.parse(code), *(replies or built(code))).rows}


def failed(code, replies):
    return {name for name, ok in results(code, replies).items() if not ok}


def mirrored(replies, k):
    turn = lambda p: [-v if i == k else v for i, v in enumerate(p)]
    bodies, faces, threads = copy.deepcopy(replies)
    for face in faces:
        face['centroid'] = turn(face['centroid'])
        if 'cylinder' in face:
            face['cylinder'].update(origin=turn(face['cylinder']['origin']), axis=turn(face['cylinder']['axis']))
        else:
            face['plane_normal'] = turn(face['plane_normal'])
    return bodies, faces, [t | {'axis_point': turn(t['axis_point']), 'axis': turn(t['axis'])} for t in threads]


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
    def test_every_size_and_bore(self):
        self.assertEqual({k: (r['A'], r['B'], r['C'], r['S'], r['t']) for k, r in cat.SIZES.items()}, {str(d): (*row[:4], 1.5) for d, row in PRINTED.items()})
        wanted = {f'{d}-{p}': m for d, row in PRINTED.items() for m, items in (('M3', row[4]), ('M4', row[5])) for p in items.split()}
        self.assertEqual({k: r['M'] for k, r in cat.BORES.items()}, wanted)
        self.assertEqual(len(wanted), 40)
        self.assertEqual(cat.LIMITS, {'bore_low': .01, 'bore_high': .06, 'angle_min': 10, 'angle_max': 350})

    def test_every_pair_is_built_in_every_form(self):
        built_ = {(GEN.parse(code).form, '-'.join(code.lstrip('HPSCWNZ').split('-')[:2])) for code in VALID}
        self.assertEqual(built_, {(form, pair) for form in ('solid', 'slit', 'sector') for pair in cat.BORES})

    def test_the_slit_stays_outside_the_hub(self):
        for d, row in cat.SIZES.items():
            self.assertGreater(int(d) / 2 - row['C'], row['B'] / 2, d)


class Shape(unittest.TestCase):
    CODES = ('HPSC40-10', 'HPSCN32-3', 'HPSCZ50-9.5-180', 'HPSCWZ60-6-31')

    def test_every_sample_code_passes_its_check(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failed(code, built(code)), set())

    def test_every_kind_of_angle(self):
        for z in (10, 89, 90, 91, 179, 180, 181, 270, 271, 350):
            code = f'HPSCZ40-6-{z}'
            self.assertEqual(failed(code, built(code)), set(), code)
            self.assertIn('Z, angle of the open sector in degrees', failed(code, built(code, sector_z=z + 1)), code)

    def test_a_wrong_dimension_fails(self):
        for change, row in (({'disc_d': 41}, 'D, outside of the disc'), ({'disc_t': 2}, 't, thickness of the disc'), ({'hub_d': 21}, 'B, outside of the hub'),
                            ({'hub_a': 6}, 'A, disc to the end of the hub'), ({'bore_d': 10.1}, 'P, shaft bore'), ({'slit_w': 2.1}, 'S, width of the slit'),
                            ({'slit_c': 8}, 'C, rim to the floor of the slit')):
            with self.subTest(change=change):
                self.assertIn(row, failed('HPSC40-10', built('HPSC40-10', **change)))

    def test_swapped_letters_fail(self):
        for change, rows in (({'slit_w': 8.5, 'slit_c': 2}, ('S, width of the slit', 'C, rim to the floor of the slit')),
                             ({'disc_t': 5.5, 'hub_a': 1.5}, ('t, thickness of the disc', 'A, disc to the end of the hub'))):
            wrong = failed('HPSC40-6', built('HPSC40-6', **change))
            for row in rows:
                self.assertIn(row, wrong)

    def test_the_mirror_image_fails(self):
        for code in self.CODES:
            for k in range(3):
                self.assertTrue(failed(code, mirrored(built(code), k)), (code, k))

    def test_one_form_is_not_another(self):
        for code, other in (('HPSC40-10', 'HPSCN40-10'), ('HPSCN40-10', 'HPSC40-10'), ('HPSCZ40-10-90', 'HPSC40-10'), ('HPSCZ40-10-90', 'HPSCZ40-10-270')):
            self.assertTrue(failed(code, built(other)), (code, other))

    def test_a_missing_or_wrong_thread_fails(self):
        bodies, faces, threads = built('HPSC40-10')
        self.assertIn('2-M, threads', failed('HPSC40-10', (bodies, faces, threads[:1])))
        self.assertIn('thread toward -Z', failed('HPSC40-10', (bodies, faces, [t | {'designation': 'M3'} for t in threads])))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_example_and_spellings(self):
        self.assertEqual(self.same('HPSCZ50-9.5-180'), ('HPSCZ50-9.5-180', None))
        for code in ('hpsc40-6.35', 'HPSC-40-6.35', 'HPSC 40-6.35'):
            self.assertEqual(self.same(code), ('HPSC40-6.35', None))

    def test_the_printed_alteration_is_refused_with_its_reason(self):
        self.assertIn('alterations SC', self.same('HPSC40-PC11-SC1.8')[1])

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 20)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_type_with_every_size(self):
        for typ, kind in cat.TYPES.items():
            for d in range(26, 63):
                for p in ('3', '4', '5', '6', '6.35', '7', '8', '9.5', '10', '12', '15'):
                    code = f'{typ}{d}-{p}' + ('-45' if kind['form'] == 'sector' else '')
                    self.assertEqual(python(code)[0], code if f'{d}-{p}' in cat.BORES else None)
            for d in PRINTED:
                for p in ('3', '6.35', '7', '15'):
                    self.same(f'{typ}{d}-{p}')

    def test_the_ends_of_the_angle(self):
        for z in (0, 1, 9, 10, 11, 349, 350, 351, 360, 1000):
            code = f'HPSCWZ45-12-{z}'
            self.assertEqual(self.same(code)[0], code if 10 <= z <= 350 else None)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2168)
        for _ in range(700):
            code = rng.choice(VALID)
            for _ in range(rng.choice([1, 1, 2])):
                at = rng.randrange(len(code))
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice('-01359CHNOPSWZ. ') + code[at:],
                                   code[:at] + rng.choice('-01359CHNOPSWZ.') + code[at + 1:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in VALID:
            reply = READERS[DESIGN].parse(code)[0]
            again = READERS[DESIGN].call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['part_type'] + again['rest'], code)


class Recipe(unittest.TestCase):
    def test_every_thread_finds_its_wall_when_the_recipe_is_built(self):
        """At its own step the hole exists with the tap drill of that size, the point lies on its wall inside the hub, and `from` is beyond the hub."""
        steps, seen = commands(), 0
        for i, values, suppressed in history(steps):
            if steps[i]['command'] != 'solid.thread':
                continue
            seen += 1
            p, parts = steps[i]['params'], solid(steps[:i], numbers(values, steps), suppressed)[0]
            with self.subTest(thread=p['name']):
                point, start = p['faces'][0]['point'], p['from']
                self.assertTrue(all(isinstance(v, (int, float)) for v in point + start))
                k = max((1, 2), key=lambda j: abs(start[j]))
                hole = parts['ScrewDown' if k == 2 else 'ScrewSide']
                self.assertAlmostEqual(2 * hole['radius'], cat.THREADS[p['designation']]['pilot'])
                self.assertAlmostEqual(math.hypot(point[0] - hole['base'][0], point[3 - k]), hole['radius'])
                self.assertAlmostEqual(start[0], hole['base'][0])
                self.assertTrue(parts['ShaftBore']['radius'] < abs(point[k]) < parts['Hub']['radius'])
                self.assertGreater(point[k] * start[k], 0)
                self.assertGreater(abs(start[k]), 100)
        self.assertEqual(seen, 4)

    def test_the_recipe_ends_on_a_row(self):
        steps = commands()
        names = [s['params']['name'] for s in steps if s['command'] == 'config.row']
        self.assertEqual((steps[-1]['command'], len(names)), ('config.activate', 120))
        self.assertIn(steps[-1]['params']['row'], names)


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
