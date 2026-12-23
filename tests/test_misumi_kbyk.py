"""MISUMI post clamps: the printed values, the scaled values, the check on the recipe's own solids, and the two code readers.

`Solids` works out the faces of a design from the boxes and cylinders of its recipe by sampling: which parts of each wall have material on one
side only. SolidCraft did not make these replies; its own spec check runs on CI.
"""
import csv
import functools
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

ID = 'misumi.kbyk.post-clamp'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = ('kbyk-parallel-clamp', 'kbyk-square-clamp')
RECIPES = {d: json.loads((GEN.dir / f'parametric/{d}/{d}.recipe.json').read_text())['commands'] for d in DESIGNS}

# Typed from the pages a second time. p.2270: D -> D1 A B C S M P E F d1 H D2; p.2271: D -> A B C E F H S M d.
PARALLEL = {10: (9, 35, 19, 12, 10, 5, 20, 15, 7.5, 10, 18, 25), 12: (11, 36, 19, 12, 10, 5, 20, 16, 8.5, 10, 18, 25),
            15: (14, 45, 22, 16, 12, 5, 25, 20, 10.5, 12, 18, 25), 20: (19, 47, 25, 16, 12, 6, 25, 22, 13, 12, 18, 32),
            25: (23.5, 55, 32, 16, 16, 6, 30, 25, 15, 12, 18, 32)}
SQUARE = {10: (45, 16, 16, 15, 15, 9, None, 5, 5.5), 12: (49, 16, 16, 16, 17, 10, None, 5, 5.5), 15: (57, 22, 22, 18, 21, 12, 11, 5, 5.5),
          20: (69, 28, 28, 22, 25, 15, 14, 6, 6.6), 25: (83, 32, 32, 25, 33, 18, 16, 6, 6.6)}
LENGTHS = {10: (100, 150, 200), 12: (100, 150, 200, 250, 300), 15: (100, 150, 200, 250, 300), 20: (100, 150, 200, 250, 300), 25: (200, 250, 300)}
SAMPLES = ('KBYK10', 'KBYMS12-200', 'KBYKS15-150', 'KBYSS15-250', 'KBYS20', 'KBYMS25-300', 'BLQD10', 'ALQD20', 'SLQD15', 'SLQQD10', 'HLQQD25')
EPS = 1e-4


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


def named(design, command):
    return [c['params'] for c in RECIPES[design] if c['command'] == command]


compiled = functools.lru_cache(maxsize=None)(lambda text: compile(text, text, 'eval'))


def at(value, values):
    return float(value) if not isinstance(value, str) else float(eval(compiled(value), {'__builtins__': {}, 'sqrt': math.sqrt}, values))


def parameters(code):
    """-> (design, parameter values, suppressed features), as the reader and the configuration row give them."""
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    reply = READERS[design].parse(code)[0]
    row = next(r['values'] for r in named(design, 'config.row') if r['name'] == reply['configuration'])
    values = {p['name']: float(p['expression']) for p in named(design, 'parameters.add') if p['unit'] != 'text'}
    values |= {k[6:]: float(v) for k, v in row.items() if k.startswith('param:')}
    values |= {k: float(v) for k, v in reply['parameters'].items() if k in values}
    return design, values, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}


KNOWN = {}


