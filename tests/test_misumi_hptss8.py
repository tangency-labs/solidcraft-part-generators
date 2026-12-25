"""MISUMI HFS8 sheet metal plates and brackets: the printed values, the check (swapped letters, mirror images), the four recipes and the two code readers."""
import csv
import json
import math
from pathlib import Path
import random
import re
import sys
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry
from runtime.check import label
from tests import rhai_reader

ID = 'misumi.hptss8.sheet-bracket'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = ['hptss8-' + d for d in cat.DESIGNS]
PLANES = {'XY': ([0, 0, 0], [1, 0, 0], [0, 1, 0]), 'YZ': ([0, 0, 0], [0, 1, 0], [0, 0, 1])}

# 2019 US pp.2794, 2795 and 2828, the T column, typed from the page.
THICKNESS = {'HPTSS8': 3.2, 'SHPTSS8': 3, 'HPTSSL8': 3.2, 'SHPTSSL8': 3, 'HPTSS8-45': 3.2, 'SHPTSS8-45': 3, 'HPTSSL8-45': 3.2,
             'SHPTSSL8-45': 3, 'HPTLS8': 3.2, 'SHPTLS8': 3, 'HPTLD8': 3.2, 'HPTLD8-45': 3.2, 'HPTLD8-50': 3.2, 'HPTCUL8': 3.2, 'SHPTCUL8': 3,
             'HPTBD8': 4.5, 'HPTBDW8': 6}
OUTSIDE = {'HPTSS8-45': (80, 40), 'HPTSSL8-45': (170, 40), 'HPTLD8-45': (180, 180), 'HPTLD8-50': (200, 200),
           'HPTSS8': (75, 35), 'HPTSSL8': (155, 35), 'HPTLS8': (85, 85), 'HPTLD8': (160, 160), 'HPTCUL8': (150, 150), 'HPTBD8': (75, 40, 40),
           'HPTBDW8': (75, 80, 80)}



def a_hole(face):
    """A round face of a hole (dia 9) or of a slot end (9 wide)."""
    return 'cylinder' in face and abs(face['cylinder']['radius'] - 4.5) < 1e-6


def commands(design):
    return json.loads((GEN.dir / f'parametric/{design}/{design}.recipe.json').read_text())['commands']


def steel(typ):
    return typ.removeprefix('S')


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def circle(a, b, c):
    """Center and radius of the circle through three points of a sketch."""
    square = lambda p: p[0] * p[0] + p[1] * p[1]
    det = 2 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    x = (square(a) * (b[1] - c[1]) + square(b) * (c[1] - a[1]) + square(c) * (a[1] - b[1])) / det
    y = (square(a) * (c[0] - b[0]) + square(b) * (a[0] - c[0]) + square(c) * (b[0] - a[0])) / det
    return [x, y], math.dist(a, (x, y))


def solids(code, change=None):
    """The active sketches and solids of the recipe with the row and the parameters the reader gives for `code`, every number worked out."""
    design, message = rhai_reader.read(GEN.dir, code)
    assert design, message
    recipe, reply = commands(design), READERS[design].parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in recipe if c['command'] == 'parameters.add' and c['params']['unit'] == 'mm'}
    row = next(c['params']['values'] for c in recipe if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k[6:]: v for k, v in row.items() if k.startswith('param:')})
    numbers = {k: float(v) for k, v in values.items()}
    numbers.update(change or {})
    off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}

    def at(v):
        if isinstance(v, list):
            return [at(x) for x in v]
        return float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)

    sketches, out = {}, []
    for command in recipe:
        name, p = command['command'], command['params']
        if name == 'sketch.create':
            plane = p['plane']
            origin, u, v = PLANES[plane] if isinstance(plane, str) else (at(plane['origin']), plane['x_dir'], plane['y_dir'])
            normal = cross(u, v)
            origin = [o + at(p.get('offset', 0)) * n for o, n in zip(origin, normal)]
            current = sketches[p['name']] = {'origin': origin, 'u': u, 'v': v, 'normal': normal, 'pieces': []}
        elif name == 'sketch.line':
            points = [at(q) for q in p['points']]
            current['pieces'] += [('line', a, b) for a, b in zip(points, points[1:] + (points[:1] if p.get('closed') else []))]
        elif name == 'sketch.arc.three_point':
            current['pieces'].append(('arc', at(p['start']), at(p['end']), at(p['through'])))
        elif name.startswith('solid.') and p['name'] not in off:
            kind = {'name': p['name'], 'cut': p['operation'] == 'cut'}
            if name == 'solid.extrude':
                out.append({**kind, 'sketch': sketches[p['sketch']], 'length': at(p['distance'])})
            else:
                out.append({**kind, 'base': at(p['base']), 'radius': at(p['diameter']) / 2, 'length': at(p['height']), 'axis': 'XYZ'.index(p['axis'])})
    return out, numbers


