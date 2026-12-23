"""MISUMI T-shaped set screw shaft supports: the printed values, the check, the recipe rows and the two code readers."""
import json
import math
from pathlib import Path
import random
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from tests import rhai_reader

ID = 'misumi.shtb.set-screw-support'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['set-screw']
RECIPE = json.loads((GEN.dir / 'parametric/set-screw/set-screw.recipe.json').read_text())['commands']

# 2019 US p.306, typed from the page a second time, one line per D.
# D: listed H (parentheses: not with a dowel hole), configurable range, L, H1-H, T, S, W, M, L1, d, Q, l1
STANDARD = """
3|10 15 20|10-20|26|5|8|4|10|3|18|3.5|-|-
4|10 15 20|10-20|26|6|8|4|10|3|18|3.5|-|-
5|15 20 25|15-25|26|7|8|4|10|3|18|3.5|-|-
6|15 20 25|15-25|26|8|8|4|10|3|18|3.5|-|-
8|(10) 15 20 25 30 40|10-40|42|9|10|6|18|4|30|4.5|4|5
10|(10) 15 20 25 30 40|15-40|42|10|10|6|18|4|30|4.5|4|5
12|(10) 15 20 25 30 40|15-40|42|11|10|6|18|4|30|4.5|4|5
13|20 25 30 40|15-40|42|12|10|6|18|4|30|4.5|4|5
15|(15) 20 25 30 40|15-40|54|15|10|6|30|4|42|4.5|4|5
16|(15) 20 25 30 40|15-40|54|15|10|6|30|4|42|4.5|4|5
18|25 30 40 50 60|25-60|67|18|16|8|35|6|50|6.6|5|7
20|(15) 20 25 30 40 50 60|20-60|67|18|16|8|35|6|50|6.6|5|7
25|(20) 25 30 40 50 60|25-60|67|20|16|8|35|6|50|6.6|5|7
30|(20) 25 30 40 50 60|25-60|85|23|20|10|45|6|65|9|5|7
35|(25) 30 50 60|30-60|85|25|20|10|45|6|65|9|5|7
40|(25) 30 40 60 80|30-80|100|30|20|10|60|6|80|9|5|7
50||40-80|125|38|20|15|75|6|100|14|5|7
"""
# D: listed H, L, H1-H, T, S, W, M, L1, d
WIDE = """
8|10 15 20 25 30 40|42|9|15|6|18|6|30|6.6
10|10 15 20 25 30 40 50 60|42|10|15|6|18|6|30|6.6
12|10 15 20 25 30 40 50 60|42|11|18|6|18|6|30|6.6
13|15 20 25 30 40 50 60|42|12|18|6|18|6|30|6.6
15|15 20 25 30 40 50 60|54|15|20|6|30|6|42|6.6
16|15 20 25 30 40 50 60|54|15|20|6|30|6|42|6.6
20|20 25 30 40 50 60 80|67|18|25|8|35|8|50|9
25|20 25 30 40 50 60 80|67|20|30|8|35|8|50|9
30|25 30 40 50 60 80|85|23|35|10|45|8|65|6.6
35|25 30 40 50 60 80|85|25|35|10|45|8|65|6.6
40|30 40 50 60 80|100|30|40|10|60|8|80|9
50|40 50 60 80|125|38|50|15|75|8|100|11
"""


def typed(text):
    return {line.split('|')[0]: line.split('|')[1:] for line in text.strip().splitlines()}


STD, WID = typed(STANDARD), typed(WIDE)
PILOT = {3: 2.5, 4: 3.3, 6: 5.0, 8: 6.8}
TYPES = ('SHTB SHTM SHTS SHTA SHTBH SHTMH SHTSH SHTAH SHTBK SHTMK SHTSK SHTBN SHTMN SHTSN').split()


def offered(typ, d):
    """The listed H of a code, from the second typing."""
    if typ.endswith('N'):
        return WID[d][0].split() if d in WID else []
    if d not in STD or (typ.endswith('K') and not 8 <= int(d) <= 40):
        return []
    words = STD[d][0].split()
    if typ.endswith('K'):
        return [w for w in words if '(' not in w]
    return [w.strip('()') for w in words]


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


def named(command):
    return [c['params'] for c in RECIPE if c['command'] == command]


def defaults():
    return {p['name']: float(p['expression']) for p in named('parameters.add') if p['unit'] != 'text'}


ROWS = {p['name']: p['values'] for p in named('config.row')}