class Solids:
    """The boxes and cylinders of a recipe, body by body, in recipe order."""

    def __init__(self, design, values, off):
        self.bodies, self.named = {}, {}
        for command in RECIPES[design]:
            kind, p = command['command'], command['params']
            if kind not in ('solid.box', 'solid.cylinder') or p['name'] in off:
                continue
            if kind == 'solid.box':
                low = [at(v, values) for v in p['corner']]
                solid = ('box', tuple(low), tuple(a + at(p[k], values) for a, k in zip(low, ('length', 'width', 'height'))))
            else:
                solid = ('cylinder', 'XYZ'.index(p['axis']), tuple(at(v, values) for v in p['base']), at(p['diameter'], values) / 2, at(p['height'], values))
                if solid[4] <= 0 or solid[3] <= 0:
                    raise ValueError(f'{p["name"]} has no size')
            body = p.get('body_name') or p['targets'][0]
            self.bodies.setdefault(body, []).append((p['operation'], solid))
            self.named[p['name']] = solid

    @staticmethod
    def within(solid, p):
        x, y, z = p
        if solid[0] == 'box':
            _, (a, b, c), (d, e, f) = solid
            return a < x < d and b < y < e and c < z < f
        _, axis, (a, b, c), r, height = solid
        x, y, z = x - a, y - b, z - c
        along = (x, y, z)[axis]
        return 0 < along < height and x * x + y * y + z * z - along * along < r * r

    def inside(self, body, p):
        out = False
        for operation, solid in self.bodies[body]:
            if (operation == 'cut') == out and self.within(solid, p):
                out = not out
        return out

    def boundary(self, body, p, normal):
        """+1 or -1: the outward direction along `normal` at this point; 0 when it is not on the surface."""
        ahead, behind = (self.inside(body, [v + s * EPS * n for v, n in zip(p, normal)]) for s in (1, -1))
        return 0 if ahead == behind else (1 if behind else -1)

    def ends(self, solid):
        """The flat walls of a solid: (axis, level, sample points)."""
        steps = [(i + .5) / 16 for i in range(16)]
        if solid[0] == 'box':
            for axis in range(3):
                b, c = [i for i in range(3) if i != axis]
                for side in (1, 2):
                    yield axis, solid[side][axis], [(b, solid[1][b] + u * (solid[2][b] - solid[1][b]), c, solid[1][c] + v * (solid[2][c] - solid[1][c]))
                                                    for u in steps for v in steps]
        else:
            _, axis, base, r, height = solid
            b, c = [i for i in range(3) if i != axis]
            for z in (base[axis], base[axis] + height):
                yield axis, z, [(b, base[b] + r * math.sqrt(u) * math.cos(2 * math.pi * v), c, base[c] + r * math.sqrt(u) * math.sin(2 * math.pi * v))
                                for u in steps for v in steps]

    def faces(self, body):
        """model.faces: every wall of every solid that is a surface of the body. A flat wall cut in two lies beside a slit: one face here."""
        flats, out = {}, []
        for _, solid in self.bodies[body]:
            for axis, level, points in self.ends(solid):
                normal = [float(i == axis) for i in range(3)]
                for b, u, c, v in points:
                    p = [0.0] * 3
                    p[axis], p[b], p[c] = level, u, v
                    if way := self.boundary(body, p, normal):
                        flats.setdefault((axis, way, round(level, 6), solid), []).append(p)
            if solid[0] == 'cylinder':
                _, axis, base, r, height = solid
                b, c = [i for i in range(3) if i != axis]
                found = []
                for i in range(48):
                    for j in range(12):
                        turn, p, normal = 2 * math.pi * i / 48, [0.0] * 3, [0.0] * 3
                        normal[b], normal[c] = math.cos(turn), math.sin(turn)
                        p[axis], p[b], p[c] = base[axis] + height * (j + .5) / 12, base[b] + r * normal[b], base[c] + r * normal[c]
                        if self.boundary(body, p, normal):
                            found.append(p)
                if found:
                    out.append({'surface_type': 'cylinder', 'cylinder': {'radius': r, 'origin': list(base), 'axis': [float(i == axis) for i in range(3)]},
                                'centroid': [sum(p[i] for p in found) / len(found) for i in range(3)], 'samples': found})
        for (axis, way, level, _), points in flats.items():
            out.append({'surface_type': 'plane', 'plane_normal': [float(way * (i == axis)) for i in range(3)],
                        'centroid': [sum(p[i] for p in points) / len(points) for i in range(3)], 'samples': points})
        return out

    def measured(self, body):
        """(faces, bounding box), worked out once for each different body."""
        key = tuple(self.bodies[body])
        if key not in KNOWN:
            faces = self.faces(body)
            points = [p for f in faces for p in f.pop('samples')]
            KNOWN[key] = json.dumps([faces, {'min': [min(p[i] for p in points) for i in range(3)], 'max': [max(p[i] for p in points) for i in range(3)]}])
        faces, box = json.loads(KNOWN[key])
        return faces, {'name': body, 'closed': True, 'bbox': box}