def built(code, change=None):
    """inspect.measure and model.faces of that recipe. Every cut starts 1 mm outside its plate and ends 1 mm behind it (tested below), so the
    middle of a cut wall is the middle of the plate thickness and a cut leaves no floor."""
    parts, _ = solids(code, change)
    faces, low, high = [], [math.inf] * 3, [-math.inf] * 3
    for part in parts:
        if 'sketch' not in part:
            axis = [int(i == part['axis']) for i in range(3)]
            faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': part['radius'], 'origin': list(part['base']), 'axis': axis}})
            continue
        s, length = part['sketch'], part['length']
        space = lambda q, d: [s['origin'][i] + q[0] * s['u'][i] + q[1] * s['v'][i] + d * s['normal'][i] for i in range(3)]
        for piece in s['pieces']:
            a, b = piece[1], piece[2]
            if piece[0] == 'arc':
                center, radius = circle(a, piece[3], b)
                faces.append({'surface_type': 'cylinder', 'cylinder': {'radius': radius, 'origin': space(center, 0), 'axis': list(s['normal'])}})
                continue
            normal = cross([y - x for x, y in zip(space(a, 0), space(b, 0))], s['normal'])
            size = math.hypot(*normal)
            face = {'surface_type': 'plane', 'plane_normal': [n / size for n in normal],
                    'centroid': space([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], length / 2)}
            if not part['cut']:
                for q in (space(a, 0), space(b, 0), space(a, length), space(b, length)):
                    low, high = [min(x, y) for x, y in zip(low, q)], [max(x, y) for x, y in zip(high, q)]
            elif any(c < l + 1e-9 or c > h - 1e-9 for c, l, h in zip(face['centroid'], low, high)):
                continue                                                         # a side of the cutting tool that lies in the air
            faces.append(face)
        if not part['cut']:
            middle = [(max(q[i] for p in s['pieces'] for q in p[1:3]) + min(q[i] for p in s['pieces'] for q in p[1:3])) / 2 for i in (0, 1)]
            faces += [{'surface_type': 'plane', 'plane_normal': list(s['normal']), 'centroid': space(middle, d)} for d in (0, length)]
    return {'bodies': [{'closed': True, 'bbox': {'min': low, 'max': high}}]}, faces


def verdicts(code, measured=None):
    return checker.evaluate(GEN.parse(code), *(measured or built(code))).rows


def failed(code, measured=None):
    return [r[1] for r in verdicts(code, measured) if label(r[0]) == 'FAIL']


def moved(code, where):
    """The part of `code` with every point and direction sent through `where`, a mirror or a turn about the origin."""
    measurement, faces = built(code)
    box = measurement['bodies'][0]['bbox']
    ends = [where(box['min']), where(box['max'])]
    box['min'], box['max'] = [min(p) for p in zip(*ends)], [max(p) for p in zip(*ends)]
    for f in faces:
        holder, keys = (f['cylinder'], ('origin', 'axis')) if 'cylinder' in f else (f, ('centroid', 'plane_normal'))
        for key in keys:
            holder[key] = where(holder[key])
    return measurement, faces


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    design, message = rhai_reader.read(GEN.dir, code)
    return (None, message) if design is None else (READERS[design].parse(code)[0]['properties']['part_number'], None)


