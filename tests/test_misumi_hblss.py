"""MISUMI 5 series brackets: the printed values, the check (sides, swapped letters, mirror images), the recipes and the two code readers."""
import copy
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
from runtime.check import label
from tests import rhai_reader

GEN = next(g for g in registry.generators() if g.id == 'misumi.hblss.bracket')
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
RECIPES = {name: json.loads((GEN.dir / f'parametric/{name}/{name}.recipe.json').read_text())['commands'] for name in READERS}
VALID = [line.code for line in GEN.codes() if line.valid]
KINDS = {'angle': 'hblss-thin-bracket', 'block': 'hblss-block-bracket', 'strut': 'hblss-strut', 'plate': 'hblss-plate-bracket'}
SETS = ['SET', 'SST', 'SEU', 'SSU', 'SEP', 'SSP']


def shape(code, **changed):
    """The body the recipe describes for `code`: [outline polygon or box, cuts], with the row, the reader's values and `changed` on top."""
    design = KINDS[GEN.parse(code).kind]
    recipe, reply = RECIPES[design], READERS[design].parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in recipe if c['command'] == 'parameters.add'}
    row = next(c['params']['values'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    off = {k.removeprefix('suppress:') for k, v in row.items() if k.startswith('suppress:') and v}
    values.update({k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')})
    values.update(reply['parameters'])
    values.update(changed)
    names = {}
    for k, v in values.items():
        try:
            names[k] = float(v)
        except ValueError:
            pass

    def at(v):
        if isinstance(v, list):
            return [at(x) for x in v]
        return float(eval(v, {'__builtins__': {}}, dict(names))) if isinstance(v, str) else float(v)

    return [(c['command'], {k: at(v) if k in ('points', 'offset', 'distance', 'length', 'width', 'height', 'corner', 'diameter', 'base') else v
                            for k, v in c['params'].items()}) for c in recipe
            if c['command'].startswith(('sketch.', 'solid.')) and c['params'].get('name') not in off]


def built(code, **changed):
    """inspect.measure and model.faces of that body. A wide bore is trimmed at its floor, a narrow one starts there, as in the solid."""
    faces, box, sketch = [], None, {}

    def solid(point):
        """Whether the point lies inside the drawn outline, which is what is left of a cut's end face there."""
        if sketch.get('plane') != 'YZ':
            return True
        _, y, z = point
        points, odd = sketch['points'], False
        for (a, b), (c, d) in zip(points, points[1:] + points[:1]):
            if (b > z) != (d > z) and y < a + (z - b) * (c - a) / (d - b):
                odd = not odd
        return odd

    def flat(normal, centroid):
        faces.append({'surface_type': 'plane', 'plane_normal': normal, 'centroid': centroid})

    commands = shape(code, **changed)
    for name, p in commands:
        if name == 'sketch.create':
            sketch = {'plane': p['plane'], 'offset': p.get('offset', 0.0)}
        elif name == 'sketch.line':
            sketch['points'] = p['points']
        elif name == 'solid.extrude':
            low, high = sketch['offset'], sketch['offset'] + p['distance']
            lift = (lambda u, v, w: [w, u, v]) if sketch['plane'] == 'YZ' else (lambda u, v, w: [u, v, w])
            points = sketch['points']
            for (a, b), (c, d) in zip(points, points[1:] + points[:1]):
                size = math.hypot(c - a, d - b)
                flat(lift((d - b) / size, (a - c) / size, 0), lift((a + c) / 2, (b + d) / 2, (low + high) / 2))
            corners = [lift(u, v, w) for u, v in points for w in (low, high)]
            box = [[f(c[i] for c in corners) for i in range(3)] for f in (min, max)]
            for w, n in ((low, -1), (high, 1)):
                flat(lift(0, 0, n), [(box[0][i] + box[1][i]) / 2 if lift(0, 0, 1)[i] == 0 else w for i in range(3)])
        elif name == 'solid.box':
            low = p['corner']
            box = [low, [low[0] + p['length'], low[1] + p['width'], low[2] + p['height']]]
            for i in range(3):
                for side in box:
                    flat([float(j == i) for j in range(3)], [side[j] if j == i else (box[0][j] + box[1][j]) / 2 for j in range(3)])
    cuts = [p for name, p in commands if name == 'solid.cylinder']
    line = lambda p: ('XYZ'.index(p['axis']), tuple(round(v, 6) for i, v in enumerate(p['base']) if i != 'XYZ'.index(p['axis'])))
    for p in cuts:
        i = 'XYZ'.index(p['axis'])
        axis = [float(j == i) for j in range(3)]
        low, high = p['base'][i], p['base'][i] + p['height']
        inside = lambda v: box[0][i] + 1e-9 < v < box[1][i] - 1e-9
        wider = [q for q in cuts if line(q) == line(p) and q['diameter'] > p['diameter']]
        for q in wider:                                    # the narrow hole keeps only the part the counterbore leaves
            start, end = q['base'][i], q['base'][i] + q['height']
            low, high = (max(low, end), high) if start < box[0][i] else (low, min(high, start))
        low, high = max(low, box[0][i]), min(high, box[1][i])
        spot = lambda v: [v if j == i else p['base'][j] for j in range(3)]
        faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': p['diameter'] / 2, 'origin': list(p['base']), 'axis': axis},
                      'centroid': spot((low + high) / 2)})
        for end in (p['base'][i], p['base'][i] + p['height']):
            if not wider and inside(end) and solid(spot(end)):
                flat(axis, spot(end))
    return {'bodies': [{'closed': True, 'bbox': {'min': box[0], 'max': box[1]}}]}, faces


def verdict(code, measured):
    return checker.evaluate(GEN.parse(code), *measured).rows


def failed(code, measured):
    return [r[1] for r in verdict(code, measured) if label(r[0]) == 'FAIL']


def turned(measured, move, flip=None):
    """The body after `move` of every point and direction, then shifted by `flip` along each axis."""
    measurement, faces = copy.deepcopy(measured)
    flip = flip or [0, 0, 0]
    put = lambda p: [a + b for a, b in zip(move(p), flip)]
    box = measurement['bodies'][0]['bbox']
    ends = put(box['min']), put(box['max'])
    box['min'], box['max'] = [min(v) for v in zip(*ends)], [max(v) for v in zip(*ends)]
    for f in faces:
        f['centroid'] = put(f['centroid'])
        if 'cylinder' in f:
            f['cylinder'] = {**f['cylinder'], 'origin': put(f['cylinder']['origin']), 'axis': move(f['cylinder']['axis'])}
        else:
            f['plane_normal'] = move(f['plane_normal'])
    return measurement, faces


def mirror_x(p):
    return [-p[0], p[1], p[2]]


def swap_legs(p):
    return [p[0], p[2], p[1]]


class Printed(unittest.TestCase):
    """Typed from 2019 US pp.2700 and 2701, not read from data/."""

    def test_angle_brackets(self):
        columns = ('width', 'leg', 'foot_t', 'hole_d', 'foot_at', 'upright_at', 'upright_1', 'upright_2', 'upright_3', 'last_to_end')
        self.assertEqual({k: tuple(r[c] or 0 for c in columns) for k, r in cat.ANGLE.items()}, {
            'HBLSS5': (14, 20, 3, 5.5, 15, 10, 7, 0, 0, 7), 'HBLSD5': (34, 20, 3, 5.5, 15, 10, 7, 27, 0, 7),
            'HBLST5': (54, 20, 3, 5.5, 15, 10, 7, 27, 47, 7), 'HBLST5-P': (54, 20, 3, 5.5, 10, 10, 22, 42, 0, 12)})

    def test_each_printed_chain_adds_up(self):
        for key, r in cat.ANGLE.items():
            last = max(r[f'upright_{i}'] or 0 for i in (1, 2, 3))
            self.assertEqual(last + r['last_to_end'], r['width'], key)
        block, plate = cat.BLOCK['HBLBL5'], cat.PLATE['HBLPL5-4040']
        self.assertEqual(block['from_closed_end'] + block['from_open_end'], block['length'])
        self.assertEqual(2 * plate['inner_from_end'] + 20, plate['length'])

    def test_block_strut_and_plate(self):
        number = lambda row: [v for k, v in row.items() if k not in ('key', 'source', 'page', 'status')]
        self.assertEqual(number(cat.BLOCK['HBLBL5']), [25, 14, 20, 9.5, 5.5, 15, 10, 10, 7, 3])
        self.assertEqual({k: [v if v is not None else '' for v in number(r)] for k, r in cat.STRUT.items()}, {
            'HFBL5-2020': [20, 20, 13.9, '', 3, 5.5, 9.5, 100, 500], 'HFBL5-2040': [40, 20, 13.9, '', 3, 5.5, 9.5, 100, 500],
            'HFBL5-4020': [20, 40, '', 14.36, 3, 5.5, 9.5, 100, 500]})
        self.assertEqual(number(cat.PLATE['HBLPL5-4040']), [80, 40, 9, 1, 10, 30, 10, 5.5, 9.5, 5.5, 10, 20, 40, 20])

    def test_part_tables(self):
        self.assertEqual({k: tuple(r[c] or 0 for c in ('mass_g', 'screw', 'screw_qty', 'nut_qty', 'load_n')) for k, r in cat.TYPES.items()}, {
            'HBLSS5': (3.8, 'CBM5-8', 2, 2, 686), 'HBLSSB5': (3.8, 'CBM5-8', 2, 2, 686), 'HBLSD5': (10, 'CBM5-8', 4, 4, 1176),
            'HBLSDB5': (10, 'CBM5-8', 4, 4, 1176), 'HBLST5': (15, 'CBM5-8', 6, 6, 1617), 'HBLBL5': (13, 'CBM5-8', 2, 0, 686),
            'HFBL5-2020': (0, 'CBM5-8', 2, 2, 0), 'HFBL5-2040': (0, 'CBM5-8', 4, 4, 0), 'HFBL5-4020': (0, 'CBM5-8', 2, 2, 0),
            'HBLPL5-4040': (210, 'M5', 8, 0, 0)})

    def test_offered_alterations(self):
        black = ['SET', 'SEU', 'SEP']
        self.assertEqual({k: r['alts'].split('|') for k, r in cat.TYPES.items()}, {
            'HBLSS5': SETS, 'HBLSSB5': black, 'HBLSD5': SETS, 'HBLSDB5': black, 'HBLST5': ['P'] + SETS, 'HBLBL5': SETS,
            'HFBL5-2020': SETS, 'HFBL5-2040': SETS, 'HFBL5-4020': SETS, 'HBLPL5-4040': ['DC']})

    def test_scaled_sizes_are_rounded_down(self):
        for r in cat._load('scaled.csv').values():
            self.assertEqual(r['value'], math.floor(10 * r['drawn_low'] + 1e-9) / 10, r['key'])
            self.assertEqual(r['status'], 'derived')


class Check(unittest.TestCase):
    def test_every_sample_code_passes(self):
        for code in VALID:
            self.assertEqual(failed(code, built(code)), [], code)

    def test_the_mirror_image_of_the_moved_holes_fails(self):
        names = failed('HBLST5-P', turned(built('HBLST5-P'), mirror_x))
        self.assertIn('upright hole 1 from the far left end (+X)', names)
        self.assertIn('last upright hole from the near right end (-X)', names)

    def test_moved_foot_holes_mirrored_alone_fail(self):
        """No number is printed for them, but the figure draws them toward the far left end (+X) of their upright holes."""
        name = 'each foot hole nearer the far left end (+X) than its upright hole'
        self.assertEqual(failed('HBLST5-P', built('HBLST5-P', foot_x1=-15.1, foot_x2=4.8)), [name])
        self.assertEqual(failed('HBLST5-P', built('HBLST5-P', foot_x1=5, foot_x2=-15)), [name])

    def test_symmetric_parts_are_their_own_mirror_image(self):
        for code in ('HBLSS5', 'HBLSD5', 'HBLST5', 'HFBL5-2020-300', 'HFBL5-2040-300', 'HFBL5-4020-300', 'HBLPL5-4040-DC12'):
            self.assertEqual(failed(code, turned(built(code), mirror_x)), [], code)
        for code in ('HFBL5-2020-300', 'HFBL5-4020-300'):
            self.assertEqual(failed(code, turned(built(code), swap_legs)), [], code)

    def test_swapped_15_and_10_fail(self):
        for code in ('HBLSS5', 'HBLSD5', 'HBLST5'):
            names = failed(code, turned(built(code), swap_legs))
            self.assertEqual(names, ['foot holes from the back of the upright: 15', 'upright holes over the underside: 10'], code)
        self.assertTrue(failed('HBLST5-P', turned(built('HBLST5-P'), swap_legs)))

    def test_width_and_leg_swapped_fails(self):
        names = failed('HBLSD5', built('HBLSD5', width=20, leg=34))
        self.assertIn('foot tip, +Y', names)
        self.assertIn('far left end face, +X', names)

    def test_hole_pattern_of_another_bracket_fails(self):
        self.assertIn('foot holes of dia 5.5', failed('HBLST5', built('HBLST5-P')))
        self.assertIn('upright hole 1 from the far left end (+X)', failed('HBLST5-P', built('HBLST5-P', upright_x1=15, upright_x2=-5)))
        self.assertIn('foot hole 1 from the far left end (+X)', failed('HBLSD5', built('HBLSD5', foot_x1=9)))
        self.assertIn('foot thickness 3: inner face over the underside', failed('HBLSS5', built('HBLSS5', foot_t=2.5)))

    def test_block_turned_around_fails(self):
        block = built('HBLBL5')
        ends = failed('HBLBL5', turned(block, mirror_x, [25, 0, 0]))
        self.assertIn('horizontal dia 9.5 opens in the end face x = 0', ends)
        self.assertIn('vertical bore dia 9.5 from the closed end', ends)
        self.assertEqual(failed('HBLBL5', turned(block, lambda p: [p[0], p[1], -p[2]], [0, 0, 20])), ['vertical dia 9.5 opens in the top face'])
        self.assertIn('wall at the closed end', failed('HBLBL5', built('HBLBL5', wall=4)))
        self.assertIn('vertical bore dia 9.5 from the open end', failed('HBLBL5', built('HBLBL5', bore_x=15)))

    def test_strut_letters(self):
        """L is the outer leg, not the inner one or the long edge; 13.9 is from the inner corner, 14.36 from the outer tip."""
        tip = 'outer tip of the lower end: L'
        self.assertIn(tip, failed('HFBL5-2020-300', built('HFBL5-2020-300', length=300 + 20 * math.sqrt(2))))
        self.assertIn(tip, failed('HFBL5-2020-300', built('HFBL5-2020-300', length=300 / math.sqrt(2))))
        self.assertEqual(failed('HFBL5-2020-300', built('HFBL5-2020-300', from_tip=13.9)), ['lower end: hole from the inner corner'])
        inner = 40 * math.sqrt(2) - 14.36
        self.assertEqual(failed('HFBL5-4020-300', built('HFBL5-4020-300', from_tip=inner)), ['lower end: hole from the outer tip'])
        self.assertIn('depth of the bar', failed('HFBL5-2040-300', built('HFBL5-2040-300', width=20, depth=40)))
        self.assertIn('lower end: counterbore floor 3 from the cut face', failed('HFBL5-2020-300', built('HFBL5-2020-300', floor_t=5.5)))

    def test_strut_with_one_wrong_end_fails(self):
        measurement, faces = built('HFBL5-4020-300')
        for f in faces:
            if 'cylinder' in f and f['cylinder']['axis'] == [0, 1, 0]:
                f['cylinder']['origin'][2] -= 1
        self.assertEqual([n for n in failed('HFBL5-4020-300', (measurement, faces)) if 'mirror' in n],
                         ['upper end: holes mirror those of the lower end'])

    def test_plate_upside_down_fails(self):
        names = failed('HBLPL5-4040', turned(built('HBLPL5-4040'), lambda p: [p[0], -p[1], -p[2]], [0, 0, 9]))
        self.assertEqual(len([n for n in names if n.endswith('counterbore in the front')]), 4)
        self.assertEqual(len([n for n in names if n.endswith('counterbore in the back')]), 4)

    def test_plate_with_inner_and_outer_holes_swapped_fails(self):
        self.assertTrue(failed('HBLPL5-4040', built('HBLPL5-4040', inner_x=30, outer_x=10)))
        self.assertTrue(failed('HBLPL5-4040', built('HBLPL5-4040', corner_c=2)))

    def test_center_hole(self):
        self.assertIn('no other round face', failed('HBLPL5-4040', built('HBLPL5-4040-DC12')))
        self.assertIn('DC center hole, diameter', failed('HBLPL5-4040-DC12', built('HBLPL5-4040')))
        self.assertEqual(failed('HBLPL5-4040-DC12', built('HBLPL5-4040-DC14')), ['DC center hole, diameter'])

    def test_a_scaled_size_is_a_gap_and_never_compared(self):
        for code, change, names in (
                ('HBLSS5', {'upright_t': 3.4}, {'upright thickness'}),
                ('HBLST5-P', {'foot_x1': 15.4, 'foot_x2': -4.5}, {'upright thickness', 'foot hole 1 from the far left end (+X)',
                                                               'foot hole 2 from the far left end (+X)'}),
                ('HBLBL5', {'lower_wall': 3.3}, {'wall under the vertical bore'}),
                ('HFBL5-2040-300', {'hole_x': 10}, {'lower end: distance between the holes', 'upper end: distance between the holes',
                                                  'slots and core holes of the extrusion'}),
                ('HBLPL5-4040', {'back_depth': 5.2, 'back_cb_d': 9.6, 'back_hole_d': 5.6},
                 {'Z2 hole diameter', 'Z2 counterbore diameter', 'Z2 counterbore depth'})):
            rows = verdict(code, built(code, **change))
            self.assertEqual([r[1] for r in rows if label(r[0]) == 'FAIL'], [], code)
            self.assertEqual({r[1] for r in rows if label(r[0]) == 'GAP'}, names, code)

    def test_only_planes_count_as_flat_faces(self):
        measurement, faces = built('HBLSS5')
        for f in faces:
            if f.get('plane_normal') == [0, 0, 1] or 'cylinder' not in f and abs(f['centroid'][2] - 3) < 1e-6:
                f['surface_type'] = 'bspline'
        self.assertIn('foot thickness 3: inner face over the underside', failed('HBLSS5', (measurement, faces)))


class Recipe(unittest.TestCase):
    def test_recipes_are_sound(self):
        for name in READERS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / name), [], name)
            self.assertFalse([c for c in RECIPES[name] if c['params'].get('body_name') == 'Body' or c['params'].get('name') == 'g'], name)

    def test_strut_counterbores_leave_through_the_long_face_only(self):
        for code in ('HFBL5-2020-100', 'HFBL5-2040-500', 'HFBL5-4020-100'):
            part, row = GEN.parse(code), cat.STRUT[GEN.parse(code).shape]
            for name, p in shape(code):
                if name == 'solid.cylinder' and p['diameter'] == row['cb_d'] and p['axis'] == 'Z':
                    y, r, top = p['base'][1], p['diameter'] / 2, p['base'][2] + p['height']
                    self.assertGreater(top, part.length - (y - r), code)                    # past the long face all around
                    self.assertGreater(y - r, part.length - math.sqrt(2) * row['depth'], code)  # clear of the inner face
                    self.assertLess(y + r + row['floor'], part.length, code)                 # its floor lies inside the bar

    def test_a_design_reads_back_as_its_code(self):
        for code in VALID:
            reader = READERS[KINDS[GEN.parse(code).kind]]
            reply = reader.parse(code)[0]
            again = reader.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(again['stem'] + ('-' + again['tail'] if 'tail' in again else ''), code)