def volumes(design, v, off):
    """Body volumes from the recipe's own values, by the checker's formulas (which `test_volumes...` compares with sampled solids)."""
    if design == 'kbyk-square-clamp':
        one = 'LeftTapB' in off
        return {'Clamp': checker.clamp_volume(v['len_a'], v['wid_b'], v['wid_c'], v['end_e'], v['left_bore'], v['right_bore'], 'RightRoundBore' not in off,
                                              v['slit_left'], v['slit_right'], v['clear_d'], v['pilot'], 1 if one else 2)}
    out = {'Clamp block': checker.block_volume(v['block_a'], v['block_b'], v['block_c'], v['bore_d'], v['pin_d1'], -v['pin_f'], v['bore_depth'],
                                               v['pilot'], v['tap_depth'])}
    if 'PostBar' not in off:
        out['Post'] = checker.post_volume(v['bore_d'], v['flat_d1'] - v['bore_d'] / 2, v['post_l'])
    return out


def made(design, values, off):
    """The replies of inspect.measure, model.faces and model.threads."""
    solids, bodies, faces = Solids(design, values, off), [], {}
    volume = volumes(design, values, off)
    for body in solids.bodies:
        faces[body], measured = solids.measured(body)
        bodies.append({**measured, 'volume_mm3': volume.get(body)})
    boxes = {b['name']: b['bbox'] for b in bodies}
    threads = []
    for p in named(design, 'solid.thread'):
        if p['name'] in off:
            continue
        name = re.sub(r'M\d$', '', p['name'])
        bore = name.replace('Thread', 'TapBore') if design == 'kbyk-parallel-clamp' else name.replace('Thread', 'Tap')
        _, axis, base, _, _ = solids.named[bore]
        way = 1 if p['from'][axis] > 0 else -1
        start = boxes[p['faces'][0]['body']]['max' if way > 0 else 'min'][axis]
        threads.append({'designation': p['designation'], 'axis': [-float(way * (i == axis)) for i in range(3)], 'axis_point': list(base),
                        'start': (base[axis] - start) * way, 'end': (base[axis] - start) * way + at(p['length'], values)})
    return {'bodies': bodies}, faces, threads


@functools.lru_cache(maxsize=None)
def cached(code):
    return json.dumps(made(*parameters(code)))


def replies(code, **changes):
    if not changes:
        return json.loads(cached(code))
    design, values, off = parameters(code)
    return made(design, values | changes, off)


def failed(code, found):
    return [r[1] for r in checker.evaluate(GEN.parse(code), *found).rows if not r[0]]


def mirrored(found, axis):
    measured, faces, threads = json.loads(json.dumps(found))
    for body in measured['bodies']:
        low, high = body['bbox']['min'], body['bbox']['max']
        low[axis], high[axis] = -high[axis], -low[axis]
    for face in (f for group in faces.values() for f in group):
        face['centroid'][axis] *= -1
        if 'cylinder' in face:
            face['cylinder']['origin'][axis] *= -1
        else:
            face['plane_normal'][axis] *= -1
    for t in threads:
        t['axis'][axis] *= -1
        t['axis_point'][axis] *= -1
    return measured, faces, threads