class Printed(unittest.TestCase):
    def test_part_numbers_and_thickness(self):
        self.assertEqual({k: r['plate_t'] for k, r in cat.SIZES.items()}, THICKNESS)
        self.assertEqual(list(cat.TYPES), list(cat.SIZES))

    def test_steel_and_stainless_share_the_outline(self):
        for key, row in cat.SIZES.items():
            other = cat.SIZES[steel(key)]
            self.assertEqual({k: v for k, v in row.items() if k not in ('key', 'plate_t')}, {k: v for k, v in other.items() if k not in ('key', 'plate_t')})

    def test_figures_as_printed(self):
        """Typed from the drawings; an empty cell is a letter the figure does not have."""
        figures = {
            'HPTSS8': dict(length=75, width=35, corner_r=2, hole_d=9, pitch=40, holes=2),
            'HPTSSL8': dict(length=155, width=35, corner_r=2, hole_d=9, pitch=40, holes=4),
            'HPTLS8': dict(leg=85, band=28, chamfer=5, hole_d=9, side=14, cross='', end=10, pitch=28),
            'HPTLD8': dict(leg=160, band=78, chamfer=5, hole_d=9, side=19, cross=40, end=19, pitch=40),
            'HPTSS8-45': dict(length=80, width=40, corner_r=2, hole_d=9, pitch=45, holes=2),
            'HPTSSL8-45': dict(length=170, width=40, corner_r=2, hole_d=9, pitch=45, holes=4),
            'HPTLD8-45': dict(leg=180, band=88, chamfer=5, hole_d=9, side=21.5, cross=45, end=21.5, pitch=45),
            'HPTLD8-50': dict(leg=200, band=98, chamfer=5, hole_d=9, side=24, cross=50, end=24, pitch=50),
            'HPTCUL8': dict(leg=150, end_w=36, chamfer=3, hole_d=9, side=18, step=37.5, span=76.5),
            'HPTBD8': dict(foot=40, upright=40, width=75, corner_r=2, hole_d=9, hole_at=25, hole_pitch=40, slot_w=9, slot_pitch=40, up_start=19.5,
                           up_long=6, up_gap='', up_second='', foot_start='', foot_long='', foot_gap='', foot_second=''),
            'HPTBDW8': dict(foot=80, upright=80, width=75, corner_r=2, hole_d='', hole_at='', hole_pitch='', slot_w=9, slot_pitch=40, up_start=20,
                            up_long=9, up_gap=31, up_second=9, foot_start=20, foot_long=9, foot_gap=31, foot_second=9)}
        for key, want in figures.items():
            row = cat.SIZES[key]
            self.assertEqual({k: '' if row[k] in ('', None) else row[k] for k in want}, want, key)
        self.assertEqual(set(figures), {steel(k) for k in cat.SIZES})

    def test_holes_match_the_printed_screw_count(self):
        """One opening per screw: 8 for HPTLD8 and HPTBDW8."""
        for key, kind in cat.TYPES.items():
            openings = sum('Hole' in p['name'] or 'Slot' in p['name'] for p in solids(key)[0])
            self.assertEqual(openings, kind['screw_qty'], key)
            self.assertEqual(kind['screw_qty'], kind['nut_qty'], key)

    def test_materials_and_finish(self):
        for key, kind in cat.TYPES.items():
            stainless = key.startswith('S')
            self.assertEqual(kind['material'], '304 stainless steel' if stainless else 'low carbon steel')
            self.assertEqual(kind['surface'], 'none printed' if stainless else 'trivalent chromate' if key in ('HPTCUL8', 'HPTLD8-50') else 'bright chromate plating')
            self.assertEqual((kind['set_screw'], kind['set_nut']), ('SCB', 'HNTTSN') if stainless else ('CBM', 'HNTT'))
            self.assertEqual(kind['set'], 'yes', key)


