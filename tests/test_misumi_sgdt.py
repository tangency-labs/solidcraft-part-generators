"""MISUMI steel chain guides: the printed values, the two code readers and the check on what the recipe draws."""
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

ID = 'misumi.sgdt.steel-chain-guide'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/sgdt-guide'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['sgdt-guide']
RECIPE = json.loads((PKG / 'sgdt-guide.recipe.json').read_text())['commands']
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
    return float(eval(expression.replace(' mm', '').replace(' deg', '*pi/180'), {'__builtins__': {}, 'sqrt': math.sqrt, 'tan': math.tan, 'pi': math.pi}, names))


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


# 2019 US p.1534, typed from the page a second time: A, H, d1, d2, Z1, M; then per L the number of holes, X and Y.
PRINTED = {'40': '6 13 4.5 8 4.5 4', '50': '9 16 5.5 9.5 5.5 5', '60': '12 22 6.5 11 6.5 6'}
HOLES = {'300': '2 100 100', '500': '3 150 100', '1000': '5 200 150'}
PILOT = {'4': 3.3, '5': 4.2, '6': 5}


def offered():
    return [f'SGDT{no}{kind}-{length}' for no in PRINTED for kind in ('N', 'ST', 'HT', 'Z') for length in HOLES]


def if_(test, yes, no):
    return yes if test else no


def number(expression, names):
    '''A recipe expression with SolidCraft's if(ge(a, b), c, d) in it.'''
    if isinstance(expression, str) and expression.startswith('if(ge('):
        return float(eval('if_(ge' + expression[len('if(ge'):].replace(' mm', ''), {'__builtins__': {}, 'if_': if_, 'ge': lambda a, b: a >= b}, names))
    return value(expression, names)


def built(code, **change):
    '''What SolidCraft would measure on the features of the recipe with the reader's values, as far as the check reads it.'''
    n = parameters(code)
    n.update(change)
    for name in ('drop_z', 'tap_dep'):
        if name not in change:
            n[name] = value(next(c['params']['expression'] for c in RECIPE if c['params'].get('name') == name), n)
    off = suppressed(n)
    points = [[value(v, n) for v in p] for p in next(c['params']['points'] for c in RECIPE if c['command'] == 'sketch.line')]
    faces, edges, threads = [], [], []
    for (x0, z0), (x1, z1) in zip(points, points[1:] + points[:1]):             # counterclockwise: the outside is on the right
        run = math.hypot(x1 - x0, z1 - z0)
        faces.append(flat(((x0 + x1) / 2, 0, (z0 + z1) / 2), ((z1 - z0) / run, 0, -(x1 - x0) / run)))
    pattern = next(c['params'] for c in RECIPE if c['command'] == 'solid.pattern.rectangular')
    bored = {}
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.cylinder' and c['params']['name'] not in off):
        axis = 'XYZ'.index(p['axis'])
        base = [value(v, n) for v in p['base']]
        low, high = base[axis], base[axis] + number(p['height'], n)
        body = (-n['bar_a'] / 2, n['bar_a'] / 2) if axis == 1 else (0, n['bar_h'])
        assert low < body[0]                                                    # every hole is open at its mouth
        span = [body[0], min(high, body[1])]
        if p['name'] in pattern['features']:
            bored[p['name']] = (value(p['diameter'], n), base, span)
            continue
        faces.append(wall([base[0], 0, 0] if axis == 2 else [base[0], 0, base[2]], value(p['diameter'], n) / 2, axis))
        for at in span:
            center = list(base)
            center[axis] = at
            edges.append(circle(center, value(p['diameter'], n) / 2, axis))
    if bored:
        (through, base, ends), (wide, _, mouth) = bored['Through'], bored['Counterbore']
        for i in range(int(max(n['hole_n'], 2))):
            x = base[0] + i * n['pitch_y']
            for diameter, span in ((wide, mouth), (through, [mouth[1], ends[1]])):
                faces.append(wall([x, 0, base[2]], diameter / 2, 1))
                edges += [circle([x, y, base[2]], diameter / 2, 1) for y in span]
    for p in (c['params'] for c in RECIPE if c['command'] == 'solid.thread' and c['params']['name'] not in off):
        axis, hole = (1, 'SidePilot') if p['name'].startswith('Side') else (2, 'BackPilot')
        base = next([value(v, n) for v in c['params']['base']] for c in RECIPE if c['params'].get('name') == hole + p['name'][-1])
        base[axis] = -n['bar_a'] / 2 if axis == 1 else 0
        threads.append({'designation': p['designation'], 'axis': [float(i == axis) for i in range(3)], 'axis_point': base, 'start': 0.0, 'end': n['tap_dep']})
    xs, zs = [p[0] for p in points], [p[1] for p in points]
    box = {'min': [min(xs), -n['bar_a'] / 2, min(zs)], 'max': [max(xs), n['bar_a'] / 2, max(zs)]}
    return {'bodies': [{'closed': True, 'bbox': box}]}, faces, edges, threads