class Printed(unittest.TestCase):
    def test_anti_rotation_table(self):
        columns = ('D1', 'A', 'B', 'C', 'S', 'M', 'P', 'E', 'F', 'd1', 'H', 'D2')
        self.assertEqual(cat.PARALLEL_D, [str(d) for d in PARALLEL])
        for d, numbers in PARALLEL.items():
            row = cat.PARALLEL[str(d)]
            self.assertEqual(tuple(row[c] for c in columns), numbers, d)
            self.assertEqual(row['E'] + row['P'], row['A'], d)

    def test_only_the_stainless_clamp_of_d_15_is_higher(self):
        for typ in cat.PARALLEL_TYPES:
            for d in PARALLEL:
                code = f'{typ}{d}' + (f'-{LENGTHS[d][0]}' if typ.endswith('S') and len(typ) == 5 else '')
                want = 25 if d == 15 and typ in ('KBYS', 'KBYSS') else PARALLEL[d][2]
                self.assertEqual(GEN.parse(code).spec['B'], want, code)
                self.assertEqual(parameters(code)[1]['block_b'], want, code)

    def test_square_bore_table(self):
        for d, numbers in SQUARE.items():
            row = cat.SQUARE[str(d)]
            want = tuple(0 if v is None else v for v in numbers)
            self.assertEqual(tuple(row[c] for c in ('A', 'B', 'C', 'E', 'F', 'H', 'S', 'M', 'd')), want, d)
            self.assertEqual(row['screws'], 1 if numbers[6] is None else 2, d)
            self.assertEqual(2 * row['E'] + row['F'], row['A'], d)
            self.assertEqual((row['D1'], row['D1_lower'], row['D1_upper']), (d, 0, .015 if d == 10 else .018 if d < 20 else .021))
            self.assertEqual((row['D_lower'], row['D_upper']), (.05, .077) if d < 20 else (.065, .098))

    def test_available_lengths(self):
        for typ in ('KBYKS', 'KBYMS', 'KBYSS'):
            for d, lengths in LENGTHS.items():
                self.assertEqual(cat.offered(typ, str(d)), [str(v) for v in lengths])

    def test_scaled_values_are_the_smallest_result_rounded_down(self):
        """Again from the drawn lengths: against every printed length of the same figure and direction; readings are good to 0.01 mm."""
        with (GEN.dir / 'data/drawn.csv').open(newline='') as f:
            drawn = list(csv.DictReader(f))

        def scaled(figure, letter, size):
            mine = next(r for r in drawn if (r['figure'], r['letter'], r['kind']) == (figure, letter, 'scaled'))
            results = [float(mine['points']) * size[r['letter']] / float(r['points']) for r in drawn
                       if r['kind'] == 'printed' and (r['figure'], r['direction']) == (figure, mine['direction']) and size.get(r['letter'])]
            self.assertGreaterEqual(len(results), 3)
            return math.floor(round(min(results), 2) * 10 + 1e-9) / 10
        for row in cat.PARALLEL.values():
            for letter in ('bore_depth', 'piece_l', 'neck_d', 'neck_h'):
                self.assertEqual(scaled('parallel', letter, {**row, 'Mx2': 2 * row['M']}), row[letter], (row['key'], letter))
        for row in cat.SQUARE.values():
            self.assertEqual(scaled('square', 'W', {**row, 'slit_left': 2}), row['W'], row['key'])


