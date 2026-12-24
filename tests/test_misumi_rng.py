"""MISUMI return guides: the printed values, the two code readers and the check on what the recipe draws."""
import csv
import json
import math
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.rng.return-guide'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/rng-guide'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['rng-guide']
RECIPE = json.loads((PKG / 'rng-guide.recipe.json').read_text())['commands']
ROWS = {c['params']['name']: {k.removeprefix('param:'): v for k, v in c['params']['values'].items()} for c in RECIPE if c['command'] == 'config.row'}
CODES = [c.code for c in GEN.codes() if c.valid]


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        return None, message
    return READER.parse(code)[0]['properties']['part_number'], None


def value(expression, names):
    if not isinstance(expression, str):
        return float(expression)
    return float(eval(expression.replace(' mm', '').replace(' deg', '*pi/180'), {'__builtins__': {}, 'sqrt': math.sqrt, 'sin': math.sin, 'cos': math.cos, 'tan': math.tan, 'pi': math.pi}, names))


def parameters(code):
    """The numbers SolidCraft has after the reader: the defaults, then the row, then the reader's own values, then the expressions."""
    reply = READER.parse(code)[0]
    raw = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    for source in (ROWS[reply['configuration']], reply['parameters']):
        raw.update({k: v for k, v in source.items() if k in raw})
    names = {}
    for name, expression in raw.items():
        names[name] = value(expression, names)
    return names


def holds(condition, names):
    if condition['type'] == 'not':
        return not holds(condition['condition'], names)
    if condition['type'] in ('all', 'any'):
        return {'all': all, 'any': any}[condition['type']](holds(c, names) for c in condition['conditions'])
    got, wanted = names[condition['parameter']], float(condition['expression'])
    return {'eq': got == wanted, 'ge': got >= wanted}[condition['operator']]


def suppressed(names):
    return {r['effect']['feature'] for c in RECIPE if c['command'] == 'config.rule' for r in c['params']['rules']
            if r['effect']['value'] and holds(r['condition'], names)}


def circle(center, radius, axis):
    """A closed edge as SolidCraft gives it: start and end are one point, mid is opposite."""
    across = 1 if axis == 0 else 0
    start, mid = list(center), list(center)
    start[across] += radius
    mid[across] -= radius
    return {'start': start, 'mid': mid, 'end': list(start)}


def wall(center, radius, axis):
    return {'surface_type': 'cylinder', 'centroid': list(center),
            'cylinder': {'radius': radius, 'origin': list(center), 'axis': [float(i == axis) for i in range(3)]}}


def flat(center, normal, area=1.0):
    return {'surface_type': 'plane', 'centroid': list(center), 'plane_normal': [float(v) for v in normal], 'area': area}


# 2019 US p.1522, typed from the page a second time: A, B, C, D, E, M, r, R, F, G.
PRINTED = {'3': '34 9 22 6 31 6 54 60 25 3', '4': '50 12 30 8 30 8 52 60 25 3', '5': '44 14 20 10 52 8 54 64 25 3'}
NAMES = 'wide_a groove_b pitch_c down_e screw_m inner_r outer_r tap_f back_g'.split()


def offered():
    return ['RNG' + size for size in PRINTED]


def height(n):
    return value(next(c['params']['expression'] for c in RECIPE if c['params'].get('name') == 'hole_z'), n)


