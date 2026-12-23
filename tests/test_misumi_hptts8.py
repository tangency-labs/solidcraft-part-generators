"""MISUMI HFS8-45 sheet metal brackets: the printed values, the check (swapped letters, mirror images), the four recipes and the two code readers."""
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

ID = 'misumi.hptts8.sheet-bracket'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
READERS = rhai_reader.readers(GEN.dir)
DESIGNS = ['hptts8-' + d for d in cat.DESIGNS]
PLANES = {'XY': ([0, 0, 0], [1, 0, 0], [0, 1, 0]), 'YZ': ([0, 0, 0], [0, 1, 0], [0, 0, 1])}

# 2019 US p.2830, the T column, typed from the page.
THICKNESS = {'HPTTS8': 3.2, 'SHPTTS8': 3, 'HPTTD8-45': 3.2, 'HPTPS8': 3.2, 'HPTBS8': 4.5, 'SHPTBS8': 4, 'SHPTBD8-45': 4, 'HPTGS8': 4.5}
OUTSIDE = {'HPTTS8': (100, 90), 'HPTTD8-45': (225, 180), 'HPTPS8': (100, 150), 'HPTBS8': (35, 40, 40), 'SHPTBD8-45': (85, 45, 45), 'HPTGS8': (38, 275, 275)}
HOLE = 4.5                                    # radius of every printed hole and slot end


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
        self.assertEqual(sorted(cat.TYPES), sorted(cat.SIZES))

    def test_steel_and_stainless_share_the_outline(self):
        for a, b in (('HPTTS8', 'SHPTTS8'), ('HPTBS8', 'SHPTBS8')):
            one, two = cat.SIZES[a], cat.SIZES[b]
            self.assertEqual({k: v for k, v in one.items() if k not in ('key', 'plate_t')}, {k: v for k, v in two.items() if k not in ('key', 'plate_t')})

    def test_figures_as_printed(self):
        """Typed from the drawings; an empty cell is a letter the figure does not have."""
        figures = {
            'HPTTS8': dict(bar_l=100, bar_w=28, total=90, stem_w=28, half=50, chamfer=5, hole_d=9, bar_end=10, bar_side=14, bar_pitch='', stem_side='',
                           stem_end=10, stem_pitch=30),
            'HPTTD8-45': dict(bar_l=225, bar_w=88, total=180, stem_w=88, half='', chamfer=5, hole_d=9, bar_end=21.5, bar_side=21.5, bar_pitch=45,
                              stem_side=21.5, stem_cross=45, stem_end=19, stem_pitch=45),
            'HPTPS8': dict(across=100, total=150, bar_w=28, arm_w=28, chamfer=5, hole_d=9, end=10, first=10, pitch=25),
            'HPTBS8': dict(foot=40, upright=40, width=35, corner_r=2, hole_d=9, hole_at=25, hole_side=17.5, slot_w=9, slot_pitch='', up_start=19.5, up_long=6),
            'SHPTBD8-45': dict(foot=45, upright=45, width=85, corner_r=2, hole_d=9, hole_at=25, hole_side='', hole_pitch=45, slot_w=9, slot_pitch=45,
                               up_start=22, up_long=6),
            'HPTGS8': dict(total=275, rise=200, width=38, chamfer=5, hole_d=9, hole_side=19, first_at=17.5, pitch=40)}
        for key, want in figures.items():
            row = cat.SIZES[key]
            self.assertEqual({k: '' if row[k] in ('', None) else row[k] for k in want}, want, key)

    def test_holes_match_the_printed_screw_count(self):
        for key, kind in cat.TYPES.items():
            openings = sum('Hole' in p['name'] or 'Slot' in p['name'] for p in solids(key)[0])
            self.assertEqual(openings, kind['screw_qty'], key)
            self.assertEqual(kind['screw_qty'], kind['nut_qty'], key)

    def test_materials_and_finish(self):
        for key, kind in cat.TYPES.items():
            stainless = key.startswith('S')
            self.assertEqual(kind['material'], '304 stainless steel' if stainless else 'low carbon steel')
            self.assertEqual(kind['surface'], 'none printed' if stainless else 'bright chromate plating')
            self.assertEqual((kind['set_screw'], kind['set_nut']), ('SCB', 'HNTTSN') if stainless else ('CBM', 'HNTT'))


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
        for code in ('HPTBS8', 'SHPTBD8-45'):
            parts, n = solids(code)
            for part in parts:
                radii = {round(circle(p[1], p[3], p[2])[1], 5) for p in part.get('sketch', {}).get('pieces', []) if p[0] == 'arc'}
                if radii:
                    want = {4.5} if 'Slot' in part['name'] else {2.4, 1.2} if part['name'] == 'Plate' else {2}
                    self.assertEqual(radii, want, (code, part['name']))

    def test_cuts_pass_through_one_plate_only(self):
        for code in cat.TYPES:
            parts, n = solids(code)
            t = n['plate_t']
            slabs = {(-1, t + 1)} | ({(n['total'] - t - 1, n['total'] + 1)} if 'rise' in n else set())
            for part in parts:
                if part['cut']:
                    if 'sketch' in part:
                        axis = next(i for i in range(3) if part['sketch']['normal'][i])
                        start = part['sketch']['origin'][axis]
                        ends = sorted((start, start + part['length'] * part['sketch']['normal'][axis]))
                    else:
                        start = part['base'][part['axis']]
                        ends = [start, start + part['length']]
                    self.assertTrue(any(math.dist(ends, slab) < 1e-9 for slab in slabs), (code, part['name'], ends))

    def test_bend_radii_are_the_scaled_ones(self):
        """Arc sizes of the side views in PDF points (2019 US p.2830) over every printed length of the same figure in that direction:
        (points, printed mm). The smallest result, rounded down to 0.1 mm."""
        across = {'HPTBS8': [(17.47, 40), (14.94, 35), (11.74, 25), (4.12, 9)],
                  'SHPTBD8-45': [(18.05, 45), (33.4, 85), (17.61, 45), (12.36, 25), (4.12, 9)]}
        up = {'HPTBS8': [(17.48, 40), (14.68, 35), (7.5, 17.5), (2.91, 6), (8.77, 19.5)],
              'SHPTBD8-45': [(17.47, 45), (29.49, 85), (14.66, 45), (2.91, 6), (8.75, 22)]}
        scaled = {r['name']: float(r['value']) for r in csv.DictReader((GEN.dir / 'data/scaled.csv').open())}
        for name, x, y in (('bend_ro', 1.2, 1.2), ('bend_ri', .60, .59)):
            smallest = min(min(min(x * mm / pt for pt, mm in across[k]), min(y * mm / pt for pt, mm in up[k])) for k in across)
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
        for a, b in (('HPTTS8', 'SHPTTS8'), ('HPTBS8', 'SHPTBS8')):
            self.assertTrue(any(n.startswith('T ') for n in failed(b, built(a))), b)
            self.assertTrue(any(n.startswith('T ') for n in failed(a, built(b))), a)

    def test_every_printed_size_is_checked(self):
        """A part with one parameter 0.1 mm off fails; the scaled bend radii are the only parameters that may differ."""
        for code in THICKNESS:
            numbers = solids(code)[1]
            for name in numbers:
                if name in ('bend_ro', 'bend_ri'):
                    self.assertEqual(failed(code, built(code, {name: numbers[name] + .1})), [], (code, name))
                elif cat.SIZES[code].get(name) not in ('', None):
                    self.assertTrue(failed(code, built(code, {name: numbers[name] + .1})), (code, name))

    def test_swapped_letters_fail(self):
        swaps = {'HPTTS8': [('bar_l', 'total'), ('bar_end', 'bar_side'), ('stem_end', 'stem_pitch'), ('bar_w', 'stem_pitch')],
                 'HPTTD8-45': [('bar_l', 'total'), ('stem_end', 'stem_pitch'), ('bar_side', 'bar_pitch')],
                 'HPTPS8': [('across', 'total'), ('first', 'pitch'), ('end', 'pitch')],
                 'HPTBS8': [('up_start', 'up_long'), ('hole_at', 'up_start'), ('width', 'foot'), ('hole_side', 'hole_at')],
                 'SHPTBD8-45': [('up_start', 'up_long'), ('hole_at', 'up_start'), ('width', 'foot')],
                 'HPTGS8': [('first_at', 'pitch'), ('rise', 'total'), ('hole_side', 'first_at')]}
        for code, pairs in swaps.items():
            numbers = solids(code)[1]
            for a, b in pairs:
                self.assertTrue(failed(code, built(code, {a: numbers[b], b: numbers[a]})), (code, a, b))

    def test_mirror_images_fail(self):
        """T plates top to bottom, the angles and the brace end to end."""
        top_bottom = lambda p: [p[0], -p[1], p[2]]
        for code in ('HPTTS8', 'HPTTD8-45', 'HPTBS8', 'SHPTBD8-45', 'HPTGS8'):
            self.assertTrue(failed(code, moved(code, top_bottom)), code)

    def test_turned_t_plates_in_the_same_box_fail(self):
        for code, size in (('HPTTS8', 90), ('HPTTD8-45', 180)):
            measurement, faces = built(code)
            for f in faces:
                spot = f['cylinder']['origin'] if 'cylinder' in f else f['centroid']
                spot[1] = size - spot[1]
                if 'plane_normal' in f:
                    f['plane_normal'][1] *= -1
            names = failed(code, (measurement, faces))
            self.assertTrue(any('hole' in n for n in names), code)
            self.assertTrue(any('edge' in n for n in names), code)

    def test_round_holes_in_the_wrong_leg_fail(self):
        for code in ('HPTBS8', 'SHPTBS8', 'SHPTBD8-45'):
            names = failed(code, moved(code, lambda p: [p[0], p[2], p[1]]))
            self.assertTrue(any(n.startswith('round holes of the foot') for n in names), code)
            self.assertTrue(any(n.startswith('upright slot') for n in names), code)

    def test_a_turned_cross_fails(self):
        self.assertTrue(failed('HPTPS8', moved('HPTPS8', lambda p: [p[1], p[0], p[2]])))

    def test_plate_on_the_wrong_side_of_the_brace_line_fails(self):
        measurement, faces = built('HPTGS8')
        for f in faces:
            n = f.get('plane_normal')
            if n and abs(abs(n[1]) - abs(n[2])) < 1e-9:
                f['centroid'][1] += 4.5 / math.sqrt(2)
                f['centroid'][2] -= 4.5 / math.sqrt(2)
        self.assertEqual(failed('HPTGS8', (measurement, faces)), ['slope, upper face one T above'])

    def test_a_missing_or_extra_hole_fails(self):
        for code in THICKNESS:
            measurement, faces = built(code)
            at = next(i for i, f in enumerate(faces) if 'cylinder' in f and abs(f['cylinder']['radius'] - HOLE) < 1e-6)
            self.assertTrue(failed(code, (measurement, faces[:at] + faces[at + 1:])), code)
            extra = {'surface_type': 'cylinder', 'cylinder': {**faces[at]['cylinder'], 'origin': [3.3, 4.4, 5.5]}}
            self.assertTrue(failed(code, (measurement, [*faces, extra])), code)

    def test_a_missing_chamfer_fails(self):
        for code, count in (('HPTTS8', 6), ('HPTTD8-45', 6), ('HPTPS8', 8), ('HPTGS8', 4)):
            rows = [r[1] for r in verdicts(code) if re.match(r'C\d ', r[1])]
            self.assertEqual(len(rows), count, code)
            self.assertTrue(set(rows) <= set(failed(code, built(code, {'chamfer': 1}))), code)

    def test_a_blind_hole_fails(self):
        for code in ('HPTTS8', 'HPTPS8', 'HPTBS8'):
            measurement, faces = built(code)
            spot = next(f['cylinder']['origin'] for f in faces if 'cylinder' in f and abs(f['cylinder']['radius'] - HOLE) < 1e-6 and f['cylinder']['axis'][2])
            floor = {'surface_type': 'plane', 'plane_normal': [0, 0, 1], 'centroid': [spot[0], spot[1], 1]}
            self.assertEqual(failed(code, (measurement, [*faces, floor])), ['openings along Z go through the plate: floors found'], code)

    def test_sizes_that_are_not_printed_are_never_a_pass(self):
        for code, words in {'HPTTD8-45': ['stem along the bar'], 'HPTPS8': ['upright arm along', 'bar across along', 'bar holes across', 'arm holes across'],
                            'HPTBS8': ['bend radii', 'upright slots'], 'SHPTBD8-45': ['bend radii', 'upright slots', 'foot holes'],
                            'HPTGS8': ['bend radii', 'foot tab holes across']}.items():
            gaps = [r[1] for r in verdicts(code) if label(r[0]) == 'GAP']
            for word in words:
                self.assertTrue(any(g.startswith(word) for g in gaps), (code, word))

    def test_the_brace_foot_holes_are_not_judged_across_the_width(self):
        """19 is drawn in the view of the top tab only. The two foot holes still have to lie in one line."""
        for shifts, fails in (((3, 3), False), ((3, 0), True)):
            measurement, faces = built('HPTGS8')
            foot = [f['cylinder'] for f in faces if 'cylinder' in f and abs(f['cylinder']['radius'] - HOLE) < 1e-6 and f['cylinder']['axis'][2]]
            self.assertEqual(len(foot), 2)
            for hole, dx in zip(foot, shifts):
                hole['origin'] = [hole['origin'][0] + dx, *hole['origin'][1:]]
            self.assertEqual(bool(failed('HPTGS8', (measurement, faces))), fails, shifts)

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
        self.assertGreaterEqual(len(lines), 10)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            self.assertEqual(self.same(code), (None, message), code)

    def test_unlisted_forms_name_the_listed_one(self):
        for typ, other in {'SHPTTD8-45': 'HPTTD8-45', 'SHPTPS8': 'HPTPS8', 'SHPTGS8': 'HPTGS8', 'HPTBD8-45': 'SHPTBD8-45', 'HPTTD8': 'HPTTD8-45',
                           'SHPTBD8': 'SHPTBD8-45'}.items():
            for code in (typ, typ + '-SET'):
                got, message = self.same(code)
                self.assertIsNone(got, code)
                self.assertIn(f'did you mean {other}?', message, code)

    def test_other_alterations_are_refused(self):
        for code in ('HPTTS8-SST', 'HPTTD8-45-C', 'HPTGS8-SET-SET', 'SHPTBD8-45-SET5'):
            self.assertIn('is not a printed alteration; printed: SET (2019 US catalog p.2830)', self.same(code)[1])

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(2830)
        kinds = [*cat.TYPES, *cat.REFUSED, 'HPTTS5', 'HPTTS', 'hptbs8', 'HPTB8', 'HPTTD8-4']
        for _ in range(600):
            code = rng.choice(kinds) + rng.choice(['', '', '-', ' ', '.', '--', '_']) + rng.choice(['', 'SET', 'set', 'SST', 'C', '45', 'SET-', '-SET', 'SETS' * 5, 'S+T'])
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-SL8 ') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not an ordering code', code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_a_design_reads_back_as_its_code(self):
        for code in ('HPTTD8-45', 'SHPTBD8-45-SET'):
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
                             {k for k, t in cat.TYPES.items() if 'hptts8-' + t['design'] == design})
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