class Recipe(unittest.TestCase):
    def test_every_sketch_is_one_closed_line(self):
        for code in cat.TYPES:
            for part in solids(code)[0]:
                if 'sketch' not in part:
                    continue
                pieces = part['sketch']['pieces']
                for one, two in zip(pieces, pieces[1:] + pieces[:1]):
                    self.assertLess(math.dist(one[2], two[1]), 1e-9, (code, part['name']))
                turn = sum(a[0] * b[1] - b[0] * a[1] for _, a, b, *_ in pieces)
                self.assertGreater(abs(turn), 1, (code, part['name']))

    def test_arcs_have_the_radius_of_their_letter(self):
        for code in cat.TYPES:
            parts, n = solids(code)
            for part in parts:
                radii = {round(circle(p[1], p[3], p[2])[1], 5) for p in part.get('sketch', {}).get('pieces', []) if p[0] == 'arc'}
                if radii:
                    want = n['slot_w'] / 2 if 'Slot' in part['name'] else {'BendOutside': 2.4, 'BendInside': 1.2}.get(part['name'], n.get('corner_r'))
                    self.assertEqual(radii, {want}, (code, part['name']))

    def test_cuts_pass_through_one_plate_only(self):
        """Every cut starts 1 mm before one face of the plate and ends 1 mm behind the other."""
        for code in cat.TYPES:
            parts, n = solids(code)
            t = n['plate_t']
            slabs = {(-1, t + 1)}
            for part in parts:
                if part['cut'] and part['name'] != 'BendOutside':
                    if 'sketch' in part:
                        axis = next(i for i in range(3) if part['sketch']['normal'][i])
                        start = part['sketch']['origin'][axis]
                        ends = sorted((start, start + part['length'] * part['sketch']['normal'][axis]))
                    else:
                        start = part['base'][part['axis']]
                        ends = [start, start + part['length']]
                    self.assertTrue(any(math.dist(ends, slab) < 1e-9 for slab in slabs), (code, part['name'], ends))

    def test_unnumbered_features_are_in_the_middle(self):
        for code in ('HPTSS8', 'HPTSSL8'):
            self.assertEqual({p['base'][1] for p in solids(code)[0] if 'base' in p}, {0})
        self.assertAlmostEqual(sum(p['base'][0] for p in solids('HPTBD8')[0] if 'base' in p), 0)
        for code in ('HPTBD8', 'HPTBDW8'):
            slot = [q[1][0] for p in solids(code)[0] if 'Slot' in p['name'] for q in p['sketch']['pieces']]
            self.assertAlmostEqual(max(slot) + min(slot), 0)

    def test_bend_radii_are_the_scaled_ones(self):
        """Arc sizes of the side views in PDF points (2019 US p.2795) over every printed length of the same figure in that direction:
        (points, printed mm). The smallest result, rounded down to 0.1 mm."""
        across = [((1.07, .54), [(16.12, 40), (10.78, 25), (26.21, 75)]),
                  ((1.05, .52), [(31.28, 80), (29.07, 75), (7.83, 20), (2.64, 9), (12.92, 31)])]
        up = [((1.07, .53), [(15.61, 40), (7.83, 19.5), (2.60, 6), (29.22, 75), (15.72, 40)]),
              ((1.05, .52), [(30.83, 80), (28.55, 75), (15.43, 40)])]
        scaled = {r['name']: float(r['value']) for r in csv.DictReader((GEN.dir / 'data/scaled.csv').open())}
        for i, name in enumerate(('bend_ro', 'bend_ri')):
            smallest = min(arcs[i] * mm / points for views in (across, up) for arcs, sizes in views for points, mm in sizes)
            self.assertEqual(scaled[name], math.floor(smallest * 10) / 10, (name, smallest))