def built(code, **change):
    '''What SolidCraft would measure on the features of the recipe with the reader's values, as far as the check reads it.'''
    n = parameters(code)
    n.update(change)
    if 'hole_z' not in change:
        n['hole_z'] = height(n)
    off = suppressed(n)
    faces, edges, threads, pilots, rims = [], [], [], {}, []
    boxes = {c['params']['name']: c['params'] for c in RECIPE if c['command'] == 'solid.box'}
    back = value(boxes['Back']['corner'][0], n) + value(boxes['Back']['length'], n)
    bottom = value(boxes['Bottom']['corner'][2], n) + value(boxes['Bottom']['height'], n)
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.cylinder'):
        base, radius, long = [value(v, n) for v in p['base']], value(p['diameter'], n) / 2, value(p['height'], n)
        if p['axis'] == 'Y':
            low, high = base[1], base[1] + long
            if p['operation'] == 'join':
                rims.append((low, high))
                x, z = base[0] + math.sqrt(radius ** 2 - (bottom - base[2]) ** 2), base[2] + math.sqrt(radius ** 2 - (back - base[0]) ** 2)
            face = wall(base, radius, 1)
            face['centroid'] = [base[0] + radius / 2, (low + high) / 2, base[2] + radius / 2]
            faces.append(face)
            continue
        assert base[0] < back                                                   # the hole is open at the back
        pilots[p['name']] = base
        faces.append(wall(base, radius, 0))
        edges += [circle((at, base[1], base[2]), radius, 0) for at in (back, base[0] + long)]
    for low, high in rims:
        faces += [flat((x / 2, low, z / 2), (0, -1, 0)), flat((x / 2, high, z / 2), (0, 1, 0))]
    faces += [flat((back, 0, z / 2), (-1, 0, 0)), flat((x / 2, 0, bottom), (0, 0, -1))]
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.thread' and c['params']['name'] not in off):
        _, y, at = pilots[p['name'].split('M')[0] + 'Pilot']
        threads.append({'designation': p['designation'], 'axis': [1.0, 0.0, 0.0], 'axis_point': [back, y, at], 'start': 0.0, 'end': value(p['length'], n)})
    box = {'min': [back, min(r[0] for r in rims), bottom], 'max': [x, max(r[1] for r in rims), z]}
    return {'bodies': [{'closed': True, 'bbox': box}]}, faces, edges, threads


def failed(code, reply=None, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *(reply or built(code))).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_table_cell(self):
        self.assertEqual({k: ' '.join(r[c] for c in 'A B C D E M r R F G'.split()) for k, r in cat.SIZES.items()}, PRINTED)

    def test_the_groove_depth_is_the_difference_of_the_radii(self):
        for key, r in cat.SIZES.items():
            self.assertEqual(float(r['D']), float(r['R']) - float(r['r']), key)

    def test_recipe_rows(self):
        for key, row in ROWS.items():
            cells = PRINTED[key].split()
            del cells[3]                                                        # D follows from R and r
            self.assertEqual({k: v for k, v in row.items() if k != 'pilot'}, dict(zip(NAMES, cells)))
            self.assertEqual(float(row['pilot']), cat.TAP[row['screw_m']])
        self.assertEqual(list(ROWS), list(PRINTED))

    def test_the_bracket_set_is_refused_with_the_guide_alone(self):
        for code in CODES:
            for read in (python, solidcraft):
                self.assertEqual(read(code + '-SET'), (None, f'{code}-SET: the bracket set is not modeled; the guide alone is {code} (2019 US catalog p.1522)'))


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), [], code)

    def test_every_wrong_value_fails(self):
        for code in CODES:
            n = parameters(code)
            for name in [x for x in NAMES if x != 'screw_m'] + ['hole_z']:
                for by in (-.1, .1):
                    self.assertNotEqual(failed(code, built(code, **{name: n[name] + by})), [], (code, name, by))
            self.assertNotEqual(failed(code, built(code, screw_m=14 - n['screw_m'])), [], code)

    def test_swapped_letters_fail(self):
        letters = 'A B C D E r R F G'.split()
        for i, a in enumerate(letters):
            for b in letters[i + 1:]:
                wrong, part = GEN.parse('RNG4'), GEN.parse('RNG4')
                if getattr(part, a) == getattr(part, b):                        # C and E are both 30 on RNG4
                    wrong, part = GEN.parse('RNG3'), GEN.parse('RNG3')
                setattr(wrong, a, getattr(part, b))
                setattr(wrong, b, getattr(part, a))
                wrong.height = math.sqrt(abs(wrong.R ** 2 - wrong.G ** 2)) - wrong.G
                self.assertNotEqual(failed(part.code, part=wrong), [], (a, b))

    def test_the_threads_belong_in_the_back_and_not_in_the_bottom(self):
        def swap(point):
            point[0], point[2] = point[2], point[0]
        for code in CODES:
            measurement, faces, edges, threads = built(code)
            for face in faces:
                swap(face['centroid'])
                for vector in filter(None, (face.get('plane_normal'), *(face.get('cylinder', {}).get(k) for k in ('axis', 'origin')))):
                    swap(vector)
            for edge in edges:
                edge.update({k: [edge[k][2], edge[k][1], edge[k][0]] for k in ('start', 'mid', 'end')})
            for thread in threads:
                swap(thread['axis'])
                swap(thread['axis_point'])
            wrong = failed(code, (measurement, faces, edges, threads))
            self.assertEqual(len([w for w in wrong if w.endswith(': M')]), 2, code)

    def test_the_mirror_image_fails(self):
        for code in CODES:
            measurement, faces, edges, threads = built(code)
            box = measurement['bodies'][0]['bbox']
            box['min'][2], box['max'][2] = -box['max'][2], -box['min'][2]
            self.assertIn('flat bottom at z = 0', failed(code, (measurement, faces, edges, threads)))