class Sets(unittest.TestCase):
    def test_black_brackets_name_their_black_screws(self):
        """p.2700 footnote: the screws for black anodized parts are HCBMTB."""
        said = lambda code: READERS['hblss-thin-bracket'].parse(code)[0]['properties']['description']
        for code in ('HBLSSB5-SET', 'HBLSDB5-SEP'):
            self.assertIn('black HCBMTB screws', said(code))
        for code in ('HBLSSB5', 'HBLSS5-SET', 'HBLST5-P'):
            self.assertNotIn('HCBMTB', said(code))


class Codes(unittest.TestCase):
    REFUSED = {
        'HBLSP5': 'HBLSP5: HBLSP5 is printed, but not made: only the 0.9 mm depth of its slot tabs is printed, not their width, length or '
                  'position (2019 US catalog p.2700)',
        'HBLSP5-SET': 'HBLSP5-SET: HBLSP5 is printed, but not made',
        'HBLSD5-P': 'did you mean HBLST5-P?',
        'HBLST5P': 'HBLST5P: did you mean HBLST5-P?',
        'HBLST5-P-SET': 'P-SET is not one printed alteration code of HBLST5 (2019 US catalog p.2700); printed, one per part number: P, SET,',
        'HBLSTB5': 'HBLSTB5: did you mean HBLST5?',
        'HBLSTB5-SET': 'HBLSTB5-SET: did you mean HBLST5-SET?',
        'HBLSSB5-SST': 'SST is not one printed alteration code of HBLSSB5 (2019 US catalog p.2700); printed, one per part number: SET, SEU, SEP',
        'HBLSDB5-SSP': 'SSP is not one printed alteration code of HBLSDB5',
        'HBLSS5-SEC': 'SEC is not one printed alteration code of HBLSS5',
        'HBLBL5-P': 'P is not one printed alteration code of HBLBL5',
        'HFBL5': 'no printed extrusion number follows HFBL5; printed: 2020, 2040, 4020 (2019 US catalog p.2701)',
        'HFBL5-4040-300': 'no printed extrusion number follows HFBL5',
        'HFBL5-2020': 'HFBL5-2020: L is missing; printed: 100 to 500 mm in 1 mm steps, for example HFBL5-2020-300 (2019 US catalog p.2701)',
        'HFBL5-2020-99': 'L 99 mm is outside the printed range 100 to 500 mm in 1 mm steps',
        'HFBL5-2020-501': 'L 501 mm is outside the printed range',
        'HFBL5-2020-300.5': 'L 300.5 is not a whole number of mm',
        'HFBL5-2020-0300': 'L 0300 is not a whole number of mm',
        'HFBL5-2020-SET': 'L SET is not a whole number of mm',
        'HFBL5-2020-300-C': 'C is in the part number key of the struts, but no table of the page says what it changes',
        'HFBL5-2020-300-SEC': 'SEC is in the part number key of the struts, but no table of the page says what it holds',
        'HFBL5-2020300': 'HFBL5-2020300: did you mean HFBL5-2020-300?',
        'HFBL52020300SET': 'HFBL52020300SET: did you mean HFBL5-2020-300-SET?',
        'HBLPL5': 'HBLPL5: did you mean HBLPL5-4040?',
        'HBLPL5-DC12': 'HBLPL5-DC12: did you mean HBLPL5-4040-DC12?',
        'HBLPL5-2020': 'no printed extrusion number follows HBLPL5; printed: 4040',
        'HBLPL5-4040-DC9': 'DC 9 mm is outside the printed range DC10 to DC20 in 1 mm steps',
        'HBLPL5-4040-DC21': 'DC 21 mm is outside the printed range',
        'HBLPL5-4040-DC12.5': 'DC12.5 is not a printed alteration of HBLPL5-4040',
        'HBLPL5-4040-DC': 'DC is not a printed alteration of HBLPL5-4040',
        'HBLPL5-4040-SET': 'SET is not a printed alteration of HBLPL5-4040 (2019 US catalog p.2701); printed: DC10 to DC20 in 1 mm steps',
        'HBLPL5-4040-DC-12': 'did you mean HBLPL5-4040-DC12?',
        'HBLSS5X': '`HBLSS5X` is not an ordering code of these MISUMI 5 series brackets',
    }

    def both(self, code):
        """The reading of the checker, after both readers gave the same one."""
        try:
            ours = GEN.parse(code).code, None
        except ValueError as error:
            ours = None, str(error)
        design, message = rhai_reader.read(GEN.dir, code)
        theirs = (READERS[design].parse(code)[0]['properties']['part_number'], None) if design else (None, message)
        if theirs == (None, 'no template'):
            self.assertIsNotNone(ours[1], code)            # SolidCraft's own words: no design reads the code
        else:
            self.assertEqual(theirs, ours, code)
        return ours

    def test_refusals_state_their_reason_in_the_same_words(self):
        for code, words in self.REFUSED.items():
            with self.subTest(code=code):
                self.assertIn(words, self.both(code)[1] or 'accepted')

    def test_sample_refusals(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreater(len(lines), 15)
        for line in lines:
            code, why = re.fullmatch(r'!(\S+)  # (.+)', line).groups()
            self.assertIn(why, self.both(code)[1] or 'accepted')

    def test_every_offered_code_is_read_alike(self):
        codes = [f'{base}-{a}' for base, r in cat.TYPES.items() if r['kind'] in ('angle', 'block') for a in r['alts'].split('|')]
        codes += [base for base, r in cat.TYPES.items() if r['kind'] != 'strut']
        codes += [f'HBLPL5-4040-DC{d}' for d in range(10, 21)] + [f'HFBL5-{n}-{l}' for n in (2020, 2040, 4020) for l in (100, 101, 499, 500)]
        for code in codes + VALID + ['hblst5-p']:
            self.assertEqual(self.both(code), (code.upper(), None))
            design, reply = rhai_reader.read(GEN.dir, code)[0], None
            part, reply = GEN.parse(code), READERS[rhai_reader.read(GEN.dir, code)[0]].parse(code)[0]
            self.assertEqual(design, KINDS[part.kind])
            self.assertEqual(reply['configuration'].removesuffix('-DC'), part.shape)
            self.assertEqual(reply['parameters'].get('length', 0), part.length)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2700)
        heads = [*cat.TYPES, 'HBLSP5', 'HBLSTB5', 'HFBL5', 'HBLPL5', 'HBLSS6', 'HFBL52020', 'hblsd5']
        tails = ['', '-SET', '-P', '-C', '-SEC', '-300', '-300-SST', '-DC12', '-DC1', '-99', '-0300', '300', 'SET', '-', '--SET', '-P-SET', '.5']
        for _ in range(900):
            code = rng.choice(heads) + rng.choice(tails)
            at = rng.randrange(len(code))
            self.both(rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-B50.D _/') + code[at:]]))


if __name__ == '__main__':
    unittest.main()