def failed(code, reply=None, part=None):
    return [r[1] for r in checker.evaluate(part or GEN.parse(code), *(reply or built(code))).rows if r[0] is False]


class Printed(unittest.TestCase):
    def test_every_table_cell(self):
        self.assertEqual({k: ' '.join(r[c] for c in ('A', 'H', 'd1', 'd2', 'Z1', 'M')) for k, r in cat.SIZES.items()}, PRINTED)
        self.assertEqual({k: ' '.join(r[c] for c in ('holes', 'X', 'Y')) for k, r in cat.LENGTHS.items()}, HOLES)
        self.assertEqual({k: float(r['pilot']) for k, r in cat.TAP.items()}, PILOT)
        self.assertEqual(cat.DRAWING, {'cut_length': 15, 'cut_angle': 30, 'thread_depth': 1.5, 'side_height': .5})

    def test_recipe_rows(self):
        names = ('bar_a', 'bar_h', 'hole_d', 'cb_d', 'cb_h', 'screw_m')
        self.assertEqual({no: {k: r[k] for k in names} for no, r in ROWS.items()}, {no: dict(zip(names, v.split())) for no, v in PRINTED.items()})
        self.assertEqual({r['screw_m']: float(r['pilot']) for r in ROWS.values()}, PILOT)

    def test_the_far_end_keeps_the_same_distance(self):
        for length, (count, first, pitch) in ((int(k), map(int, v.split())) for k, v in HOLES.items()):
            self.assertEqual(length, 2 * first + (count - 1) * pitch)

    def test_the_side_tapped_hole_goes_through_only_with_a_6(self):
        self.assertEqual([no for no in PRINTED if GEN.parse(f'SGDT{no}ST-300').depth >= GEN.parse(f'SGDT{no}ST-300').A], ['40'])