def parameters(code):
    """-> (parameter values, suppressed features) of the inserted part, as the reader and the row give them."""
    reply = READER.parse(code)[0]
    row = ROWS[reply['configuration']]
    values = defaults() | {k[6:]: float(v) for k, v in row.items() if k.startswith('param:')}
    values |= {k: float(v) for k, v in reply['parameters'].items() if k in values}
    return values, {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}


def saddle(r, big, steps=600):
    """Integral of the bore wall's height over the drill's circle, in polar coordinates."""
    total = 0.0
    for i in range(steps):
        rho = r * (i + .5) / steps
        for j in range(steps // 4):
            angle = 2 * math.pi * (j + .5) / (steps // 4)
            total += math.sqrt(big * big - (rho * math.sin(angle)) ** 2) * rho
    return total * (r / steps) * (2 * math.pi / (steps // 4))


SADDLES = {}


def built(values, off):
    """CALCULATED replies of inspect.measure, model.faces and model.threads for the recipe's boxes and cylinders. SolidCraft did not make them."""
    at = lambda v: float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}}, values)
    boxes, holes, threads = {}, {}, []
    for command in RECIPE:
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind == 'solid.box':
            corner, size = [at(v) for v in p['corner']], [at(p[k]) for k in ('length', 'width', 'height')]
            boxes[p['name']] = corner, [c + s for c, s in zip(corner, size)]
        elif kind == 'solid.cylinder':
            base, r = [at(v) for v in p['base']], at(p['diameter']) / 2
            if p['axis'] == 'X':
                by, bz, br = base[1], base[2], r
            else:
                holes[p['name']] = (base[0], base[1], base[2], base[2] + at(p['height']), r)
        elif kind == 'solid.thread':
            x, y, _, _, r = holes[p['name'].replace('Thread', 'Bore')]
            top = boxes['SupportBlock'][1][2]
            low = bz + math.sqrt(br * br - r * r)
            threads.append({'designation': p['designation'], 'axis': [0, 0, 1], 'axis_point': [x, y, -1], 'start': low + 1, 'end': top + 1})
    (x0, y0, z0), (x1, y1, z1) = boxes['SupportBlock']
    thick, faces = x1 - x0, []
    flat = lambda x, y, z, normal, area: faces.append({'plane_normal': normal, 'centroid': [x, y, z], 'area': area})
    left, right = boxes['LeftShoulder'], boxes['RightShoulder']
    stem = max(left[1][1], y0), min(right[0][1], y1)
    ledge = left[0][2], right[0][2]
    volume = thick * (y1 - y0) * (z1 - z0) - thick * ((stem[0] - y0) * (z1 - ledge[0]) + (y1 - stem[1]) * (z1 - ledge[1]))
    volume -= math.pi * br * br * thick
    faces.append({'cylinder': {'origin': [-1, by, bz], 'axis': [1, 0, 0], 'radius': br}})
    mounting = [h for n, h in holes.items() if n.startswith('MountHole')]
    screws = [h for n, h in holes.items() if n.startswith('TopBore')]
    dowel = holes.get('DowelHole')
    for x, y, a, b, r in holes.values():
        faces.append({'cylinder': {'origin': [x, y, a], 'axis': [0, 0, 1], 'radius': r}})
    for sign, edge, z in ((-1, stem[0], ledge[0]), (1, stem[1], ledge[1])):
        outer = y1 if sign > 0 else y0
        inside = [h for h in mounting if h[1] * sign > 0]
        flat(thick / 2, (outer + edge) / 2, z, [0, 0, 1], thick * abs(outer - edge) - sum(math.pi * h[4] ** 2 for h in inside))
        flat(thick / 2, edge, (z + z1) / 2, [0, sign, 0], thick * (z1 - z))
        flat(thick / 2, outer, z / 2, [0, sign, 0], thick * (z - z0))
    for h in mounting:
        volume -= math.pi * h[4] ** 2 * (min(h[3], ledge[0]) - z0)
    under = thick * (y1 - y0) - sum(math.pi * h[4] ** 2 for h in mounting)
    if dowel:
        x, y, a, b, r = dowel
        under -= math.pi * r * r
        volume -= math.pi * r * r * (b - z0)
        flat(x, y, b, [0, 0, -1], math.pi * r * r)
    flat(thick / 2, (y0 + y1) / 2, z0, [0, 0, -1], under)
    flat(thick / 2, (stem[0] + stem[1]) / 2, z1, [0, 0, 1], thick * (stem[1] - stem[0]) - sum(math.pi * h[4] ** 2 for h in screws))
    for x, y, a, b, r in screws:
        key = (r, br)
        SADDLES.setdefault(key, saddle(r, br))
        volume -= math.pi * r * r * (z1 - bz) - SADDLES[key]
    measured = {'name': 'Shaft support', 'closed': True, 'volume_mm3': volume, 'bbox': {'min': [x0, y0, z0], 'max': [x1, y1, z1]}}
    return {'bodies': [measured]}, faces, threads


def failed(code, replies):
    return [r[1] for r in checker.evaluate(GEN.parse(code), *replies).rows if not r[0]]


def flipped(replies, top):
    """The part upside down."""
    measured, faces, threads = json.loads(json.dumps(replies))
    turn = lambda p: [p[0], p[1], top - p[2]]
    body = measured['bodies'][0]
    a, b = turn(body['bbox']['min']), turn(body['bbox']['max'])
    body['bbox'] = {'min': [min(p) for p in zip(a, b)], 'max': [max(p) for p in zip(a, b)]}
    for face in faces:
        if 'cylinder' in face:
            face['cylinder']['origin'] = turn(face['cylinder']['origin'])
        else:
            n = face['plane_normal']
            face['centroid'], face['plane_normal'] = turn(face['centroid']), [n[0], n[1], -n[2]]
    for thread in threads:
        thread['axis_point'], thread['axis'] = turn(thread['axis_point']), [0, 0, -1]
    return measured, faces, threads


SAMPLES = ('SHTB3-10', 'SHTBH12-27.5', 'SHTAH50-80', 'SHTBK8-15', 'SHTSK40-30', 'SHTBN10-25', 'SHTSN30-40', 'SHTMN50-60')


class Printed(unittest.TestCase):
    def test_standard_table(self):
        self.assertEqual(list(cat.STANDARD), list(STD))
        for d, (heights, span, *numbers) in STD.items():
            row = cat.STANDARD[d]
            words = heights.split()
            self.assertEqual(cat.printed(row['heights']), [w.strip('()') for w in words], d)
            self.assertEqual(cat.printed(row['heights_no_dowel']), [w.strip('()') for w in words if '(' in w], d)
            self.assertEqual((row['h_min'], row['h_max']), tuple(int(v) for v in span.split('-')), d)
            got = [row[k] for k in ('L', 'H1_less_H', 'T', 'S', 'W', 'M', 'L1', 'd', 'Q', 'l1')]
            self.assertEqual(got, [None if v == '-' else float(v) for v in numbers], d)

    def test_wide_table(self):
        self.assertEqual(list(cat.WIDE), list(WID))
        for d, (heights, *numbers) in WID.items():
            row = cat.WIDE[d]
            self.assertEqual(cat.printed(row['heights']), heights.split(), d)
            self.assertEqual([row[k] for k in ('L', 'H1_less_H', 'T', 'S', 'W', 'M', 'L1', 'd')], [float(v) for v in numbers], d)
            self.assertEqual((row['screws'], row['holes']), (1, 2) if int(d) <= 25 else (2, 4), d)

    def test_types(self):
        self.assertEqual(sorted(cat.TYPES), sorted(TYPES))
        for typ, kind in cat.TYPES.items():
            material = {'B': '1045 carbon steel or equivalent', 'M': '1045 carbon steel or equivalent', 'S': '304 stainless steel',
                        'A': 'aluminum alloy 6000 series'}[typ[3]]
            surface = {'B': 'black oxide', 'M': 'electroless nickel plating', 'S': 'none printed', 'A': 'clear anodize'}[typ[3]]
            self.assertEqual((kind['material'], kind['surface']), (material, surface), typ)
        self.assertEqual(cat.TYPES['SHTBN']['accessories'], '1 hex socket head cap screw; 2 screws for D 30 to 50')

    def test_tap_drill_is_the_size_less_the_coarse_pitch(self):
        for size, row in cat.THREADS.items():
            self.assertLess(abs(float(size) - row['pitch'] - row['pilot']), .051)


class Shape(unittest.TestCase):
    def test_every_row_switches_its_own_screws_holes_and_dowel(self):
        self.assertEqual(list(ROWS), [*STD, *('K' + d for d in STD if 8 <= int(d) <= 40), *('W' + d for d in WID)])
        for name, row in ROWS.items():
            d = name.lstrip('KW')
            wide = name.startswith('W')
            m = int(WID[d][6] if wide else STD[d][7])
            two = wide and int(d) >= 30
            made = {k[9:] for k, v in row.items() if k.startswith('suppress:') and not v}
            want = {f'TopBore{m}A', f'TopThread{m}A'}
            if two:
                want |= {'TopBore8B', 'TopThread8B', 'MountHoleLeftB', 'MountHoleRightB'}
            if name.startswith('K'):
                want.add('DowelHole')
            self.assertEqual(made, want, name)

    def test_threads_are_picked_on_a_bore_that_exists(self):
        values = defaults()
        at = lambda v: float(v) if not isinstance(v, str) else eval(v, {'__builtins__': {}}, values)
        made = {}
        for command in RECIPE:
            p = command['params']
            if command['command'] == 'solid.cylinder':
                made[p['name']] = p
            elif command['command'] == 'timeline.suppress':
                made.pop(p['feature'], None)
            elif command['command'] == 'solid.thread':
                with self.subTest(thread=p['name']):
                    bore = made[p['name'].replace('Thread', 'Bore')]
                    x, y, z = p['faces'][0]['point']
                    r = at(bore['diameter']) / 2
                    self.assertEqual(r * 2, PILOT[int(p['designation'][1:])])
                    self.assertAlmostEqual(math.hypot(x - at(bore['base'][0]), y - at(bore['base'][1])), r)
                    self.assertTrue(values['height'] + values['shaft_d'] / 2 < z < values['height'] + values['top_h'])
                    # Only down to the shaft bore: from D 18 up the dowel hole below has the same axis and diameter, and SolidCraft
                    # before 0.70 ran a thread over the full wall on into it.
                    self.assertEqual(p['extent'], 'length')
                    self.assertAlmostEqual(at(p['length']), values['top_h'] - values['shaft_d'] / 2)
                    self.assertGreater(p['from'][2], 80 + 38)

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failed(line.code, built(*parameters(line.code))), [])

    def test_swapped_letters_fail(self):
        swaps = ['block_l hole_pitch', 'stem_w hole_pitch', 'flange_h top_h', 'height top_h', 'thickness shaft_d', 'mount_d dowel_d',
                 'thickness stem_w', 'dowel_d dowel_depth']
        for code in SAMPLES:
            values, off = parameters(code)
            for swap in swaps:
                a, b = swap.split()
                if values[a] != values[b] and ('dowel' not in swap.split()[1] or GEN.parse(code).dowel):
                    with self.subTest(code=code, swap=swap):
                        self.assertNotEqual(failed(code, built(values | {a: values[b], b: values[a]}, off)), [])

    def test_a_small_change_of_each_dimension_fails(self):
        rows = dict(shaft_d='D shaft bore', height='H mounting face', block_l='L left end', top_h='H1 mounting', thickness='T front face',
                    flange_h='S left', stem_w='W left side', hole_pitch='L1 / 2', mount_d=': d', station_x='/ ',
                    dowel_d='dowel hole: Q', dowel_depth='dowel hole: l1')
        for code in SAMPLES:
            values, off = parameters(code)
            for name, row in rows.items():
                if name.startswith('dowel') and not GEN.parse(code).dowel:
                    continue
                with self.subTest(code=code, parameter=name):
                    self.assertIn(row, ' '.join(failed(code, built(values | {name: values[name] + .1}, off))))

    def test_upside_down_fails(self):
        for code in SAMPLES:
            part = GEN.parse(code)
            replies = built(*parameters(code))
            top = part.height + part.spec['H1_less_H']
            wrong = failed(code, flipped(replies, top))
            if part.height * 2 != top:                       # SHTSK40-30 has its bore halfway up
                self.assertIn('H mounting face to the bore axis', wrong)
            self.assertIn('left flange: top face area', wrong)

    def test_missing_or_extra_features_fail(self):
        for code in SAMPLES:
            values, off = parameters(code)
            measured, faces, threads = built(values, off)
            self.assertIn('threads in all', failed(code, (measured, faces, threads[:-1])))
            self.assertTrue(failed(code, (measured, faces, [dict(t, designation='M5') for t in threads])))
            other = off ^ {'DowelHole'}
            self.assertTrue(any('dowel' in row for row in failed(code, built(values, other))), code)
        for code in ('SHTSN30-40', 'SHTMN50-60'):
            values, off = parameters(code)
            wrong = ' '.join(failed(code, built(values, off | {'TopBore8B', 'TopThread8B', 'MountHoleLeftB', 'MountHoleRightB'})))
            self.assertIn('front set screw', wrong)
            self.assertIn('mounting holes in the flange', wrong)

    def test_the_dowel_place_along_t_is_a_gap_and_never_a_pass(self):
        rows = checker.evaluate(GEN.parse('SHTBK8-15'), *built(*parameters('SHTBK8-15'))).rows
        self.assertEqual([r[0] for r in rows if r[1] == 'dowel hole: place along T'], [checker.GAP])


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        for code in ('SHTB8-25', 'SHTMH15-25.6', 'SHTBN35-50'):
            self.assertEqual(self.same(code), (code, None))

    def test_exactly_the_printed_heights_are_accepted(self):
        for typ in TYPES:
            for n in range(2, 52):
                d = str(n)
                for h in (10, 15, 20, 25, 30, 40, 50, 60, 70, 80, 90):
                    if typ.endswith('H'):
                        low, high = [int(v) for v in STD[d][1].split('-')] if d in STD else (1, 0)
                        want = low <= h <= high
                    else:
                        want = str(h) in offered(typ, d)
                    self.assertEqual(self.same(f'{typ}{d}-{h}')[1] is None, want, f'{typ}{d}-{h}')

    def test_configurable_ends_and_steps(self):
        for d, (_, span, *_) in STD.items():
            low, high = [int(v) for v in span.split('-')]
            for h, want in ((f'{low}', True), (f'{low}.0', True), (f'{low - 1}.9', False), (f'{high}', True), (f'{high}.1', False),
                            (f'{low}.55', False), (f'0{low}', False)):
                self.assertEqual(self.same(f'SHTBH{d}-{h}')[1] is None, want, f'SHTBH{d}-{h}')

    def test_refusals_name_the_right_code(self):
        for code, right in (('SHTB35-40', 'SHTBH35-40'), ('SHTB50-40', 'SHTBH50-40'), ('SHTB12-25.0', 'SHTB12-25'), ('SHTBH10-10', 'SHTB10-10'),
                            ('SHTBK8-10', 'SHTB8-10'), ('SHTBK6-15', 'SHTB6-15'), ('SHTB12-27', 'SHTBH12-27')):
            self.assertTrue(self.same(code)[1].endswith(f'order {right}'), code)
            self.assertIsNone(self.same(right)[1])
        for code in ('SHTBN8-50', 'SHTBK35-40', 'SHTBH12-40.1', 'SHTB50-30'):
            self.assertNotIn('order', self.same(code)[1])
        for typ, row in cat.NOT_PRINTED.items():
            self.assertIn(f"nearest: {row['nearest']} ", self.same(f'{typ}10-25')[1])
            self.assertIn(row['nearest'], cat.TYPES)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 20)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_size_row_has_a_sample(self):
        got = {GEN.parse(l.code).row for l in GEN.codes() if l.valid}
        self.assertEqual(got, set(ROWS))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(306)
        kinds = [*cat.TYPES, *cat.NOT_PRINTED, 'shtbn', 'SHT', 'SHTBT', 'SHTX']
        for _ in range(1500):
            code = (rng.choice(kinds) + rng.choice(['', '', '', '-', ' ', '.', '--']) + rng.choice(['3', '8', '10', '16', '20', '50', '9', '010', '400', ''])
                    + rng.choice(['-', '-', '-', '', '--', '.']) + rng.choice(['10', '15', '25', '30', '27.5', '25.0', '31.55', '40', '040', '.5', '5.', '0', '']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-BN0.7') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template') or 'ordering code' in str(theirs[1]):      # not a code to either reader, whatever it quotes
                self.assertIsNotNone(ours[1], code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_codes_belong_to_this_generator_alone(self):
        for code in ('SHTB8-25', 'SHTSN40-60', 'SHTMH20-41.5', 'SHTBK8-20'):
            self.assertEqual(registry.find(code).id, ID)
        for code in ('SHSTB8-25', 'SHTCT20-30'):
            self.assertEqual(rhai_reader.read(GEN.dir, code), (None, 'no template'))
        for code in ('SHTBT10-20', 'SHTBX8-25'):      # other families that begin with these letters
            self.assertEqual(self.same(code), (None, f'`{code}` is not a {cat.NAME} ordering code'))
            self.assertEqual(GEN.matches(code), [])


if __name__ == '__main__':
    unittest.main()
