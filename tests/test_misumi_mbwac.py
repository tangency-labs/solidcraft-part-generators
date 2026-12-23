"""MISUMI round belt pulleys and idlers, double groove: the printed values, the two code readers and the check on what the recipes draw."""
import json
import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from tests import rhai_reader

ID = 'misumi.mbwac.round-belt-pulley'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {d: json.loads((GEN.dir / f'parametric/{d}/{d}.recipe.json').read_text())['commands'] for d in ('pulley', 'idler')}

# 2019 US p.1330, typed from the page a second time: P.D., R, bore range, S, D, D1, D2, L, l, B, M.
PULLEYS = '''
15 1.1 3 8 4 12 17 13 14 3 5.8 M3 | 20 1.1 4 10 4 16 22 18 14 3 5.8 M3 | 30 1.1 4 12 4 20 32 28 14 3 5.8 M3
20 1.6 3 10 5 16 22 17 16 3 5.8 M3 | 30 1.6 5 12 5 20 32 27 16 3 5.8 M3 | 40 1.6 5 12 5 20 42 37 16 3 5.8 M3 | 45 1.6 5 20 5 30 47 42 16 3 5.8 M3
23 2.1 5 12 6 20 25 19 18 3 5.8 M3 | 28 2.1 5 12 6 20 30 24 18 3 5.8 M3 | 30 2.1 5 12 6 20 32 26 18 3 5.8 M3 | 40 2.1 5 12 6 20 42 36 18 3 5.8 M3
45 2.1 5 18 6 25 47 41 20 4 7.8 M4 | 48 2.1 5 20 6 30 50 44 20 4 7.8 M4
28 2.6 5 12 7 20 30 23 20 3 5.8 M3 | 40 2.6 5 20 7 30 42 35 22 4 7.8 M4 | 50 2.6 5 20 7 30 52 45 22 4 7.8 M4
28 3.1 5 12 8 22 30 22 22 3 5.8 M3 | 38 3.1 5 20 8 30 40 32 24 4 7.8 M4 | 48 3.1 5 20 8 30 50 42 24 4 7.8 M4 | 50 3.1 5 20 8 30 52 44 24 4 7.8 M4
60 3.1 5 20 8 30 62 54 24 4 7.8 M4 | 75 3.1 5 20 8 30 77 69 24 4 7.8 M4 | 100 3.1 5 20 8 30 102 94 24 4 7.8 M4
50 4.1 5 20 10 30 52 42 30 5 9.8 M5 | 60 4.1 5 20 10 30 62 52 30 5 9.8 M5 | 100 4.1 5 20 10 30 102 92 30 5 9.8 M5
60 5.1 5 20 12 34 62 50 34 5 9.8 M5 | 100 5.1 5 20 12 34 102 90 34 5 9.8 M5 | 140 5.1 5 20 12 34 142 130 34 5 9.8 M5'''
# p.1331: P.D., R, S, d, P, dh, D, D1, T, B, C, bearing.
IDLERS = '''
15 1.1 4 3 10 8 17 13 9 4 2.5 623ZZ | 20 1.1 4 4 13 11 22 18 10 5 2.5 624ZZ | 30 1.1 4 6 19 16 32 28 11 6 2.5 626ZZ
20 1.6 5 4 13 11 22 17 11 5 3 624ZZ | 30 1.6 5 6 19 16 32 27 11 6 2.5 626ZZ | 40 1.6 5 10 26 23 42 37 14 8 3 6000ZZ | 45 1.6 5 10 26 23 47 42 14 8 3 6000ZZ
23 2.1 6 6 15 13 25 19 13 5 4 696ZZ | 28 2.1 6 6 19 16 30 24 13 6 3.5 626ZZ | 30 2.1 6 6 19 16 32 26 13 6 3.5 626ZZ
40 2.1 6 10 26 23 42 36 14 8 3 6000ZZ | 45 2.1 6 10 26 23 47 41 14 8 3 6000ZZ | 48 2.1 6 10 26 23 50 44 14 8 3 6000ZZ
28 2.6 7 8 19 16 30 23 15 6 4.5 698ZZ | 40 2.6 7 10 26 23 42 35 16 8 4 6000ZZ | 50 2.6 7 12 32 27 52 45 16 10 3 6201ZZ
28 3.1 8 6 19 16 30 22 17 6 5.5 626ZZ | 38 3.1 8 10 26 23 40 32 18 8 5 6000ZZ | 48 3.1 8 10 26 23 50 42 18 8 5 6000ZZ
50 3.1 8 12 32 27 52 44 18 10 4 6201ZZ | 60 3.1 8 12 32 27 62 54 18 10 4 6201ZZ | 75 3.1 8 12 32 27 77 69 18 10 4 6201ZZ | 100 3.1 8 12 32 27 102 94 18 10 4 6201ZZ
50 4.1 10 12 32 27 52 42 21 10 5.5 6201ZZ | 60 4.1 10 12 32 27 62 52 21 10 5.5 6201ZZ | 100 4.1 10 15 35 30 102 92 21 11 5 6202ZZ
60 5.1 12 15 35 30 62 50 25 11 7 6202ZZ | 100 5.1 12 15 35 30 102 90 25 11 7 6202ZZ | 140 5.1 12 15 35 30 142 130 25 11 7 6202ZZ'''
CUT = {'1.1': .8, '1.6': 1.2, '2.1': 1.6, '2.6': 1.8}