class Check(unittest.TestCase):
    def test_what_the_recipe_draws_passes(self):
        for code in CODES:
            self.assertEqual(failed(code), [], code)

    def test_every_wrong_value_fails(self):
        for code, names in (('SGDT50Z-500', 'bar_a bar_h bar_l cut_x drop_z first_x pitch_y hole_d cb_d cb_h'),
                            ('SGDT50ST-500', 'first_x pitch_y tap_dep'), ('SGDT50HT-500', 'first_x pitch_y tap_dep')):
            n = parameters(code)
            for name in names.split():
                for by in (-.1, .1):
                    self.assertNotEqual(failed(code, built(code, **{name: n[name] + by})), [], (code, name, by))
        self.assertIn('hole 1 at x = 150: thread', failed('SGDT50ST-500', built('SGDT50ST-500', screw_m=6)))

    def test_the_kinds_of_holes_are_told_apart(self):
        for kind in ('N', 'ST', 'HT', 'Z'):
            for other in ('N', 'ST', 'HT', 'Z'):
                self.assertEqual(failed(f'SGDT50{kind}-500', built(f'SGDT50{other}-500')) == [], kind == other, (kind, other))

    def test_swapped_letters_fail(self):
        for a, b in (('A', 'H'), ('d1', 'd2'), ('d1', 'Z1'), ('d2', 'Z1')):
            code = 'SGDT60Z-300'
            wrong, part = GEN.parse(code), GEN.parse(code)
            setattr(wrong, a, getattr(part, b))
            setattr(wrong, b, getattr(part, a))
            if getattr(part, a) != getattr(part, b):
                self.assertNotEqual(failed(code, part=wrong), [], (a, b))

    def test_mirror_images_fail(self):
        def mirrored(reply, axis, about):
            measurement, faces, edges, threads = json.loads(json.dumps(reply))
            for face in faces:
                face['centroid'][axis] = about - face['centroid'][axis]
                if 'plane_normal' in face:
                    face['plane_normal'][axis] *= -1
            for edge in edges:
                for key in ('start', 'mid', 'end'):
                    edge[key][axis] = about - edge[key][axis]
            for thread in threads:
                thread['axis_point'][axis] = about - thread['axis_point'][axis]
                thread['axis'][axis] *= -1
            return measurement, faces, edges, threads
        for code in ('SGDT50ST-500', 'SGDT60ST-300', 'SGDT40Z-300', 'SGDT60Z-1000'):
            self.assertNotEqual(failed(code, mirrored(built(code), 1, 0)), [], code)
        for code in ('SGDT50HT-500', 'SGDT40N-300'):
            self.assertNotEqual(failed(code, mirrored(built(code), 2, parameters(code)['bar_h'])), [], code)

    def test_unprinted_values_are_gaps(self):
        rows = checker.evaluate(GEN.parse('SGDT50HT-300'), *built('SGDT50HT-300')).rows
        gaps = [r[1] for r in rows if r[0] == 'GAP']
        self.assertEqual(gaps, ['hole 1 at x = 100: tap drill of M5', 'hole 2 at x = 200: tap drill of M5', 'back tapped holes in the middle of A'])


class Threads(unittest.TestCase):
    def test_each_thread_is_added_on_its_own_size_row(self):
        names, hidden, seen = {}, set(), []
        for command in RECIPE:
            kind, p = command['command'], command['params']
            if kind == 'parameters.add' and p['unit'] != 'text':
                names[p['name']] = value(p['expression'], names)
            elif kind == 'parameters.change':
                self.assertIn(p['changes'], list(ROWS.values()))
                names.update({k: float(v) for k, v in p['changes'].items()})
                names['tap_dep'] = 1.5 * names['screw_m']
            elif kind == 'timeline.suppress':
                hidden.add(p['feature'])
            elif kind == 'solid.thread':
                side = p['name'].startswith('Side')
                hole = ('SidePilot' if side else 'BackPilot') + p['name'][-1]
                self.assertNotIn(hole, hidden)
                self.assertTrue(side or all(f'SidePilot{i}' in hidden for i in range(1, 6)))
                axis, x = (1, 0) if side else (2, 0)
                point, far = p['faces'][0]['point'], p['from']
                self.assertTrue(all(isinstance(v, (int, float)) for v in point + far))
                place = names['first_x'] + (int(p['name'][-1]) - 1) * names['pitch_y']
                other = names['bar_h'] / 2 if side else 0
                self.assertEqual((far[x], far[3 - axis], far[axis]), (place, other, -1000))
                self.assertAlmostEqual(math.hypot(point[0] - place, point[3 - axis] - other), names['pilot'] / 2, 6)
                mouth = -names['bar_a'] / 2 if side else 0
                self.assertTrue(mouth < point[axis] < mouth + names['tap_dep'])
                self.assertEqual(p['designation'], f"M{names['screw_m']:g}")
                seen.append(p['name'])
        self.assertEqual(sorted(seen), sorted(f'{k}M{m}No{i}' for k in ('Side', 'Back') for m in (4, 5, 6) for i in range(1, 6)))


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
        rng = random.Random(1534)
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
        for name, rows in GEN.module('tables').tables('sgdt-guide').items():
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