class Threads(unittest.TestCase):
    def test_each_thread_is_added_on_a_row_of_its_own_size(self):
        names, seen = {}, []
        for command in RECIPE:
            kind, p = command['command'], command['params']
            if kind == 'parameters.add' and p['unit'] != 'text' and p['name'] != 'hole_z':
                names[p['name']] = float(p['expression'])
            elif kind == 'parameters.change':
                self.assertIn(p['changes'], list(ROWS.values()))
                names.update({k: float(v) for k, v in p['changes'].items()})
            elif kind == 'solid.thread':
                side = -1 if p['name'].startswith('Left') else 1
                (x, y, z), far = p['faces'][0]['point'], p['from']
                self.assertTrue(0 < x < names['tap_f'])
                self.assertAlmostEqual(y, side * (names['pitch_c'] + names['pilot']) / 2, 3)
                self.assertAlmostEqual(z, height(names), 3)
                self.assertEqual(far, [-1000, side * names['pitch_c'] / 2, z])
                self.assertEqual(p['designation'], f"M{names['screw_m']:g}")
                seen.append(p['name'])
        self.assertEqual(sorted(seen), ['LeftM6', 'LeftM8', 'RightM6', 'RightM8'])
        self.assertEqual({k: float(v) for k, v in ROWS['4'].items()}, names)


class Readers(unittest.TestCase):
    def refused(self, code, message):
        self.assertEqual(python(code), (None, message))
        self.assertEqual(solidcraft(code), (None, message))

    def test_offered_codes(self):
        for code in CODES + list(offered()):
            self.assertEqual(python(code), (code, None))
            self.assertEqual(solidcraft(code), (code, None))

    def test_the_sample_codes_build_every_row(self):
        self.assertLess(len(CODES), 150)
        self.assertEqual({READER.parse(c)[0]['configuration'] for c in CODES}, set(ROWS))
        self.assertEqual({GEN.parse(c).type for c in CODES}, set(cat.TYPES))

    def test_refusals_of_codes_txt(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 8)
        for line in lines:
            code, reason = line[1:].split('  # ')
            with self.subTest(code=code):
                self.refused(code, reason)

    def test_small_letters_and_one_separator_after_the_type(self):
        code = CODES[0]
        typ = GEN.parse(code).type
        for loose in (code.lower(), f'{typ} {code[len(typ):]}', f'{typ}-{code[len(typ):]}'):
            self.assertEqual((python(loose), solidcraft(loose)), ((code, None),) * 2)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1522)
        letters = sorted(set(''.join(CODES))) + [' ', '.', '/']
        for _ in range(800):
            code = rng.choice(CODES)
            for _ in range(rng.randint(1, 2)):
                at = rng.randrange(len(code) + 1)
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice(letters) + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in CODES:
            reply = READER.parse(code)[0]
            again = READER.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['part_type'] + again['code'], code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in CODES:
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('rng-guide').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), [[str(v) for v in row] for row in rows], name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        names = [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add']
        self.assertLess(len(names), 64)
        self.assertNotIn('g', names)
        self.assertNotIn('Body', [c['params'].get('body_name') for c in RECIPE])


if __name__ == '__main__':
    unittest.main()