class Check(unittest.TestCase):
    def test_every_code_passes(self):
        for line in GEN.codes():
            if line.valid:
                self.assertEqual(failed(line.code), [], line.code)

    def test_outside_sizes(self):
        for code, want in OUTSIDE.items():
            box = built(code)[0]['bodies'][0]['bbox']
            size = [round(b - a, 6) for a, b in zip(box['min'], box['max'])]
            self.assertEqual(size[:len(want)], list(want), code)

    def test_the_other_thickness_fails(self):
        for code in THICKNESS:
            if code.startswith('S'):
                self.assertTrue(any(n.startswith('T ') for n in failed(code, built(steel(code)))), code)
                self.assertTrue(any(n.startswith('T ') for n in failed(steel(code), built(code))), code)

    def test_every_printed_size_is_checked(self):
        """A part with one parameter 0.1 mm off fails; the scaled bend radii are the only parameters that may differ."""
        for code in OUTSIDE:
            numbers = solids(code)[1]
            for name in numbers:
                row = cat.SIZES[code]
                used = row.get('end' if name == 'end_at' else name) not in ('', None)
                if name in ('bend_ro', 'bend_ri'):
                    self.assertEqual(failed(code, built(code, {name: numbers[name] + .1})), [], (code, name))
                elif used:
                    self.assertTrue(failed(code, built(code, {name: numbers[name] + .1})), (code, name))

    def test_swapped_letters_fail(self):
        swaps = {'HPTSS8': [('length', 'width'), ('pitch', 'width')], 'HPTLS8': [('side', 'end_at'), ('end_at', 'pitch')],
                 'HPTLD8': [('cross', 'end_at'), ('band', 'pitch')], 'HPTCUL8': [('side', 'step'), ('step', 'span'), ('end_w', 'step')],
                 'HPTBD8': [('up_start', 'up_long'), ('hole_at', 'up_start'), ('width', 'foot')],
                 'HPTBDW8': [('up_start', 'up_gap'), ('foot_start', 'foot_gap'), ('up_start', 'up_long'), ('width', 'foot')]}
        for code, pairs in swaps.items():
            numbers = solids(code)[1]
            for a, b in pairs:
                self.assertTrue(failed(code, built(code, {a: numbers[b], b: numbers[a]})), (code, a, b))

    def test_mirror_images_fail(self):
        """L plates and the gusset left to right, the angles end to end."""
        left_right, end_to_end = lambda p: [-p[0], p[1], p[2]], lambda p: [p[0], -p[1], p[2]]
        for code, where in (('HPTLS8', left_right), ('HPTLD8', left_right), ('HPTCUL8', left_right), ('HPTBD8', end_to_end), ('HPTBDW8', end_to_end)):
            self.assertTrue(failed(code, moved(code, where)), code)

    def test_mirror_images_in_the_same_box_fail(self):
        """The mirrored part moved back over the printed box: only the places of the holes, slots and edges tell."""
        def flip(axis, size):
            return lambda p, point=True: [v if i != axis else size - v for i, v in enumerate(p)]
        for code, axis, size in (('HPTLS8', 0, 85), ('HPTLD8', 1, 160), ('HPTCUL8', 0, 150)):
            measurement, faces = built(code)
            for f in faces:
                spot = f['cylinder']['origin'] if 'cylinder' in f else f['centroid']
                spot[:] = flip(axis, size)(spot)
                if 'plane_normal' in f:
                    f['plane_normal'][axis] *= -1
            names = failed(code, (measurement, faces))
            self.assertTrue(any('hole' in n for n in names), code)
            self.assertTrue(any('edge' in n for n in names), code)

    def test_round_holes_in_the_wrong_leg_fail(self):
        """HPTBD8 has the round holes in the foot and the slots in the upright."""
        names = failed('HPTBD8', moved('HPTBD8', lambda p: [p[0], p[2], p[1]]))
        self.assertTrue(any(n.startswith('round holes of the foot') for n in names))
        self.assertTrue(any(n.startswith('upright slot') for n in names))

    def test_the_two_legs_of_the_eight_slot_angle_are_alike(self):
        self.assertEqual(failed('HPTBDW8', moved('HPTBDW8', lambda p: [p[0], p[2], p[1]])), [])

    def test_slots_counted_from_the_free_end_fail(self):
        measurement, faces = built('HPTBDW8')
        for f in faces:
            if a_hole(f) and f['cylinder']['axis'][2] == 1:
                f['cylinder']['origin'][1] = 80 - f['cylinder']['origin'][1]
        self.assertTrue(any(n.startswith('foot near slot') for n in failed('HPTBDW8', (measurement, faces))))

    def test_a_missing_or_extra_hole_fails(self):
        for code in THICKNESS:
            measurement, faces = built(code)
            at = next(i for i, f in enumerate(faces) if a_hole(f))
            self.assertTrue(failed(code, (measurement, faces[:at] + faces[at + 1:])), code)
            extra = {'surface_type': 'cylinder', 'cylinder': {**faces[at]['cylinder'], 'origin': [3.3, 4.4, 5.5]}}
            self.assertTrue(failed(code, (measurement, [*faces, extra])), code)

    def test_a_missing_chamfer_fails(self):
        for code, count in (('HPTLS8', 5), ('HPTLD8', 5), ('HPTCUL8', 3)):
            rows = [r[1] for r in verdicts(code) if re.match(r'C\d ', r[1])]
            self.assertEqual(len(rows), count, code)
            self.assertTrue(set(rows) <= set(failed(code, built(code, {'chamfer': 1}))), code)

    def test_a_blind_hole_fails(self):
        for code in ('HPTSS8', 'HPTCUL8', 'HPTBD8'):
            measurement, faces = built(code)
            spot = next(f['cylinder']['origin'] for f in faces if a_hole(f) and f['cylinder']['axis'][2])
            floor = {'surface_type': 'plane', 'plane_normal': [0, 0, 1], 'centroid': [spot[0], spot[1], 1]}
            self.assertEqual(failed(code, (measurement, [*faces, floor])), ['openings along Z go through the plate: floors found'], code)

    def test_sizes_that_are_not_printed_are_never_a_pass(self):
        for code, words in {'HPTSS8': ['hole row'], 'HPTBD8': ['bend radii', 'upright slots', 'foot holes'],
                            'HPTBDW8': ['bend radii', 'upright slots']}.items():
            gaps = [r[1] for r in verdicts(code) if label(r[0]) == 'GAP']
            for word in words:
                self.assertTrue(any(g.startswith(word) for g in gaps), (code, word))

    def test_an_empty_measurement_fails(self):
        for code in THICKNESS:
            self.assertTrue(failed(code, ({'bodies': []}, [])), code)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_printed_part_number_with_and_without_the_set(self):
        for typ in THICKNESS:
            for code in (typ, typ + '-SET'):
                self.assertEqual(self.same(code), (code, None))
                self.assertEqual(self.same(code.lower()), (code, None))
                self.assertEqual(registry.find(code).id, ID)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreaterEqual(len(lines), 14)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message), code)

    def test_types_without_a_printed_size_are_refused(self):
        for typ, words in {'HPTSD8': 'hole pitch', 'HPTLN8': 'holes in the foot', 'HPTUL8': 'end widths', 'HPTWUL8': 'end widths',
                           'HPTSD8-45': 'hole pitch', 'HPTSD8-50': 'hole pitch', 'HPTUL8-45': 'end widths', 'HPTWUL8-45': 'end widths'}.items():
            for code in (typ, 'S' + typ, typ + '-SET', typ + 'SET', typ + '-X'):
                got, message = self.same(code)
                self.assertIsNone(got, code)
                self.assertIn(words, message, code)
                self.assertIn('not printed', message, code)

    def test_stainless_types_that_are_not_listed_name_the_steel_one(self):
        for typ in ('HPTLD8', 'HPTLD8-45', 'HPTLD8-50', 'HPTBDW8'):
            self.assertIn(f'did you mean {typ}?', self.same('S' + typ)[1])

    def test_other_alterations_are_refused(self):
        for code in ('HPTSS8-SST', 'HPTLD8-C', 'HPTCUL8-SET-SET', 'HPTBD8-SET8', 'HPTBD8-45'):
            self.assertIn('is not a printed alteration; printed: SET', self.same(code)[1])
        self.assertIn('p.2794', self.same('HPTLS8-C')[1])
        self.assertIn('p.2795', self.same('HPTBD8-C')[1])

    def test_a_hyphen_that_is_missing_or_moved_names_the_listed_code(self):
        for code, listed in {'HPTSS8SET': 'HPTSS8-SET', 'HPTBD8-S-ET': 'HPTBD8-SET', 'SHPTLS8 SET': 'SHPTLS8-SET', 'HPTLD850': 'HPTLD8-50',
                             'HPTSS845-SET': 'HPTSS8-45-SET', 'HPTLD8-45SET': 'HPTLD8-45-SET', 'HPTSS8 45': 'HPTSS8-45'}.items():
            self.assertIn(f': did you mean {listed}?', self.same(code)[1], code)

    def test_parts_of_the_45_mm_brackets_are_left_to_their_generator(self):
        """p.2795 prints HPTTS8, HPTTD8, HPTPS8, HPTBS8, SHPTBD8 and HPTGS8 too; misumi.hptts8.sheet-bracket reads these part numbers."""
        for code in ('HPTTS8', 'SHPTTS8', 'HPTTD8', 'HPTPS8', 'HPTBS8', 'SHPTBS8', 'SHPTBD8', 'HPTGS8'):
            self.assertEqual(solidcraft(code), (None, 'no template'), code)
            self.assertIn('is not an ordering code', python(code)[1], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2794)
        kinds = [*cat.TYPES, *cat.REFUSED, 'HPTSS5', 'HPTSS', 'hptbd8', 'HPTB8', 'HPTBD8-45', 'SHPTBD8']
        for _ in range(600):
            code = rng.choice(kinds) + rng.choice(['', '', '-', ' ', '.', '--', '_'])
            code += rng.choice(['', 'SET', 'set', 'SST', 'C', '45', '45-SET', '50', '50SET', 'S-ET', '8', 'SET-', '-SET', 'SETS' * 5, 'S+T'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-SL8 ') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not an ordering code', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('HPTSS8', 'HPTLD8-50-SET', 'SHPTCUL8-SET'):
            values = READERS[rhai_reader.read(GEN.dir, code)[0]].parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + ('' if values['set_code'] == 'NONE' else '-' + values['set_code']), code)


class Package(unittest.TestCase):
    def test_the_four_designs(self):
        self.assertEqual(sorted(p.name for p in (GEN.dir / 'parametric').iterdir()), sorted(DESIGNS))
        for design in DESIGNS:
            folder = GEN.dir / 'parametric' / design
            manifest = tomllib.loads((folder / 'generator.toml').read_text())
            self.assertEqual(manifest['id'], design)
            self.assertLessEqual(len(manifest['name']), 128)
            self.assertEqual(recipe_static.check(folder), [])
            names = [c['params']['name'] for c in commands(design) if c['command'] == 'parameters.add']
            self.assertNotIn('g', names)
            self.assertLessEqual(len(names), 64)
            bodies = {c['params'].get('body_name') for c in commands(design) if c['command'].startswith('solid.')} - {None}
            self.assertEqual(bodies, {'Main'})
            self.assertEqual({c['params']['name'] for c in commands(design) if c['command'] == 'config.row'},
                             {k for k, t in cat.TYPES.items() if 'hptss8-' + t['design'] == design})
        self.assertLessEqual(len(tomllib.loads((GEN.dir / 'generator.toml').read_text())['name']), 128)

    def test_the_designs_share_one_reader(self):
        self.assertEqual(len({(GEN.dir / 'parametric' / d / 'generator.rhai').read_text() for d in DESIGNS}), 1)

    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)


if __name__ == '__main__':
    unittest.main()
