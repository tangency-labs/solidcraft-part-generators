"""MISUMI HFS6 sheet metal plates and brackets: the printed values, the check (swapped letters, mirror images), the seven recipes and the two code readers."""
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

ID = 'misumi.hptss6.sheet-bracket'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = ['hptss6-' + d for d in cat.DESIGNS]
PLANES = {'XY': ([0, 0, 0], [1, 0, 0], [0, 1, 0]), 'YZ': ([0, 0, 0], [0, 1, 0], [0, 0, 1])}

# 2019 US pp.2754 and 2755, the T column, typed from the page.
THICKNESS = {'HPTSS6': 3.2, 'SHPTSS6': 3, 'HPTSSL6': 3.2, 'SHPTSSL6': 3, 'HPTLS6': 3.2, 'SHPTLS6': 3, 'HPTLD6-50': 3.2, 'HPTLD6': 3.2, 'HPTCUL6': 2.3,
             'SHPTCUL6': 2, 'HPTTS6': 3.2, 'SHPTTS6': 3, 'HPTTD6': 3.2, 'HPTPS6': 3.2, 'HPTBS6': 3.2, 'SHPTBS6': 3, 'HPTBD6': 3.2, 'SHPTBD6': 3,
             'HPTBD6-50': 3.2, 'HPTBDW6': 4.5, 'SHPTBDW6': 4, 'HPTGS6': 3.2}
NO_SET = ('HPTBDW6', 'SHPTBDW6')              # not in the part number list of the set, p.2755
OUTSIDE = {'HPTSS6': (55, 25), 'HPTSSL6': (115, 25), 'HPTLS6': (85, 85), 'HPTLD6-50': (120, 120), 'HPTLD6': (120, 120), 'HPTCUL6': (120, 120),
           'HPTTS6': (100, 90), 'HPTTD6': (150, 120), 'HPTPS6': (100, 150), 'HPTBS6': (25, 30, 30), 'HPTBD6': (55, 30, 30), 'HPTBD6-50': (45, 30, 30),
           'HPTBDW6': (55, 60, 60), 'HPTGS6': (28, 205, 205)}