class Shape(unittest.TestCase):
    def test_rows_switch_the_post_the_threads_and_the_second_screw(self):
        rows = {p['name']: {k[9:] for k, v in p['values'].items() if k.startswith('suppress:') and not v} for d in DESIGNS for p in named(d, 'config.row')}
        self.assertEqual(set(rows), {k + d for k in 'CP' for d in ('10', '12', '15', '15-304', '20', '25')} | {f'{t}{d}' for t in ('QD', 'QQD') for d in SQUARE})
        for name, on in rows.items():
            d = int(re.search(r'\d+', name)[0])
            if name[0] in 'CP':
                m = PARALLEL[d][5]
                want = {f'ThreadUpM{m}', f'ThreadDownM{m}'} | ({'PostBar', 'PostFlat'} if name[0] == 'P' else set())
            else:
                m, two = SQUARE[d][7], SQUARE[d][6] is not None
                want = {f'{side}Thread{n}M{m}' for side in ('Left', 'Right') for n in ('AB' if two else 'A')}
                want |= {'LeftTapB', 'LeftClearB', 'RightTapB', 'RightClearB'} if two else set()
                want.add('RightRoundBore' if name.startswith('QD') else 'RightSquareBore')
            self.assertEqual(on, want, name)

    def test_threads_are_picked_on_a_bore_that_exists_and_start_outside(self):
        for design in DESIGNS:
            values, bores = {}, {}
            rows = [r['values'] for r in named(design, 'config.row')]
            for command in RECIPES[design]:
                p = command['params']
                if command['command'] == 'parameters.add' and p['unit'] != 'text':
                    values[p['name']] = float(p['expression'])
                elif command['command'] == 'parameters.change':
                    values |= {k: float(v) for k, v in p['changes'].items()}
                elif command['command'] == 'solid.cylinder':
                    bores[p['name']] = p
                elif command['command'] == 'solid.thread':
                    with self.subTest(thread=p['name']):
                        name = re.sub(r'M\d$', '', p['name'])
                        bore = bores[name.replace('Thread', 'TapBore' if 'parallel' in design else 'Tap')]
                        axis, point, start = 'XYZ'.index(bore['axis']), p['faces'][0]['point'], p['from']
                        self.assertTrue(all(type(v) in (int, float) for v in [*point, *start]))
                        base = [at(v, values) for v in bore['base']]
                        others = [i for i in range(3) if i != axis]
                        self.assertAlmostEqual(math.dist([point[i] for i in others], [base[i] for i in others]), at(bore['diameter'], values) / 2)
                        self.assertEqual([start[i] for i in others], [base[i] for i in others])
                        solids = Solids(design, values, set())
                        normal = [(point[i] - base[i]) if i != axis else 0 for i in range(3)]
                        self.assertNotEqual(solids.boundary(p['faces'][0]['body'], point, normal), 0, 'no wall at the pick')
                        self.assertGreater(abs(start[axis]), 100)
                        row = next(r for r in rows if not r['suppress:' + p['name']] and all(float(r['param:' + k]) == values[k] for k in ('pilot',)))
                        self.assertTrue(row)
                        self.assertEqual({k: values[k] for k in ('pilot',)}, {'pilot': {'M5': 4.2, 'M6': 5.0}[p['designation']]})
            defaults = {p['name']: float(p['expression']) for p in named(design, 'parameters.add') if p['unit'] != 'text'}
            self.assertEqual(values, defaults, 'the last parameters.change goes back to the defaults')

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code, replies(line.code)), [])

    def test_volumes_agree_with_the_sampled_solids(self):
        """Columns of points across the solids themselves: a formula error of a slit, bore or screw hole shows."""
        for code, body in (('KBYK10', 'Clamp block'), ('KBYS15', 'Clamp block'), ('KBYK25', 'Clamp block'), ('KBYMS20-100', 'Post'), ('ALQD15', 'Clamp'),
                           ('ALQD10', 'Clamp'), ('SLQQD20', 'Clamp')):
            design, values, off = parameters(code)
            solids = Solids(design, values, off)
            box = next(b for b in replies(code)[0]['bodies'] if b['name'] == body)
            low, high = box['bbox']['min'], box['bbox']['max']
            rng, hits, n = random.Random(2270), 0, (30, 30, 30)
            for i in range(n[0]):
                for j in range(n[1]):
                    for k in range(n[2]):
                        p = [a + (b - a) * (c + rng.random()) / m for a, b, c, m in zip(low, high, (i, j, k), n)]
                        hits += solids.inside(body, p)
            volume = math.prod(b - a for a, b in zip(low, high)) * hits / math.prod(n)
            self.assertAlmostEqual(volume / box['volume_mm3'], 1, delta=.004, msg=code)

    def test_the_clamp_piece_and_the_post_do_not_overlap(self):
        for typ, d in (('KBYMS', 10), ('KBYMS', 12), ('KBYMS', 15), ('KBYSS', 15), ('KBYMS', 20), ('KBYMS', 25)):
            solids = Solids(*parameters(f'{typ}{d}-200'))
            rng = random.Random(d)
            bodies = ('Clamp block', 'Clamp piece', 'Knurled screw', 'Post')
            for _ in range(3000):
                p = [rng.uniform(-d - 16, d), rng.uniform(-d, d + 20), rng.uniform(-8, 8)]
                self.assertLessEqual(sum(solids.inside(b, p) for b in bodies), 1, (typ, d, p))

    def test_mirrored_parts_fail(self):
        for code in SAMPLES:
            square = GEN.parse(code).family == 'square'
            for axis in (0, 1, 2) if square else (0, 1):          # the anti-rotation clamp is the same front and back
                with self.subTest(code=code, axis='XYZ'[axis]):
                    self.assertNotEqual(failed(code, mirrored(replies(code), axis)), [])
        wrong = ' '.join(failed('ALQD20', mirrored(replies('ALQD20'), 2)))
        self.assertIn('in front of the slit', wrong)
        self.assertNotIn('above the slit', wrong)
        self.assertIn('d1 bore: open at the bottom', ' '.join(failed('KBYK15', mirrored(replies('KBYK15'), 1))))
        self.assertIn('post: D1', ' '.join(failed('KBYMS15-250', mirrored(replies('KBYMS15-250'), 0))))

    def test_swapped_letters_fail(self):
        swaps = {'parallel': ['bore_d pin_d1', 'block_b block_c', 'left_e pin_f', 'head_h head_d2', 'tap_s tap_depth', 'block_a block_b'],
                 'square': ['wid_b len_a', 'end_e pitch_f', 'screw_h screw_s', 'clear_d pilot', 'slit_left slit_right', 'screw_h end_e']}
        for code in SAMPLES:
            _, values, _ = parameters(code)
            for swap in swaps[GEN.parse(code).family]:
                a, b = swap.split()
                if values[a] == values[b]:
                    continue
                with self.subTest(code=code, swap=swap):
                    try:
                        found = replies(code, **{a: values[b], b: values[a]})
                    except ValueError:                                  # a wrong part that cannot even be made
                        continue
                    self.assertNotEqual(failed(code, found), [])

    def test_a_small_change_of_each_dimension_fails_its_own_row(self):
        rows = {'parallel': dict(bore_d='D shaft bore', block_a='P bore axis', block_b='B top', block_c='C front', left_e='E left end', pin_f='F: d1 is left',
                                 pin_d1='d1 bore of', tap_s='S / 2', tap_depth='M x 2 thread depth', head_h='H: top', head_d2='D2'),
                'square': dict(left_bore='D left square bore', right_bore='', len_a='A end', wid_b='B top', wid_c='C front', end_e='E left end', pitch_f='F: left bore axis',
                               screw_h='H: left', screw_s='', clear_d='clearance hole d', slit_left='2: left slit')}
        for code in SAMPLES:
            part = GEN.parse(code)
            _, values, _ = parameters(code)
            for name, row in rows[part.family].items():
                if name == 'screw_s' and part.spec['screws'] == 1:
                    continue
                with self.subTest(code=code, parameter=name):
                    self.assertIn(row, ' '.join(failed(code, replies(code, **{name: values[name] + .1}))) or 'nothing failed')
        for change, row in (({'flat_d1': 14.1}, 'post: D1'), ({'post_l': 250.1}, 'post: L')):
            self.assertIn(row, ' '.join(failed('KBYMS15-250', replies('KBYMS15-250', **change))))

    def test_scaled_values_are_gaps_and_never_a_pass(self):
        for code in SAMPLES:
            table = {r[1]: r[0] for r in checker.evaluate(GEN.parse(code), *replies(code)).rows}
            words = ('depth of the d1 bore', 'clamp piece: length', 'neck under', 'tap drill') if code.startswith('KBY') else ('W: width', 'tap drill')
            for word in words:
                found = [v for k, v in table.items() if word in k]
                self.assertTrue(found, (code, word))
                self.assertEqual(set(found), {'GAP'}, (code, word))

    def test_unprinted_sizes_of_the_clamp_piece_and_the_drill_are_never_a_pass(self):
        """The page prints no diameter or place for the clamp piece and no depth for the tap drill: none is borrowed from d1, D1 or M x 2."""
        rows = checker.evaluate(GEN.parse('KBYMS15-250'), *replies('KBYMS15-250')).rows
        for word in ('clamp piece: diameter', 'clamp piece: its flat on the post side', 'tapped hole: end of the tap drill'):
            found = {r[0] for r in rows if word in r[1]}
            self.assertEqual(found, {'GAP'}, word)
        measured, faces, threads = replies('KBYMS15-250')                 # a drill shorter than the printed thread is still wrong
        for face in faces['Clamp block']:
            if face['surface_type'] == 'plane' and face['plane_normal'][0] > .9 and face['centroid'][0] < 24:
                face['centroid'][0] += .5
        self.assertIn('upper tapped hole: drilled at least as deep as the thread', failed('KBYMS15-250', (measured, faces, threads)))

    def test_bore_limits(self):
        """The nominal square bore lies outside its own printed limits; a bore exactly on a limit passes."""
        for bore, passes in ((20, False), (20.065, True), (20.098, True), (20.0985, False)):
            wrong = failed('ALQD20', replies('ALQD20', left_bore=bore))
            self.assertEqual(not any('D left square bore' in r for r in wrong), passes, bore)
        for bore, passes in ((20, True), (20.021, True), (19.999, False), (20.022, False)):
            wrong = failed('ALQD20', replies('ALQD20', right_bore=bore))
            self.assertEqual('D1 round bore' not in wrong, passes, bore)

    def test_missing_extra_and_wrong_features_fail(self):
        def off(code, *names, on=()):
            design, values, gone = parameters(code)
            return failed(code, made(design, values, (gone | set(names)) - set(on)))
        self.assertIn('post: D1, its left flat to the opposite side', off('KBYMS15-250', 'PostFlat'))
        self.assertIn('closed bodies', off('KBYMS15-250', 'PostBar', 'PostFlat'))
        self.assertIn('closed bodies', off('KBYM15', on=('PostBar', 'PostFlat')))
        self.assertIn('threads in all', off('KBYK20', 'ThreadUpM6'))
        self.assertIn('upper tapped hole: M', off('KBYK20', 'ThreadUpM6', 'ThreadDownM6', on=('ThreadUpM5', 'ThreadDownM5')))
        self.assertIn('round bore through B on the right', off('ALQD20', 'RightRoundBore', on=('RightSquareBore',)))
        self.assertIn('left clamp screws', off('ALQD20', 'LeftTapB', 'LeftClearB', 'LeftThreadBM6'))
        self.assertIn('2: left slit, lower wall', off('ALQD20', 'LeftSlit'))
        self.assertIn('W: right slit in the middle of C, open to the right end', off('ALQQD20', 'RightSlit'))
        found = replies('KBYMS15-250')
        found[0]['bodies'].append({'name': 'Extra', 'closed': True, 'bbox': {'min': [0, 0, 0], 'max': [1, 1, 1]}})
        self.assertIn('bodies in all', failed('KBYMS15-250', found))
        found = replies('ALQD20')
        found[0]['bodies'][0]['volume_mm3'] *= 1.0001
        self.assertEqual(failed('ALQD20', found), ['volume'])

    def test_a_curved_face_is_not_a_flat(self):
        measured, faces, threads = replies('KBYMS15-250')
        for f in faces['Post']:
            if f['surface_type'] == 'plane' and f['plane_normal'][0] < -.9:
                f['surface_type'] = 'spline'
        self.assertIn('post: flat faces (two ends and one flat)', failed('KBYMS15-250', (measured, faces, threads)))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def refused(self, code, message):
        self.assertEqual(self.same(code), (None, message))

    def test_codes_txt_holds_every_code_the_pages_offer(self):
        want = [f'KBY{t}{d}' for t in 'KMS' for d in PARALLEL] + [f'KBY{t}S{d}-{v}' for t in 'KMS' for d in PARALLEL for v in LENGTHS[d]]
        want += [f'{t}{q}{d}' for q in ('LQD', 'LQQD') for t in 'BNAHS' for d in SQUARE]
        self.assertEqual([line.code for line in GEN.codes() if line.valid], want)
        self.assertEqual(len(want), 128)
        for code in want:
            self.assertEqual(self.same(code), (code, None))

    def test_materials(self):
        for code, material, surface in (('KBYK20', '1018 carbon steel or equivalent', 'black oxide'), ('KBYM20', '1018 carbon steel or equivalent',
                                        'electroless nickel plating'), ('KBYS20', '304 stainless steel', 'none printed'), ('NLQD20',
                                        '1045 carbon steel or equivalent', 'electroless nickel plating'), ('HLQQD20', '6063 aluminum alloy', 'clear anodize')):
            design, _ = rhai_reader.read(GEN.dir, code)
            props = READERS[design].parse(code)[0]['properties']
            self.assertEqual((props['material'], props['surface']), (material, surface), code)

    def test_type_and_parts_tables(self):
        def words(name):
            with open(GEN.dir / 'data' / name, newline='') as file:
                return {row.pop('key'): [v for k, v in row.items() if k not in ('source', 'page', 'status')] for row in csv.DictReader(file)}
        nickel, black = 'electroless nickel plating', 'black oxide'
        carbon, post = '1018 carbon steel or equivalent', '1045 carbon steel or equivalent'
        parallel = words('parallel_types.csv')
        self.assertEqual({k: v[:3] for k, v in parallel.items()}, {
            'KBYKS': ['yes', carbon, black], 'KBYK': ['no', carbon, black], 'KBYMS': ['yes', carbon, nickel], 'KBYM': ['no', carbon, nickel],
            'KBYSS': ['yes', '304 stainless steel', 'none printed'], 'KBYS': ['no', '304 stainless steel', 'none printed']})
        self.assertEqual({k: v[3:] for k, v in parallel.items() if v[0] == 'yes'},
                         {'KBYKS': [post, nickel], 'KBYMS': [post, nickel], 'KBYSS': ['304 stainless steel', 'none printed']})
        finish = {'B': (post, black), 'N': (post, nickel), 'A': ('6063 aluminum alloy', 'black anodize'), 'H': ('6063 aluminum alloy', 'clear anodize'),
                  'S': ('304 stainless steel', 'none printed')}
        self.assertEqual({k: (v[0], v[1], v[2]) for k, v in words('square_types.csv').items()},
                         {f'{a}{q}': (bore, *finish[a]) for q, bore in (('LQD', 'round'), ('LQQD', 'square')) for a in finish})
        self.assertEqual(words('components.csv'), {'knurled_screw': ['knurled screw', 'ABS with a brass insert'], 'clamp_piece': ['clamp piece', 'C3604 brass (JIS)']})

    def test_refusals_state_their_reason(self):
        lines = [line for line in GEN.codes() if not line.valid]
        self.assertGreater(len(lines), 15)
        for line in lines:
            with self.subTest(code=line.code):
                self.refused(line.code, line.note)

    def test_one_reason_of_each_kind(self):
        page = '(2019 US catalog p.2270)'
        self.refused('KBYMS10-250', f'KBYMS10-250: L 250 mm is not offered with D 10 mm {page}; offered: 100, 150, 200')
        self.refused('KBYSS25-150', f'KBYSS25-150: L 150 mm is not offered with D 25 mm {page}; offered: 200, 250, 300')
        self.refused('KBYMS15', f'KBYMS15: KBYMS is a clamp with a post and needs its length L {page}; offered with D 15 mm: 100, 150, 200, 250, 300')
        self.refused('KBYK15-250', f'KBYK15-250: KBYK is the clamp alone {page}; the set with a post is KBYKS15-250')
        self.refused('KBYS25-100', f'KBYS25-100: KBYS is the clamp alone {page}; the sets with a post are KBYSS25-200, KBYSS25-250, KBYSS25-300')
        self.refused('KBYMS15250', 'KBYMS15250: did you mean KBYMS15-250?')
        self.refused('KBYK-S15-250', 'KBYK S15-250: did you mean KBYKS15-250?')
        self.refused('ALQD30', 'ALQD30: D 30 mm is not listed (2019 US catalog p.2271); listed: 10, 12, 15, 20, 25')

    def test_only_the_printed_lengths_are_made(self):
        for typ in ('KBYKS', 'KBYMS', 'KBYSS'):
            for d in (8, *PARALLEL, 30):
                for v in (50, 100, 150, 175, 200, 250, 300, 350):
                    self.assertEqual(self.same(f'{typ}{d}-{v}')[1] is None, v in LENGTHS.get(d, ()), (typ, d, v))

    def test_one_spelling_per_part(self):
        for code in ('kbyms15-250', 'KBYMS-15-250', 'KBYMS 15-250'):
            self.assertEqual(self.same(code), ('KBYMS15-250', None))
        self.assertEqual(self.same('slqqd-10'), ('SLQQD10', None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2271)
        kinds = [*cat.PARALLEL_TYPES, *cat.SQUARE_TYPES, 'KBYMSS', 'KBY', 'BLQQQD', 'kbyks']
        for _ in range(900):
            code = (rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice(['10', '12', '15', '20', '25', '30', '015', '1', '1500'])
                    + rng.choice(['', '-100', '-250', '-300', '250', '-0250', '-S', '-100-150', '-']))
            i = rng.randrange(len(code))
            code = rng.choice([code, code, code[:i] + code[i + 1:], code[:i] + rng.choice('-S05.Q') + code[i:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in ('KBYK20', 'KBYMS15-250', 'ALQD20', 'SLQQD10'):
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS:
            folder = GEN.dir / 'parametric' / design
            self.assertEqual(recipe_static.check(folder), [])
            self.assertEqual(rhai_static.check((folder / 'generator.rhai').read_text()), [])
            self.assertLess(len(named(design, 'parameters.add')), 64)
            self.assertNotIn('Body', {p.get('body_name') for p in named(design, 'solid.box') + named(design, 'solid.cylinder')})

    def test_a_design_reads_back_as_its_code(self):
        for code in ('KBYK20', 'KBYMS15-250', 'ALQD20'):
            design, _ = rhai_reader.read(GEN.dir, code)
            reader = READERS[design]
            reply = reader.parse(code)[0]
            again = reader.call('fields', reply['configuration'], reply['parameters'])
            text = again['part_type'] + again['d_code'] + (f"-{again['l_code']}" if again.get('l_code') else '')
            self.assertEqual(text, code)


if __name__ == '__main__':
    unittest.main()
