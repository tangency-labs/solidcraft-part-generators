"""MISUMI casters: the printed values, the check, the recipe rows and the two code readers."""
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
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.ckz.caster'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = ('plate-caster', 'screw-caster')
BRAKE = ('BrakeLever (appearance, approximate)', 'BrakePedal (appearance, approximate)')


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


def recipe(design):
    return json.loads((GEN.dir / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


def number(text, values):
    return float(eval(str(text), {'__builtins__': {}, 'sqrt': math.sqrt}, values))


def values_of(design, row, changed=None):
    values = {}
    cells = next(c['params']['values'] for c in recipe(design) if c['command'] == 'config.row' and c['params']['name'] == row)
    for command in recipe(design):
        p = command['params']
        if command['command'] == 'parameters.add' and p['unit'] != 'text':
            own = cells.get('param:' + p['name'], p['expression'])
            values[p['name']] = number((changed or {}).get(p['name'], own), values)
    return values, cells


def ring(center, radius, axis):
    """A full circle as model.edges gives it: it starts and ends at one point, the middle point opposite."""
    i = (axis + 1) % 3
    a, b = list(center), list(center)
    a[i] += radius
    b[i] -= radius
    return {'start': a, 'mid': b, 'end': list(a)}


def line(a, b):
    return {'start': a, 'mid': [(p + q) / 2 for p, q in zip(a, b)], 'end': b}


def built(code, **changed):
    """inspect.measure, model.faces, model.edges and model.threads of the recipe's solids for `code`; `changed` replaces parameters."""
    part = GEN.parse(code)
    v, cells = values_of(part.design, part.key, changed)
    faces, edges, threads, spans = [], [], [], []
    suppressed = {k.removeprefix('suppress:') for k, off in cells.items() if k.startswith('suppress:') and off}
    axes = {'X': 0, 'Y': 1, 'Z': 2}

    def disc(base, axis, height, low_r, high_r, face, extent=True):
        top = list(base)
        top[axis] += height
        for center, radius in ((base, low_r), (top, high_r)):
            edges.append(ring(center, radius, axis))
        if face:
            unit = [0, 0, 0]
            unit[axis] = 1
            faces.append({'cylinder': {'radius': low_r, 'origin': list(base), 'axis': unit}})
        if extent:
            r = max(low_r, high_r)
            spans.append(([base[i] - (0 if i == axis else r) for i in range(3)], [top[i] + (0 if i == axis else r) for i in range(3)]))

    def prism(points, z0, z1):
        for a, b in zip(points, points[1:] + points[:1]):
            edges.extend([line([*a, z0], [*b, z0]), line([*a, z1], [*b, z1]), line([*a, z0], [*a, z1])])
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        spans.append(([min(xs), min(ys), z0], [max(xs), max(ys), z1]))

    sketch, offset = None, 0
    for command in recipe(part.design):
        kind, p = command['command'], command['params']
        name = p.get('name', '')
        if name in suppressed and not kind.startswith('solid.thread'):
            continue
        if kind == 'sketch.create':
            offset = number(p.get('offset', 0), v)
        elif kind == 'sketch.line':
            sketch = [[number(x, v), number(y, v)] for x, y in p['points']]
        elif kind == 'solid.extrude':
            prism(sketch, offset, offset + number(p['distance'], v))
        elif kind == 'solid.box':
            x, y, z = (number(c, v) for c in p['corner'])
            a, b, h = (number(p[k], v) for k in ('length', 'width', 'height'))
            assert min(a, b, h) > 0, (code, name)
            prism([[x, y], [x + a, y], [x + a, y + b], [x, y + b]], z, z + h)
        elif kind in ('solid.cylinder', 'solid.cone'):
            base = [number(c, v) for c in p['base']]
            height, low = number(p['height'], v), number(p['diameter'], v) / 2
            high = number(p['top_diameter'], v) / 2 if kind == 'solid.cone' else low
            assert min(height, low, high) > 0, (code, name)
            if p['operation'] == 'cut':                                  # a hole: it ends at the two faces of the plate
                base[2], height = -v['plate_t'], v['plate_t']
            disc(base, axes[p['axis']], height, low, high, kind == 'solid.cylinder', p['operation'] != 'cut')
        elif kind == 'solid.thread' and name not in suppressed:
            major = int(p['designation'][1:])
            threads.append({'designation': p['designation'], 'axis': [0, 0, -1], 'axis_point': [0, 0, v['stud_l']],
                            'start': 0, 'end': p['length'], 'major': major})
    box = {'min': [min(s[0][i] for s in spans) for i in range(3)], 'max': [max(s[1][i] for s in spans) for i in range(3)]}
    return {'bodies': [{'closed': True, 'bbox': box}]}, faces, edges, threads


def failed(code, geometry):
    return {r[1] for r in checker.evaluate(GEN.parse(code), *geometry).rows if not r[0]}


def mirrored(geometry, axis):
    measurement, faces, edges, threads = json.loads(json.dumps(geometry))
    box = measurement['bodies'][0]['bbox']
    box['min'][axis], box['max'][axis] = -box['max'][axis], -box['min'][axis]
    for face in faces:
        face['cylinder']['origin'][axis] *= -1
    for edge in edges:
        for point in edge.values():
            point[axis] *= -1
    return measurement, faces, edges, threads


VALID = [line.code for line in GEN.codes() if line.valid]


class Printed(unittest.TestCase):
    """2019 US pp.3140-3141, typed from the page."""

    def test_plate_table(self):
        # type, D: B, H, A, C, F, G, d, t, E, r
        want = {'CKZJ50': (38, 79, 84, '', 64, '', 8.5, 3.2, 12, 47), 'CKZJ65': (48, 97, 100, '', 78, '', 10.5, 4.5, 14, 54),
                'CKZJ75': (48, 107, 100, '', 78, '', 10.5, 4.5, 14, 54), 'CKZJ80': (48, 120, 100, 85, 80, 60, 9, 4.5, 20, 63),
                'CKZJ100': (48, 140, 150, 110, 121, 59, 13, 4.5, 20, 72), 'CKZK50': (38, 79, 85, 90, 64, '', 8.5, 3.2, '', ''),
                'CKZK65': (48, 97, 100, 108, 78, '', 10.5, 3.2, '', ''), 'CKZK75': (48, 107, 100, 108, 78, '', 10.5, 3.2, '', ''),
                'CGZJ50': (38, 79, 84, 84, 64, 64, 8.5, 2, 14, 43), 'CGZJ65': (48, 89, 100, 100, 78, 78, 10.5, 2, 16, 54),
                'CGZJ75': (48, 99, 100, 100, 78, 78, 10.5, 2, 16, 58)}
        got = {k: tuple('' if r[c] is None else r[c] for c in 'B H A C F G d t E r'.split()) for k, r in cat.SIZES.items() if 'A' in r}
        self.assertEqual(got, want)
        self.assertEqual({k: cat.SIZES[k]['wheels'] for k in want},
                         {k: 'N' if k in ('CKZJ80', 'CKZJ100') else 'P|N|D' if k.startswith('CG') else 'H|P|N|D' for k in want})

    def test_screw_table(self):
        want = {}
        for typ, radii in (('CSTUN', (53, 61, 66)), ('CSTUNS', (67, 68, 68))):
            for (d, h, t, b_wheel, e), r in zip(((50, 74, 4.8, 28, 27), (65, 89, 4, 25, 27), (75, 97, 4, 25, 28)), radii):
                want[f'{typ}{d}A'] = (h, 12, 21, t, 35, r, b_wheel, e)
                want[f'{typ}{d}B'] = (h, 16, 23, t, 40, r, b_wheel, e)
        self.assertEqual({k: tuple(r[c] for c in 'H M b t l r B E'.split()) for k, r in cat.SIZES.items() if 'M' in r}, want)

    def test_thread_lengths_are_scaled_and_rounded_down(self):
        got = {(GEN.parse(c).part_type, GEN.parse(c).d): GEN.parse(c).thread_length for c in VALID if c.startswith('CS')}
        # one drawing per type, so one length per type: the smallest over every size's printed H, l and t
        self.assertEqual(got, {(typ, d): {'CSTUN': 25.0, 'CSTUNS': 24.9}[typ] for typ in ('CSTUN', 'CSTUNS') for d in (50, 65, 75)})

    def test_appearance_lengths_are_scaled_from_the_figure(self):
        # CKZJ: the smallest scale is the printed E 12 over its drawn 9.72; CSTUN: D 50 over 33.44; heights: H 74 over 43.26
        self.assertEqual(cat.scaled('CKZJ', 'race_d'), math.floor(10 * 36.42 * 12 / 9.72) / 10)
        self.assertEqual(cat.scaled('CSTUN', 'race_d'), math.floor(10 * 20.08 * 50 / 33.44) / 10)
        self.assertEqual(cat.scaled('CSTUN', 'race_h', cat.UP), math.floor(10 * 3.33 * 74 / 43.26) / 10)
        for design in ('plate-caster', 'screw-caster'):
            for row in (c['params'] for c in recipe(design) if c['command'] == 'config.row'):
                for name, value in cat.appearance(row['name']).items():
                    self.assertEqual(float(row['values']['param:' + name]), value, (row['name'], name))

    def test_the_wheel_edge_is_the_drawn_corner_unless_r_needs_more(self):
        got = {k: cat.appearance(k)['edge'] for k in ('CKZJ50', 'CKZJ75', 'CKZJ100', 'CKZK50', 'CSTUN50A', 'CSTUN65A', 'CSTUNS75B')}
        self.assertEqual(got, {'CKZJ50': 3.5, 'CKZJ75': 7.8, 'CKZJ100': 7.2, 'CKZK50': 3.0, 'CSTUN50A': 3.8, 'CSTUN65A': 2.0,
                               'CSTUNS75B': 1.9})

    def test_every_printed_size_and_wheel_is_built(self):
        self.assertEqual(sorted(VALID), sorted(f'{k}-{w}' for k in cat.SIZES for w in cat.printed_wheels(k)))
        self.assertEqual(len(VALID), 47)

    def test_the_wheel_stays_inside_the_printed_swivel_radius(self):
        for code in VALID:
            part = GEN.parse(code)
            if part.swivel_radius is None:
                continue
            edge = values_of(part.design, part.key)[0]['edge']
            trail, half = part.offset + part.d / 2, part.width / 2
            self.assertLessEqual(max(math.hypot(trail, half - edge), math.hypot(trail - edge, half)), part.swivel_radius, code)


class Shape(unittest.TestCase):
    def test_every_code_passes_its_check(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failed(code, built(code)), set())

    def assert_fails(self, code, name, **changed):
        self.assertIn(name, failed(code, built(code, **changed)), (code, changed))

    def test_a_wrong_dimension_fails(self):
        for code, name, parameter in (
                ('CKZJ65-P', 'H mounting face to wheel bottom', 'height'), ('CKZJ65-P', 'D wheel diameter', 'wheel_d'),
                ('CKZJ65-P', 'B wheel width', 'wheel_b'), ('CKZJ65-P', 'A plate size along the trail (X)', 'plate_a'),
                ('CKZJ65-P', 'A (C) plate size across (Y)', 'plate_c'), ('CKZJ65-P', 'F hole pitch along the trail (X)', 'pitch_f'),
                ('CKZJ65-P', 'G or F hole pitch across (Y)', 'pitch_g'), ('CKZJ65-P', 'd mounting holes', 'hole_d'),
                ('CKZJ65-P', 't plate thickness', 'plate_t'), ('CKZJ65-P', 'E wheel axle behind the swivel axis (x = -E, signed)', 'offset_e'),
                ('CSTUN65A-R', 'l stud length above the mounting face', 'stud_l'), ('CSTUN65A-R', 'M stud diameter', 'stud_m'),
                ('CSTUN65A-R', 'b across the hexagon flats (Y)', 'nut_b'), ('CSTUN65A-R', 't hexagon height', 'nut_t'),
                ('CSTUN65A-R', 'H mounting face to wheel bottom', 'height'),
                ('CSTUN65A-R', 'E wheel axle behind the swivel axis (x = -E, signed)', 'offset_e')):
            part = GEN.parse(code)
            value = values_of(part.design, part.key)[0][parameter]
            with self.subTest(code=code, parameter=parameter):
                self.assert_fails(code, name, **{parameter: value + .5})

    def test_swapped_letters_fail(self):
        for code in ('CKZJ80-N', 'CKZJ100-N', 'CKZK50-H'):
            v = values_of('plate-caster', GEN.parse(code).key)[0]
            self.assert_fails(code, 'A plate size along the trail (X)', plate_a=v['plate_c'], plate_c=v['plate_a'])
        v = values_of('plate-caster', 'CKZJ100')[0]
        self.assert_fails('CKZJ100-N', 'F hole pitch along the trail (X)', pitch_f=v['pitch_g'], pitch_g=v['pitch_f'])
        self.assert_fails('CKZJ100-N', 'D wheel diameter', wheel_d=v['wheel_b'], wheel_b=v['wheel_d'])
        v = values_of('screw-caster', 'CSTUN75A')[0]
        self.assert_fails('CSTUN75A-R', 'E wheel axle behind the swivel axis (x = -E, signed)', offset_e=v['wheel_b'], wheel_b=v['offset_e'])

    def test_the_mirror_image_fails(self):
        for code in ('CKZJ50-H', 'CKZJ100-N', 'CGZJ75-D', 'CSTUN50A-R', 'CSTUNS50A-R'):
            self.assertIn('E wheel axle behind the swivel axis (x = -E, signed)', failed(code, mirrored(built(code), 0)), code)
        self.assertEqual(failed('CSTUNS75B-R', mirrored(built('CSTUNS75B-R'), 1)), {'brake lever on the -Y side'})

    def test_a_lever_only_on_the_brake_type(self):
        self.assertIn('brake lever on the -Y side', failed('CSTUNS50A-R', built('CSTUN50A-R')))
        self.assertIn('no brake lever', failed('CSTUN50A-R', built('CSTUNS50A-R')))

    def test_the_thread_is_checked(self):
        measurement, faces, edges, threads = built('CSTUN65B-R')
        short = (measurement, faces, edges, [dict(threads[0], start=1)])
        self.assertIn('thread reaches the stud tip', failed('CSTUN65B-R', short))
        # the scaled length is appearance: listed, never checked
        self.assertEqual(failed('CSTUN65B-R', (measurement, faces, edges, [dict(threads[0], end=5)])), set())
        self.assertIn('one M16 thread on the stud', failed('CSTUN65B-R', (measurement, faces, edges, [])))
        self.assertIn('one M16 thread on the stud', failed('CSTUN65B-R', (measurement, faces, edges, [dict(threads[0], designation='M12')])))

    def test_each_row_switches_on_its_own_thread_and_lever(self):
        lengths = {c['params']['name']: (c['params']['designation'], c['params']['length'])
                   for c in recipe('screw-caster') if c['command'] == 'solid.thread'}
        for row in (c['params'] for c in recipe('screw-caster') if c['command'] == 'config.row'):
            part = GEN.parse(row['name'] + '-R')
            on = [k.removeprefix('suppress:') for k, off in row['values'].items() if k.startswith('suppress:') and not off]
            self.assertEqual([f for f in on if f in BRAKE], list(BRAKE) if part.brake else [], row['name'])
            self.assertEqual([lengths[f] for f in on if f not in BRAKE], [(f'M{part.stud}', part.thread_length)], row['name'])


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('CKZJ65-P', 'CSTUN75B-R'):
            self.assertEqual(self.same(code), (code, None))

    def test_one_spelling_per_part(self):
        for code in ('ckzj65-p', 'CKZJ-65-P', 'CKZJ 65-P'):
            self.assertEqual(self.same(code), ('CKZJ65-P', None))
        self.assertEqual(self.same('cstuns-75b-r'), ('CSTUNS75B-R', None))

    def test_valid_codes_read_the_same(self):
        for code in VALID:
            self.assertEqual(self.same(code), (code, None))

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertEqual(len(lines), 22)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_the_first_template_wins(self):
        self.assertIsNone(self.same('CSTUNS-X')[0])
        self.assertIsNone(self.same('CLTUNS---N')[0])

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(3140)
        kinds = [*cat.TYPES, *cat.NOT_MODELED, 'ckzj']
        sizes = ['40', '50', '65', '75', '80', '100', '050', '50A', '50b', '75B', '65C', '90', 'A', '']
        for _ in range(3000):
            code = (rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice(sizes) + rng.choice(['-', '-', '-', '', '--'])
                    + rng.choice(['H', 'P', 'N', 'D', 'R', 'h', 'X', 'PN', '', 'P-X']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-S0.A ') + code[at:]]).strip()
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in VALID:
            self.assertEqual(registry.find(code).id, ID)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [])
            names = [c['params']['name'] for c in recipe(design) if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            self.assertLessEqual(len(names), 64)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('CKZK75-D', 'CSTUNS65B-R'):
            design = GEN.parse(code).design
            reply = READERS[design].parse(code)[0]
            v = reply['parameters']
            self.assertEqual(v['part_type'] + v['d_code'] + '-' + v['wheel_code'], code)

    def test_properties_state_the_text_values(self):
        props = READERS['plate-caster'].parse('CKZJ80-N')[0]['properties']
        self.assertEqual((props['wheel_color'], props['swivel_radius'], props['allowable_load']), ('black', '63 mm', '8000 N'))
        self.assertEqual(READERS['plate-caster'].parse('CKZJ75-N')[0]['properties']['wheel_color'], 'blue')
        self.assertEqual(READERS['plate-caster'].parse('CKZK50-H')[0]['properties']['swivel_radius'], 'none (fixed)')
        self.assertEqual(READERS['screw-caster'].parse('CSTUN50B-R')[0]['properties']['stud_thread'], 'M16 x 2')


if __name__ == '__main__':
    unittest.main()