def a_hole(face):
    """A round face of a hole (dia 7 or 6.6) or of a slot end (7 wide)."""
    return 'cylinder' in face and min(abs(face['cylinder']['radius'] - radius) for radius in (3.5, 3.3)) < 1e-6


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
            'HPTSS6': dict(length=55, width=25, corner_r=2, hole_d=7, pitch=30, holes=2),
            'HPTSSL6': dict(length=115, width=25, corner_r=2, hole_d=7, pitch=30, holes=4),
            'HPTLS6': dict(leg=85, band=28, chamfer=5, hole_d=6.6, side=14, cross='', end=10, pitch=28),
            'HPTLD6-50': dict(leg=120, band=48, chamfer=5, hole_d=6.6, side=14, cross=20, end=14, pitch=20),
            'HPTLD6': dict(leg=120, band=58, chamfer=5, hole_d=6.6, side=14, cross=30, end=14, pitch=30),
            'HPTCUL6': dict(leg=120, end_w=26, chamfer=2, hole_d=7, side=13, step=25, span=69),
            'HPTTS6': dict(bar_l=100, bar_w=28, total=90, stem_w=28, half=50, chamfer=5, hole_d=6.6, bar_end=10, bar_side=14, bar_pitch='', stem_side='',
                           stem_end=10, stem_pitch=30),
            'HPTTD6': dict(bar_l=150, bar_w=58, total=120, stem_w=58, half='', chamfer=5, hole_d=6.6, bar_end=14, bar_side=14, bar_pitch=30, stem_side=14,
                           stem_cross=30, stem_end=10, stem_pitch=30),
            'HPTPS6': dict(across=100, total=150, bar_w=28, arm_w=28, chamfer=5, hole_d=6.6, end=10, first=10, pitch=25),
            'HPTBS6': dict(foot=30, upright=30, width=25, corner_r=2, hole_d=7, hole_at=20, hole_side=12.5, slot_w=7, slot_pitch='', up_start=15,
                           up_long=5, up_gap='', foot_start='', bend='round'),
            'HPTBD6': dict(foot=30, upright=30, width=55, corner_r=2, hole_d=7, hole_at=20, hole_side='', hole_pitch=30, slot_w=7, slot_pitch=30,
                           up_start=15, up_long=5, up_gap='', foot_start='', bend='round'),
            'HPTBD6-50': dict(foot=30, upright=30, width=45, corner_r=2, hole_d=7, hole_at=20, hole_side='', hole_pitch=20, slot_w=7, slot_pitch=20,
                              up_start=15, up_long=5, up_gap='', foot_start='', bend='sharp'),
            'HPTBDW6': dict(foot=60, upright=60, width=55, corner_r=2, hole_d='', slot_w=7, slot_pitch=30, up_start=15, up_long=5, up_gap=25,
                            up_second=5, foot_start=15, foot_long=5, foot_gap=25, foot_second=5, bend='round'),
            'HPTGS6': dict(total=205, rise=150, width=28, chamfer=3, hole_d=7, hole_side=14, first_at=12.5, pitch=30)}
        for key, want in figures.items():
            row = cat.SIZES[key]
            self.assertEqual({k: '' if row[k] in ('', None) else row[k] for k in want}, want, key)
        self.assertEqual(set(figures), {steel(k) for k in cat.SIZES})

    def test_holes_match_the_printed_screw_count(self):
        """One opening per screw: 8 for HPTTD6, HPTLD6 and HPTBDW6."""
        for key, kind in cat.TYPES.items():
            openings = sum('Hole' in p['name'] or 'Slot' in p['name'] for p in solids(key)[0])
            self.assertEqual(openings, kind['screw_qty'], key)
            self.assertEqual(kind['screw_qty'], kind['nut_qty'], key)

    def test_materials_and_finish(self):
        for key, kind in cat.TYPES.items():
            stainless = key.startswith('S')
            self.assertEqual(kind['material'], '304 stainless steel' if stainless else 'low carbon steel or equivalent' if kind['design'] in ('angle', 'brace')
                             else 'low carbon steel')
            self.assertEqual(kind['surface'], 'none printed' if stainless else 'trivalent chromate' if key in ('HPTCUL6', 'HPTLD6-50', 'HPTBD6-50')
                             else 'bright chromate plating')
            self.assertEqual((kind['set_screw'], kind['set_nut']), ('SCB', 'HNTTSN') if stainless else ('CBM', 'HNTT'))
            self.assertEqual(kind['set'], 'no' if key in NO_SET else 'yes', key)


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
                    want = n['slot_w'] / 2 if 'Slot' in part['name'] else {'BendOutside': 1.9, 'BendInside': 0.9}.get(part['name'], n.get('corner_r'))
                    self.assertEqual(radii, {want}, (code, part['name']))

    def test_only_the_angle_drawn_sharp_has_a_sharp_bend(self):
        for code, kind in cat.TYPES.items():
            if kind['design'] == 'angle':
                bends = {p['name'] for p in solids(code)[0]} & {'BendOutside', 'BendInside'}
                self.assertEqual(bends, set() if code == 'HPTBD6-50' else {'BendOutside', 'BendInside'}, code)

    def test_cuts_pass_through_one_plate_only(self):
        """Every cut starts 1 mm before one face of the plate and ends 1 mm behind the other."""
        for code in cat.TYPES:
            parts, n = solids(code)
            t = n['plate_t']
            slabs = {(-1, t + 1)} | ({(n['total'] - t - 1, n['total'] + 1)} if 'rise' in n else set())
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
        for code in ('HPTSS6', 'HPTSSL6'):
            self.assertEqual({p['base'][1] for p in solids(code)[0] if 'base' in p}, {0})
        for code, axis in (('HPTBS6', 0), ('HPTBD6', 0), ('HPTTD6', 0)):
            xs = [p['base'][axis] for p in solids(code)[0] if 'base' in p]
            self.assertAlmostEqual(sum(xs), 0)
        slot = [q[1][0] for p in solids('HPTBS6')[0] if p['name'] == 'UprightSlotSingle' for q in p['sketch']['pieces']]
        self.assertAlmostEqual(max(slot) + min(slot), 0)

    def test_bend_radii_are_the_scaled_ones(self):
        """Arc sizes of the side views in PDF points (2019 US p.2755) over every printed length of the same figure in that direction:
        (points, printed mm). The smallest result, rounded down to 0.1 mm."""
        across = [((1.07, .54), [(15.60, 30), (13.31, 25), (10.30, 20)]),
                  ((1.06, .53), [(16.11, 30), (29.21, 55), (15.72, 30)]),
                  ((1.05, .52), [(31.28, 60), (29.06, 55), (7.82, 15), (12.92, 25)])]
        up = [((1.07, .54), [(15.61, 30), (13.11, 25), (7.84, 15), (2.60, 5)]),
              ((1.06, .53), [(15.60, 30), (7.83, 15), (2.60, 5)]),
              ((1.05, .52), [(30.83, 60), (28.55, 55), (15.43, 30)])]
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
        swaps = {'HPTSS6': [('length', 'width'), ('pitch', 'width')], 'HPTLS6': [('side', 'end_at'), ('end_at', 'pitch')],
                 'HPTLD6': [('cross', 'end_at'), ('band', 'pitch')], 'HPTLD6-50': [('side', 'cross'), ('end_at', 'pitch')],
                 'HPTCUL6': [('side', 'step'), ('step', 'span'), ('end_w', 'step')],
                 'HPTTS6': [('bar_l', 'total'), ('bar_end', 'bar_side'), ('stem_end', 'stem_pitch')],
                 'HPTTD6': [('bar_l', 'total'), ('stem_end', 'stem_pitch'), ('stem_side', 'stem_end')],
                 'HPTPS6': [('across', 'total'), ('first', 'pitch'), ('end', 'pitch')],
                 'HPTBS6': [('up_start', 'up_long'), ('hole_at', 'up_start'), ('width', 'foot')], 'HPTBD6': [('up_start', 'up_long'), ('hole_at', 'up_start')],
                 'HPTBDW6': [('up_start', 'up_gap'), ('foot_start', 'foot_gap'), ('up_start', 'up_long')],
                 'HPTGS6': [('first_at', 'pitch'), ('rise', 'total'), ('hole_side', 'first_at')]}
        for code, pairs in swaps.items():
            numbers = solids(code)[1]
            for a, b in pairs:
                self.assertTrue(failed(code, built(code, {a: numbers[b], b: numbers[a]})), (code, a, b))

    def test_mirror_images_fail(self):
        """L plates and the gusset left to right, T plates top to bottom, the angles and the brace end to end."""
        left_right, top_bottom = lambda p: [-p[0], p[1], p[2]], lambda p: [p[0], -p[1], p[2]]
        for code, where in (('HPTLS6', left_right), ('HPTLD6', left_right), ('HPTCUL6', left_right), ('HPTTS6', top_bottom), ('HPTTD6', top_bottom),
                            ('HPTBS6', top_bottom), ('HPTBDW6', top_bottom), ('HPTGS6', top_bottom)):
            self.assertTrue(failed(code, moved(code, where)), code)

    def test_mirror_images_in_the_same_box_fail(self):
        """The mirrored part moved back over the printed box: only the places of the holes, slots and edges tell."""
        def flip(axis, size):
            return lambda p, point=True: [v if i != axis else size - v for i, v in enumerate(p)]
        for code, axis, size in (('HPTLS6', 0, 85), ('HPTLD6', 1, 120), ('HPTCUL6', 0, 120), ('HPTTS6', 1, 90), ('HPTTD6', 1, 120)):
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
        """HPTBS6 and HPTBD6 have the round holes in the foot and the slots in the upright."""
        for code in ('HPTBS6', 'HPTBD6', 'SHPTBS6', 'SHPTBD6'):
            names = failed(code, moved(code, lambda p: [p[0], p[2], p[1]]))
            self.assertTrue(any(n.startswith('round holes of the foot') for n in names), code)
            self.assertTrue(any(n.startswith('upright slot') for n in names), code)

    def test_the_two_legs_of_the_eight_slot_angle_are_alike(self):
        self.assertEqual(failed('HPTBDW6', moved('HPTBDW6', lambda p: [p[0], p[2], p[1]])), [])

    def test_slots_counted_from_the_free_end_fail(self):
        measurement, faces = built('HPTBDW6')
        for f in faces:
            if a_hole(f) and f['cylinder']['axis'][2] == 1:
                f['cylinder']['origin'][1] = 60 - f['cylinder']['origin'][1]
        self.assertTrue(any(n.startswith('foot near slot') for n in failed('HPTBDW6', (measurement, faces))))

    def test_plate_on_the_wrong_side_of_the_brace_line_fails(self):
        """The printed 150 lie on the lower right skin; one plate thickness lower, the upper face lies where the lower one belongs."""
        measurement, faces = built('HPTGS6')
        for f in faces:
            n = f.get('plane_normal')
            if n and abs(abs(n[1]) - abs(n[2])) < 1e-9:
                f['centroid'][1] += 3.2 / math.sqrt(2)
                f['centroid'][2] -= 3.2 / math.sqrt(2)
        self.assertEqual(failed('HPTGS6', (measurement, faces)), ['slope, upper face one T above'])

    def test_a_missing_or_extra_hole_fails(self):
        for code in THICKNESS:
            measurement, faces = built(code)
            at = next(i for i, f in enumerate(faces) if a_hole(f))
            self.assertTrue(failed(code, (measurement, faces[:at] + faces[at + 1:])), code)
            extra = {'surface_type': 'cylinder', 'cylinder': {**faces[at]['cylinder'], 'origin': [3.3, 4.4, 5.5]}}
            self.assertTrue(failed(code, (measurement, [*faces, extra])), code)

    def test_a_missing_chamfer_fails(self):
        for code, count in (('HPTLS6', 5), ('HPTLD6', 5), ('HPTCUL6', 3), ('HPTTS6', 6), ('HPTTD6', 6), ('HPTPS6', 8), ('HPTGS6', 4)):
            rows = [r[1] for r in verdicts(code) if re.match(r'C\d ', r[1])]
            self.assertEqual(len(rows), count, code)
            self.assertTrue(set(rows) <= set(failed(code, built(code, {'chamfer': 1}))), code)

    def test_a_blind_hole_fails(self):
        for code in ('HPTSS6', 'HPTCUL6', 'HPTBS6'):
            measurement, faces = built(code)
            spot = next(f['cylinder']['origin'] for f in faces if a_hole(f) and f['cylinder']['axis'][2])
            floor = {'surface_type': 'plane', 'plane_normal': [0, 0, 1], 'centroid': [spot[0], spot[1], 1]}
            self.assertEqual(failed(code, (measurement, [*faces, floor])), ['openings along Z go through the plate: floors found'], code)

    def test_sizes_that_are_not_printed_are_never_a_pass(self):
        for code, words in {'HPTSS6': ['hole row'], 'HPTTD6': ['stem along the bar'], 'HPTBS6': ['bend radii', 'upright slots'],
                            'HPTBD6': ['bend radii', 'upright slots', 'foot holes'], 'HPTBD6-50': ['bend radii'], 'HPTBDW6': ['bend radii', 'upright slots'],
                            'HPTPS6': ['upright arm along', 'bar across along', 'bar holes across', 'arm holes across'],
                            'HPTGS6': ['bend radii', 'foot tab holes across']}.items():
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
            for code in (typ,) if typ in NO_SET else (typ, typ + '-SET'):
                self.assertEqual(self.same(code), (code, None))
                self.assertEqual(self.same(code.lower()), (code, None))
                self.assertEqual(registry.find(code).id, ID)

    def test_sample_refusals_state_their_reason(self):
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreaterEqual(len(lines), 15)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message), code)

    def test_types_without_a_printed_size_are_refused(self):
        for typ, words in {'HPTSD6': 'hole pitch', 'HPTLN6': 'holes in the foot', 'HPTUL6': 'height of its flange', 'HPTWUL6': 'end widths'}.items():
            for code in (typ, 'S' + typ, typ + '-SET', typ + 'SET', typ + '-X'):
                got, message = self.same(code)
                self.assertIsNone(got, code)
                self.assertIn(words, message, code)
                self.assertIn('not printed', message, code)

    def test_stainless_types_that_are_not_listed_name_the_steel_one(self):
        for typ in ('HPTLD6', 'HPTLD6-50', 'HPTTD6', 'HPTPS6', 'HPTBD6-50', 'HPTGS6'):
            self.assertIn(f'did you mean {typ}?', self.same('S' + typ)[1])

    def test_other_alterations_are_refused(self):
        for code in ('HPTSS6-SST', 'HPTTD6-C', 'HPTGS6-SET-SET', 'HPTBS6-SET6'):
            self.assertIn('is not a printed alteration; printed: SET', self.same(code)[1])
        self.assertIn('p.2754', self.same('HPTLS6-C')[1])
        self.assertIn('p.2755', self.same('HPTBS6-C')[1])

    def test_the_set_is_refused_where_the_page_does_not_list_it(self):
        for typ in NO_SET:
            self.assertIn(f'the screw and nut set is not listed for {typ}', self.same(typ + '-SET')[1])
            self.assertIn(f'no alteration is printed for {typ}', self.same(typ + '-C')[1])

    def test_a_hyphen_that_is_missing_or_moved_names_the_listed_code(self):
        for code, listed in {'HPTSS6SET': 'HPTSS6-SET', 'HPTBD650': 'HPTBD6-50', 'HPTLD650-SET': 'HPTLD6-50-SET', 'HPTLD6-50SET': 'HPTLD6-50-SET',
                             'HPTLD6 50': 'HPTLD6-50'}.items():
            self.assertIn(f': did you mean {listed}?', self.same(code)[1], code)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2754)
        kinds = [*cat.TYPES, *cat.REFUSED, 'HPTSS5', 'HPTSS', 'hptbs6', 'HPTB6', 'HPTLD6-5', 'HPTBD650']
        for _ in range(600):
            code = rng.choice(kinds) + rng.choice(['', '', '-', ' ', '.', '--', '_']) + rng.choice(['', 'SET', 'set', 'SST', 'C', '50', '50-SET', '50SET', '6', 'SET-', '-SET', 'SETS' * 5, 'S+T'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-SL6 ') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not an ordering code', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('HPTSS6', 'HPTLD6-50-SET', 'SHPTBD6-SET'):
            values = READERS[rhai_reader.read(GEN.dir, code)[0]].parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + ('' if values['set_code'] == 'NONE' else '-' + values['set_code']), code)


class Package(unittest.TestCase):
    def test_the_seven_designs(self):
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
                             {k for k, t in cat.TYPES.items() if 'hptss6-' + t['design'] == design})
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