def typed(text):
    return [row.split() for line in text.strip().splitlines() for row in line.split('|')]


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


def every_code():
    for typ in ('MBWAC', 'MBWS'):
        for pd, r, low, high, *_ in typed(PULLEYS):
            for bore in range(int(low), int(high) + 1):
                yield f'{typ}{pd}-{r}-P{bore}'
                if r in CUT:
                    yield f'{typ}{pd}-{r}-P{bore}-DC'
    for typ in ('MBXAC', 'MBXS'):
        for pd, r, *_ in typed(IDLERS):
            yield f'{typ}{pd}-{r}'
            if r in CUT:
                yield f'{typ}{pd}-{r}-DC'


CODES = [c.code for c in GEN.codes() if c.valid]


def value(expression, names):
    if not isinstance(expression, str):
        return float(expression)
    return float(eval(expression, {'__builtins__': {}}, names))


def parameters(code):
    """The numbers SolidCraft has after the reader: defaults, then the row, then the reader's own values."""
    design = GEN.parse(code).design
    reply = READERS[design].parse(code)[0]
    names = {c['params']['name']: c['params']['expression'] for c in RECIPES[design]
             if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
    row = next(c['params'] for c in RECIPES[design] if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    for source in ({k.removeprefix('param:'): v for k, v in row['values'].items()}, reply['parameters']):
        names.update({k: v for k, v in source.items() if k in names})
    return design, {k: float(v) for k, v in names.items()}


def holds(condition, names):
    if condition['type'] == 'not':
        return not holds(condition['condition'], names)
    if condition['type'] == 'all':
        return all(holds(c, names) for c in condition['conditions'])
    assert condition['operator'] == 'ge'
    return names[condition['parameter']] >= float(condition['expression'])


def ring(r, x):
    """A closed edge as SolidCraft gives it: start and end are one point, mid is opposite."""
    return {'start': [x, r, 0], 'mid': [x, -r, 0], 'end': [x, r, 0]}


def cylinder(diameter, axis, origin, centroid):
    return {'surface_type': 'cylinder', 'cylinder': {'radius': diameter / 2, 'origin': list(origin), 'axis': [float(i == axis) for i in range(3)]},
            'centroid': list(centroid)}


def built(code, **change):
    """What SolidCraft would measure on the features of the recipe with the reader's values, as far as the check reads it."""
    design, n = parameters(code)
    n.update(change)
    off = {r['effect']['feature'] for c in RECIPES[design] if c['command'] == 'config.rule' for r in c['params']['rules']
           if r['effect']['value'] and holds(r['condition'], n)}
    solids, grooves, radial, threads = {}, [], [], []
    for command in RECIPES[design]:
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind == 'solid.cylinder':
            axis = 'XYZ'.index(p['axis'])
            base = [value(v, n) for v in p['base']]
            solids[p['name']] = (value(p['diameter'], n), base[axis], base[axis] + value(p['height'], n))
            if axis:
                radial.append((axis, base, base[axis] + value(p['height'], n), solids[p['name']][0]))
        elif kind == 'sketch.arc.three_point':
            grooves.append([[value(v, n) for v in p[k]] for k in ('start', 'through', 'end')])
        elif kind == 'solid.thread':
            axis = 2 if p['name'].endswith('Up') else 1
            sense = math.copysign(1, p['from'][axis])
            at = n['total_l'] - n['screw_l']
            threads.append({'designation': p['designation'], 'axis': [float(i == axis) for i in range(3)], 'axis_point': [at, 0, 0],
                            'start': sense * n['hub_d'] / 2, 'end': sense * (n['hub_d'] / 2 - value(p['length'], n))})
    rim, _, disk = solids['Disk']
    rings, faces = [ring(rim / 2, 0), ring(rim / 2, disk)], []
    for (hi, top), (mid, low), (lo, _) in grooves:
        radius = top - low
        assert abs((hi - lo) / 2 - radius) < 1e-9 and abs((hi + lo) / 2 - mid) < 1e-9      # a half circle that meets the straight walls
        rings += [ring(rim / 2, lo), ring(rim / 2, hi), ring(top, lo), ring(top, hi)]
        faces.append({'surface_type': 'torus', 'centroid': [mid, 0, 0], 'area': 2 * math.pi * (math.pi * radius * top - 2 * radius ** 2)})
    faces.append(cylinder(rim, 0, [0, 0, 0], [.5, 0, 0]))
    main = {'min': [0, -rim / 2, -rim / 2], 'max': [disk, rim / 2, rim / 2]}
    if design == 'pulley':
        hub, start, end = solids['Hub']
        bore = solids['ShaftBore'][0]
        main['max'][0] = end
        rings += [ring(hub / 2, start), ring(hub / 2, end), ring(bore / 2, 0), ring(bore / 2, end)]
        faces += [cylinder(hub, 0, [0, 0, 0], [(start + end) / 2, 0, 0]), cylinder(bore, 0, [0, 0, 0], [end / 2, 0, 0])]
        for axis, base, far, dia in radial:
            low, high = max(base[axis], -hub / 2), min(far, hub / 2)
            centroid = list(base)
            centroid[axis] = (low + high) / 2
            faces.append(cylinder(dia, axis, base, centroid))
            # the curves where the drill meets hub and bore look like circles from two opposite points
            for r in (hub / 2, bore / 2):
                rings.append({'start': [base[0], dia / 2, r], 'mid': [base[0], -dia / 2, r], 'end': [base[0], dia / 2, r]})
                rings.append(ring(r, base[0]))
        return {'bodies': [{'name': 'Main', 'closed': True, 'bbox': main}]}, {'Main': faces}, {'Main': rings}, threads
    opening, (seat, _, shoulder) = solids['Opening'][0], solids['BearingSeat']
    outer, left, right = solids['BearingRing']
    rings += [ring(seat / 2, 0), ring(seat / 2, shoulder), ring(opening / 2, shoulder), ring(opening / 2, disk)]
    faces += [cylinder(seat, 0, [0, 0, 0], [1, 0, 0]), cylinder(opening, 0, [0, 0, 0], [disk - 1, 0, 0])]
    bearing = {'min': [left, -outer / 2, -outer / 2], 'max': [right, outer / 2, outer / 2]}
    bodies = [{'name': 'Main', 'closed': True, 'bbox': main}, {'name': 'Bearing', 'closed': True, 'bbox': bearing}]
    own = [cylinder(outer, 0, [0, 0, 0], [left, 0, 0]), cylinder(solids['BearingBore'][0], 0, [0, 0, 0], [left, 0, 0])]
    return {'bodies': bodies}, {'Main': faces, 'Bearing': own}, {'Main': rings, 'Bearing': []}, threads


def failed(code, reply=None, part=None):
    rows = checker.evaluate(part or GEN.parse(code), *(reply or built(code)))
    return [r[1] for r in rows.rows if r[0] is False]


def mirrored(reply, axis):
    """The mirror image; along X it is put back to x >= 0."""
    measurement, faces, edges, threads = json.loads(json.dumps(reply))
    main = next(b for b in measurement['bodies'] if b['name'] == 'Main')['bbox']
    shift = main['max'][0] if axis == 0 else 0

    def turn(p):
        p[axis] = shift - p[axis]
    for body in measurement['bodies']:
        lo, hi = body['bbox']['min'], body['bbox']['max']
        lo[axis], hi[axis] = shift - hi[axis], shift - lo[axis]
    for face in (f for fs in faces.values() for f in fs):
        turn(face['centroid'])
        if 'cylinder' in face:
            turn(face['cylinder']['origin'])
    for edge in (e for es in edges.values() for e in es):
        for key in ('start', 'mid', 'end'):
            turn(edge[key])
    for thread in threads:
        turn(thread['axis_point'])
        thread['axis'][axis] *= -1
    return measurement, faces, edges, threads


class Printed(unittest.TestCase):
    def test_every_table_cell(self):
        columns = ('PD', 'R', 'bore_min', 'bore_max', 'S', 'D', 'D1', 'D2', 'L', 'l', 'B', 'M')
        self.assertEqual([[r[c] for c in columns] for r in cat.SIZES['pulley'].values()], typed(PULLEYS))
        columns = ('PD', 'R', 'S', 'd', 'P', 'dh', 'D', 'D1', 'T', 'B', 'C', 'bearing')
        self.assertEqual([[r[c] for c in columns] for r in cat.SIZES['idler'].values()], typed(IDLERS))
        self.assertEqual((len(typed(PULLEYS)), len(typed(IDLERS))), (29, 29))

    def test_the_sums_of_the_drawings(self):
        for r in cat.SIZES['pulley'].values():
            v = {k: float(r[k]) for k in ('PD', 'R', 'S', 'D1', 'D2', 'L', 'B')}
            self.assertAlmostEqual(v['L'], 1 + 1.8 + 1 + 4 * v['R'] + v['B'], 9, r['key'])
            self.assertAlmostEqual(v['S'], 2 * v['R'] + 1.8, 9, r['key'])
            self.assertAlmostEqual(v['D2'] / 2 + v['R'], v['PD'] / 2 + .1, 9, r['key'])
        for r in cat.SIZES['idler'].values():
            v = {k: float(r[k]) for k in ('PD', 'R', 'S', 'D', 'D1', 'T', 'B', 'C')}
            self.assertAlmostEqual(v['T'], v['B'] + 2 * v['C'], 9, r['key'])
            self.assertAlmostEqual(v['D1'] / 2 + v['R'], v['PD'] / 2 + .1, 9, r['key'])

    def test_belt_screw_and_cut(self):
        belts = {'1.1': '2', '1.6': '3', '2.1': '4', '2.6': '5', '3.1': '6', '4.1': '8', '5.1': '10'}
        for design in ('pulley', 'idler'):
            for r in cat.SIZES[design].values():
                self.assertEqual(r['belt'], belts[r['R']], r['key'])
                want = round(float(r['PD']) + CUT[r['R']], 6) if r['R'] in CUT else None
                self.assertEqual(cat.cut_diameter(design, r), want, r['key'])
        self.assertEqual({(r['M'], r['screw_length']) for r in cat.SIZES['pulley'].values()}, {('M3', '3'), ('M4', '3'), ('M5', '4')})
        self.assertEqual(cat.DRAWING, {'rim': 1, 'land': 1.8, 'above': .1})

    def test_the_same_letter_is_another_feature_on_the_idler(self):
        pulley, idler = GEN.parse('MBWAC40-2.6-P8'), GEN.parse('MBXAC40-2.6')
        self.assertEqual((pulley.D, pulley.rim_d, pulley.root_d), (30, 42, 35))
        self.assertEqual((idler.rim_d, idler.root_d, idler.d), (42, 35, 10))


class Readers(unittest.TestCase):
    def refused(self, code, message):
        self.assertEqual(python(code), (None, message))
        self.assertEqual(solidcraft(code), (None, message))

    def test_every_offered_code(self):
        codes = list(every_code())
        self.assertEqual(len(codes), len(set(codes)))
        for code in codes:
            self.assertEqual(python(code), (code, None))
            self.assertEqual(solidcraft(code), (code, None))
        for loose in ('mbws30-1.6-p5', 'MBWS 30-1.6-P5'):
            self.assertEqual((python(loose), solidcraft(loose)), (('MBWS30-1.6-P5', None),) * 2)

    def test_one_step_outside_every_bore_range(self):
        for pd, r, low, high, *_ in typed(PULLEYS):
            for bore in (int(low) - 1, int(high) + 1):
                self.refused(f'MBWAC{pd}-{r}-P{bore}', f'MBWAC{pd}-{r}-P{bore}: bore P{bore} is not offered for P.D. {pd} with R {r}; '
                             f'offered: P{low} to P{high} in 1 mm steps (2019 US catalog p.1330)')

    def test_every_other_pair_of_pitch_and_radius(self):
        offered = {(pd, r) for pd, r, *_ in typed(PULLEYS)}
        for pd in {p for p, _ in offered}:
            for r in {r for _, r in offered}:
                if (pd, r) not in offered:
                    for code in (f'MBWS{pd}-{r}-P5', f'MBXS{pd}-{r}'):
                        self.assertIn(f': P.D. {pd} is not listed for R {r}; listed: ', python(code)[1])
                        self.assertEqual(solidcraft(code), python(code))

    def test_refusals_of_codes_txt(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 25)
        for line in lines:
            code, reason = line[1:].split('  # ')
            if reason.startswith('is not a '):
                self.refused(code, f'`{code}` {reason}')
            else:
                self.refused(code, f'{code}: {reason}')

    def test_the_type_of_the_alteration_example_is_refused(self):
        self.refused('MBWA40-2.6-P8-DC', 'MBWA40-2.6-P8-DC: no table lists the type MBWA, only an alteration example prints it '
                                         '(2019 US catalog p.1330); did you mean MBWAC40-2.6-P8-DC?')
        self.refused('MBXA40-2.6-DC', 'MBXA40-2.6-DC: no table lists the type MBXA, only an alteration example prints it '
                                      '(2019 US catalog p.1331); did you mean MBXAC40-2.6-DC?')

    def test_dc_on_the_larger_radii(self):
        for r in ('3.1', '4.1', '5.1'):
            self.refused(f'MBXAC60-{r}-DC', f'MBXAC60-{r}-DC: DC is offered for R 1.1, 1.6, 2.1, 2.6 only (2019 US catalog p.1331); '
                                            f'without it the code is MBXAC60-{r}')

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1330)
        good = ['MBWAC30-1.6-P5', 'MBWS100-5.1-P20', 'MBWAC48-2.1-P12-DC', 'MBXAC15-1.1', 'MBXS28-2.6-DC', 'MBWA40-2.6-P8-DC', 'MBXA40-2.6']
        for _ in range(1200):
            code = rng.choice(good)
            for _ in range(rng.randint(1, 2)):
                at = rng.randrange(4, len(code) + 1)
                code = rng.choice([code[:at] + code[at + 1:], code[:at] + rng.choice('-P0.15 CD/') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a ', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in CODES:
            reader = READERS[GEN.parse(code).design]
            reply = reader.parse(code)[0]
            again = reader.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['part_type'] + again['code'], code)


class Check(unittest.TestCase):
    def test_what_the_recipes_draw_passes(self):
        for code in every_code():
            self.assertEqual(failed(code), [], code)

    def test_codes_txt_builds_every_size_and_type(self):
        self.assertLess(len(CODES), 150)
        parts = [GEN.parse(c) for c in CODES]
        self.assertEqual({(p.design, f'{p.PD:g}-{p.R:g}') for p in parts}, {(d, k) for d, rows in cat.SIZES.items() for k in rows})
        self.assertEqual({p.type for p in parts}, set(cat.TYPES))
        self.assertEqual({(p.design, p.R) for p in parts if p.dc}, {(d, float(r)) for d in cat.SIZES for r in CUT})

    def test_swapped_letters_fail(self):
        for code, pairs in (('MBWAC40-2.6-P8', (('D', 'rim_d'), ('rim_d', 'root_d'), ('PD', 'rim_d'), ('PD', 'root_d'), ('l', 'B'), ('L', 'B'),
                                                ('P', 'D'), ('S', 'R'))),
                            ('MBXAC40-2.6', (('rim_d', 'root_d'), ('PD', 'rim_d'), ('PD', 'root_d'), ('P', 'dh'), ('d', 'P'), ('d', 'dh'), ('B', 'C'),
                                             ('T', 'B'), ('S', 'R')))):
            for a, b in pairs:
                wrong, part = GEN.parse(code), GEN.parse(code)
                setattr(wrong, a, getattr(part, b))
                setattr(wrong, b, getattr(part, a))
                self.assertNotEqual(failed(code, part=wrong), [], (code, a, b))

    def test_every_wrong_value_fails(self):
        for code, names in (('MBWAC40-2.6-P8', 'bore rim_d root_d groove_r groove_s hub_d total_l hub_b screw_l rim_w'),
                            ('MBXAC40-2.6', 'rim_d root_d groove_r groove_s total_t seat_d opening_d bore_d bearing_b side_c')):
            _, n = parameters(code)
            for name in names.split():
                for by in (-.1, .1):
                    self.assertNotEqual(failed(code, built(code, **{name: n[name] + by})), [], (code, name, by))

    def test_wrong_thread_and_missing_cut_fail(self):
        self.assertIn('M thread toward +Z, up', failed('MBWAC40-2.6-P8', built('MBWAC40-2.6-P8', screw_m=5)))
        for cut, full in (('MBWAC40-2.6-P8-DC', 'MBWAC40-2.6-P8'), ('MBXAC40-2.6-DC', 'MBXAC40-2.6')):
            self.assertIn('DC cut outside diameter (Y)', failed(cut, built(full)))
            self.assertNotEqual(failed(full, built(cut)), [])

    def test_a_bottom_that_is_no_half_circle_fails(self):
        for factor in (.98, 1.02, 0):
            measurement, faces, edges, threads = built('MBWAC40-2.6-P8')
            for face in faces['Main']:
                if face['surface_type'] == 'torus':
                    face['area'] *= factor
            self.assertIn('D2 bottom of the left groove', failed('MBWAC40-2.6-P8', (measurement, faces, edges, threads)))

    def test_the_second_screw_hole_is_in_the_far_wall(self):
        # The side view is a section: the hole seen end-on stands in the far half, so it points away from the viewer (+Y).
        for code in ('MBWAC40-2.6-P8', 'MBWS15-1.1-P3', 'MBWS100-5.1-P20'):
            reply = built(code)
            holes = [f['centroid'] for f in reply[1]['Main'] if 'cylinder' in f and abs(f['cylinder']['axis'][1]) > .5]
            self.assertTrue(len(holes) == 1 and holes[0][1] > 0, holes)
            self.assertEqual([t for t in reply[3] if t['axis'][1] and t['axis'][1] * t['start'] < 0], [])
            self.assertEqual(failed(code, reply), [])
            self.assertIn('l set screw hole toward +Y, away from the viewer', failed(code, mirrored(reply, 1)))

    def test_mirror_images_fail(self):
        for code in ('MBWAC40-2.6-P8', 'MBWS15-1.1-P3', 'MBXAC40-2.6', 'MBXS15-1.1-DC'):
            self.assertNotEqual(failed(code, mirrored(built(code), 0)), [], code)
        for axis in (1, 2):                    # the screw holes point up and away from the viewer
            self.assertNotEqual(failed('MBWAC40-2.6-P8', mirrored(built('MBWAC40-2.6-P8'), axis)), [])

    def test_the_idler_grooves_are_centered_and_never_checked(self):
        for code in ('MBXAC40-1.6', 'MBXS28-3.1'):
            rows = checker.evaluate(GEN.parse(code), *built(code)).rows
            row = next(r for r in rows if r[1] == 'middle of the groove pair along T')
            self.assertEqual(row[0], 'GAP')
            self.assertAlmostEqual(float(row[3]), GEN.parse(code).T / 2, 3)

    def test_unprinted_values_are_gaps(self):
        for code, words in (('MBWAC40-2.6-P8', ('tap drill of M4', 'hub end chamfer', 'set screws')), ('MBXAC40-2.6', ('retaining ring', 'balls'))):
            gaps = ' '.join(r[1] for r in checker.evaluate(GEN.parse(code), *built(code)).rows if r[0] == 'GAP')
            for word in words:
                self.assertIn(word, gaps)


class Recipe(unittest.TestCase):
    def test_files_are_sound(self):
        for design, commands in RECIPES.items():
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [])
            names = [c['params']['name'] for c in commands if c['command'] == 'parameters.add']
            self.assertLess(len(names), 64)
            self.assertNotIn('g', names)
            self.assertNotIn('Body', [c['params'].get('body_name') for c in commands])

    def test_each_thread_is_added_on_its_own_size_row(self):
        names, seen = {}, []
        for command in RECIPES['pulley']:
            kind, p = command['command'], command['params']
            if kind == 'parameters.add' and p['unit'] != 'text':
                names[p['name']] = float(p['expression'])
            elif kind == 'parameters.change':
                names.update({k: float(v) for k, v in p['changes'].items()})
                rows = [{k.removeprefix('param:'): float(v) for k, v in c['params']['values'].items()} for c in RECIPES['pulley']
                        if c['command'] == 'config.row']
                self.assertTrue(any(all(names[k] == v for k, v in row.items() if k in names) for row in rows))
            elif kind == 'solid.thread':
                axis = 2 if p['name'].endswith('Up') else 1
                point = p['faces'][0]['point']
                self.assertTrue(all(isinstance(v, (int, float)) for v in point + p['from']))
                at = names['total_l'] - names['screw_l']
                self.assertEqual(p['designation'], f"M{names['screw_m']:g}")
                self.assertAlmostEqual(math.hypot(point[0] - at, point[3 - axis]), names['pilot'] / 2, 6)
                self.assertTrue(names['bore'] / 2 < abs(point[axis]) < names['hub_d'] / 2)
                self.assertGreater(abs(p['from'][axis]), 142)
                self.assertEqual(math.copysign(1, p['from'][axis]), 1)
                seen.append(p['name'])
        self.assertEqual(sorted(seen), sorted(f'Tap{m}{s}' for m in ('M3', 'M4', 'M5') for s in ('Up', 'Back')))
        first = {c['params']['name']: c['params']['expression'] for c in RECIPES['pulley'] if c['command'] == 'parameters.add'}
        self.assertEqual({k: float(first[k]) for k in names}, names)          # back at the defaults

    def test_every_size_leaves_a_wall(self):
        for r in cat.SIZES['pulley'].values():
            pilot = cat.PILOTS[r['M']]
            self.assertLess(int(r['bore_max']), float(r['D']))
            self.assertLess(float(r['l']) + pilot / 2, float(r['B']), r['key'])         # the hole stays inside the hub
            self.assertLess(pilot / 2, float(r['l']))
        for r in cat.SIZES['idler'].values():
            self.assertLess(float(r['dh']), float(r['P']))
            self.assertLess(float(r['P']), float(r['D1']))
            self.assertGreater(float(r['T']), 4 * float(r['R']) + 1.8)                   # a rim is left outside each groove


if __name__ == '__main__':
    unittest.main()
