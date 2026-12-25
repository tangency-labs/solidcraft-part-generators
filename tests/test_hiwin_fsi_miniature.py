"""HIWIN FSI miniature ball screws: the printed values, the check on the recipe's own shape, wrong shapes, and the two code readers."""
import copy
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
from tests import rhai_reader, thread_picks

ID = 'hiwin.fsi.miniature-ball-screw'
DES = 'fsi-miniature-ball-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGN = GEN.dir / 'parametric' / DES
READER = rhai_reader.readers(GEN.dir)[DES]
RECIPE = json.loads((DESIGN / f'{DES}.recipe.json').read_text())['commands']
ROWS = {c['params']['name']: c['params']['values'] for c in RECIPE if c['command'] == 'config.row'}
CODES = ('R6-1.0T3-FSI-65-105-0.008', 'R8-2T3-FSI-110-168-0.008', 'R10-2.5T3-FSI-100-158-0.008', 'R12-2T3-FSI-310-380-0.008', 'R14-4T3-FSI-148-230-0.008')
LONG = 'R14-4T3-FSI-148-230-0.008'

# HIWIN S99TE22-2009 pp.88-97, typed from the drawings.
# Page; left journal; thread, its length; seat; collar and its chamfer (length, degrees); flats; neck and collar face to ball thread.
LEFT = {
    '6-1.0T3': (88, 4.5, 7.5, 'M6x0.75', 7, 6, 22.5, 9.5, 7, .3, 45, 8, 3, None, 10), '8-1.0T3': (89, 6, 10, 'M8x1', 9, 8, 27, 11.5, 8, .2, 45, 10, 4, 7, 12),
    '8-1.5T3': (90, 6, 10, 'M8x1', 9, 8, 27, 11.5, 8, .2, 45, 10, 4, 6.5, 12), '8-2T3': (91, 6, 10, 'M8x1', 9, 8, 27, 11.5, 8, .2, 45, 10, 4, 6.5, 12),
    '10-2T3': (92, 6, 10, 'M8x1', 9, 8, 27, 11.5, 8, .2, 45, 10, 4, 8, 12), '10-2.5T3': (93, 6, 10, 'M8x1', 9, 8, 27, 11.5, 8, .2, 45, 10, 4, 7.5, 12),
    '12-2T3': (94, 8, 15, 'M10x1', 10, 10, 30, 14, 10, .2, 45, 12, 5, 10, 15), '12-2.5T3': (95, 8, 15, 'M10x1', 10, 10, 30, 14, 10, .2, 45, 12, 5, 10, 15),
    '14-2T3': (96, 10, 15, 'M12x1', 10, 12, 30, 15, 10, .2, 45, 12, 5, 11, 14), '14-4T3': (97, 10, 15, 'M12x1', 10, 12, 30, 15, 10, .5, 30, 12, 5, 11, 15),
}
# Chamfer of the right shoulder; right journal; groove: far wall, width, floor. By shaft diameter.
RIGHT = {6: (.2, None, 0, None, None, None), 8: (.2, 6, 9, 6.8, .8, 5.7), 10: (None, 6, 9, 6.8, .8, 5.7), 12: (None, 8, 10, 7.9, .9, 7.6), 14: (.2, 10, 22, 9.15, 1.15, 9.6)}
# Nut: barrel, length, flange diameter, thickness, width over the flats, bolt hole, hole circle.
NUT = {'6-1.0T3': (12, 15, 24, 3.5, 16, 3.4, 18), '8-1.0T3': (14, 16, 27, 4, 18, 3.4, 21), '8-1.5T3': (15, 22, 28, 4, 19, 3.4, 22), '8-2T3': (16, 26, 29, 4, 20, 3.4, 23),
       '10-2T3': (18, 28, 35, 5, 22, 4.5, 27), '10-2.5T3': (19, 32, 36, 5, 23, 4.5, 28), '12-2T3': (20, 28, 37, 5, 24, 4.5, 29), '12-2.5T3': (21, 32, 38, 5, 25, 4.5, 30),
       '14-2T3': (21, 28, 40, 6, 26, 5.5, 31), '14-4T3': (26, 33, 45, 6, 28, 5.5, 36)}
# Stroke, L1, L2, L3 of every printed code.
O8 = ((40, 80, 92, 138), (70, 110, 122, 168), (100, 140, 152, 198), (150, 190, 202, 248))
O10 = ((50, 100, 112, 158), (100, 150, 162, 208), (150, 200, 212, 258), (200, 250, 262, 308))
O12 = ((50, 110, 125, 180), (100, 160, 175, 230), (150, 210, 225, 280), (200, 260, 275, 330), (250, 310, 325, 380))
OFFERS = {'6-1.0T3': ((40, 65, 75, 105), (70, 95, 105, 135), (100, 125, 135, 165)), '8-1.0T3': O8, '8-1.5T3': O8, '8-2T3': O8, '10-2T3': O10, '10-2.5T3': O10,
          '12-2T3': O12, '12-2.5T3': O12,
          '14-2T3': ((50, 85, 99, 166), (100, 135, 149, 216), (150, 185, 199, 266), (200, 235, 249, 316), (250, 335, 349, 416)),
          '14-4T3': ((100, 148, 163, 230), (150, 198, 213, 280), (200, 248, 263, 330), (300, 348, 363, 430), (400, 448, 463, 530))}


def python(code):
    try:
        return GEN.parse(code).code, None
    except ValueError as error:
        return None, str(error)


def solidcraft(code):
    got = READER.parse(code)
    if got is None:
        return None, 'no template'
    return (got[0]['properties']['part_number'], None) if got[1] is None else got


def profile(cylinders, cones):
    """The outline of coaxial cylinders (x1, x2, radius) with rings of triangular section cut off: [x1, r1, x2, r2] pieces from the left."""
    stops = {round(x, 9) for a, b, _ in cylinders for x in (a, b)}
    for (x1, r1), (x2, r2) in cones:
        slope = (r2 - r1) / (x2 - x1)
        low, high = sorted((x1, x2))
        for a, b, r in cylinders:                                  # where the cone leaves a cylinder
            x = x1 + (r - r1) / slope
            if low < x < high and a <= x <= b:
                stops.add(round(x, 9))
    stops, out = sorted(stops), []
    for a, b in zip(stops, stops[1:]):
        r = max(r for x1, x2, r in cylinders if x1 < (a + b) / 2 < x2)
        ends = [r, r]
        for (x1, r1), (x2, r2) in cones:
            if min(x1, x2) < (a + b) / 2 < max(x1, x2):
                line = [r1 + (x - x1) * (r2 - r1) / (x2 - x1) for x in (a, b)]
                if sum(line) / 2 < r:
                    ends = line
        out.append([a, ends[0], b, ends[1]])
    return out


def build(code, **changed):
    """The replies the recipe's own commands give for `code`: measurement, faces, edges, threads. `changed` overrides parameters."""
    reply = READER.parse(code)[0]
    row = ROWS[reply['configuration']]
    given = {k[6:]: v for k, v in row.items() if k.startswith('param:')}
    given.update(reply['parameters'])
    given.update(changed)
    off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v}
    values = {'sqrt': math.sqrt}

    def at(v):
        return [at(x) for x in v] if isinstance(v, list) else float(eval(v, {'__builtins__': {}}, values)) if isinstance(v, str) else float(v)
    for command in RECIPE:
        p = command['params']
        if command['command'] == 'parameters.add':
            raw = given.get(p['name'], p['expression'])
            values[p['name']] = raw if p['unit'] == 'text' else at(raw)
    disks, cones, bores, holes, boxes, threads, sketches = {}, {'Screw': [], 'Nut': []}, {}, [], [], [], {}
    for command in RECIPE:
        kind, p = command['command'], command['params']
        if kind == 'sketch.create':
            sketch = p['name']
        elif kind == 'sketch.line':
            sketches[sketch] = p['points']
        if p.get('name') in off or not kind.startswith('solid.'):
            continue
        if kind == 'solid.thread':
            assert p['faces'][0]['body'] == 'Screw' and abs(p['from'][0]) >= 1000
            length = at(p['length'])
            start = at('left_l') + (0 if 'ThreadChamfer' in off else at('left_c')) if p['from'][0] < 0 else at('shoulder_x') - length
            threads.append({'designation': p['designation'], 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': start, 'end': start + length})
            continue
        body = p['body_name'] if p['operation'] == 'new' else p['targets'][0]
        if kind == 'solid.revolve':
            assert p['operation'] == 'cut'
            a, b, c = at(sketches[p['sketch']])
            assert c == [a[0], b[1]]                                 # the third corner lies outside the body
            cones[body].append((a, b))
        elif kind == 'solid.box':
            boxes.append((body, at(p['corner']), [at(p[k]) for k in ('length', 'width', 'height')]))
        else:
            assert p['axis'] == 'X'
            base, r, height = at(p['base']), at(p['diameter']) / 2, at(p['height'])
            assert height > 0 and r > 0, p['name']
            if p['operation'] != 'cut':
                disks.setdefault(body, []).append((base[0], base[0] + height, r))
            elif max(map(abs, base[1:])) < 1e-9:
                bores[body] = (base[0], base[0] + height, r)
            else:
                holes.append((base, r, height))

    measured, faces, edges = [], {}, {}
    for body, parts in disks.items():
        pieces = profile(parts, cones[body])
        left, right = pieces[0][0], pieces[-1][2]
        rings, faces[body], edges[body] = set(), [], []
        steps = [(left, 0.0, pieces[0][1], None, pieces[0])] + [(a[2], a[3], b[1], a, b) for a, b in zip(pieces, pieces[1:])] + [(right, pieces[-1][3], 0.0, pieces[-1], None)]
        for x, r1, r2, a, b in steps:
            slope = [(q[3] - q[1]) / (q[2] - q[0]) for q in (a, b) if q]
            if abs(r1 - r2) > 1e-6 or max(slope) - min(slope) > 1e-6:
                rings.update((x, round(r, 9)) for r in (r1, r2) if r > 0)
        volume = sum(math.pi * (x2 - x1) / 3 * (r1 * r1 + r1 * r2 + r2 * r2) for x1, r1, x2, r2 in pieces)
        for x1, r1, x2, r2 in pieces:
            if abs(r1 - r2) < 1e-9:
                faces[body].append({'cylinder': {'radius': r1, 'origin': [x1, 0, 0], 'axis': [1, 0, 0]}})
            else:
                faces[body].append({'surface_type': 'cone', 'plane_normal': [0, 1, 0]})
        if body in bores:
            a, b, r = bores[body]
            volume -= math.pi * r * r * (min(b, right) - max(a, left))
            rings.update((x, r) for x in (max(a, left), min(b, right)))
            faces[body].append({'cylinder': {'radius': r, 'origin': [a, 0, 0], 'axis': [1, 0, 0]}})
        big = max(max(q[1], q[3]) for q in pieces)
        big = min((r for _, _, r in parts), key=lambda r: abs(r - big))     # the drawn radius itself, not a rounded copy
        box = {'min': [left, -big, -big], 'max': [right, big, big]}
        cut = [(c, size) for name, c, size in boxes if name == body]
        assert len(cut) == 2
        low, high = max(cut[0][0][0], left), cut[0][0][0] + cut[0][1][0]
        high = min(high, max(b for a, b, r in parts if r == big))     # the cuts end with the collar or the flange
        half = max(c[1] for c, _ in cut)
        assert min(c[1] + size[1] for c, size in cut) == -half and all(r <= half for a, b, r in parts if r != big and b > low and a < cut[0][0][0] + cut[0][1][0])
        faces[body] += [{'plane_normal': [0, side, 0]} for side in (1, -1)]
        volume -= 2 * (high - low) * (big ** 2 * math.acos(half / big) - half * math.sqrt(big ** 2 - half ** 2))
        if body == 'Nut':
            box['min'][1], box['max'][1] = -half, half
        rings.update((x, big) for x in (low, high))
        top = math.sqrt(big ** 2 - half ** 2)
        for y in (half, -half):
            for z in (top, -top):
                edges[body].append({'start': [low, y, z], 'mid': [(low + high) / 2, y, z], 'end': [high, y, z]})
            for x in (low, high):
                edges[body].append({'start': [x, y, -top], 'mid': [x, y, 0], 'end': [x, y, top]})
        for x, r in rings:
            if r == big and low <= x <= high:                         # two arcs between the flats
                for z in (r, -r):
                    edges[body].append({'start': [x, half, math.copysign(top, z)], 'mid': [x, 0, z], 'end': [x, -half, math.copysign(top, z)]})
            else:
                edges[body].append({'start': [x, 0, r], 'mid': [x, r, 0], 'end': [x, 0, -r]})
        measured.append({'name': body, 'closed': True, 'bbox': box, 'volume_mm3': volume})
    left = next(b for b in measured if b['name'] == 'Nut')['bbox']['min'][0]
    for base, r, height in holes:
        faces['Nut'].append({'cylinder': {'radius': r, 'origin': base, 'axis': [1, 0, 0]}})
        for x in (max(base[0], left), min(base[0] + height, left + values['flange_t'])):
            edges['Nut'].append({'start': [x, base[1], base[2] + r], 'mid': [x, base[1] + r, base[2]], 'end': [x, base[1], base[2] - r]})
    return {'bodies': measured}, faces, edges, threads


def failures(code, geometry):
    return {r[1] for r in checker.evaluate(GEN.parse(code), *geometry).rows if not r[0]}


def moved(geometry, change, only=None):
    """The replies with every point p of the bodies in `only` (all without it) at change(p)."""
    measurement, faces, edges, threads = copy.deepcopy(geometry)
    use = lambda name: only is None or name in only
    zero = change([0, 0, 0])
    for body in filter(lambda b: use(b['name']), measurement['bodies']):
        ends = [change(body['bbox'][k]) for k in ('min', 'max')]
        body['bbox'] = {'min': [min(v) for v in zip(*ends)], 'max': [max(v) for v in zip(*ends)]}
    for name in filter(use, faces):
        for face in faces[name]:
            if 'cylinder' in face:
                c = face['cylinder']
                origin, tip = change(c['origin']), change([a + b for a, b in zip(c['origin'], c['axis'])])
                face['cylinder'] = {'radius': c['radius'], 'origin': origin, 'axis': [b - a for a, b in zip(origin, tip)]}
            else:
                face['plane_normal'] = [a - b for a, b in zip(change(face['plane_normal']), zero)]
    for name in filter(use, edges):
        edges[name] = [{k: change(p) for k, p in e.items()} for e in edges[name]]
    for thread in threads if use('Screw') else ():
        origin, tip = change(thread['axis_point']), change([a + b for a, b in zip(thread['axis_point'], thread['axis'])])
        thread.update(axis_point=origin, axis=[b - a for a, b in zip(origin, tip)])
    return measurement, faces, edges, threads


class Printed(unittest.TestCase):
    def test_drawings(self):
        self.assertEqual(set(cat.SIZES), set(LEFT))
        for size, row in cat.SIZES.items():
            s, n, d = cat.SCREWS[size], cat.NUTS[size], int(size.split('-')[0])
            names = 'left_d left_l fine_thread fine_l seat_d seat_l collar_d collar_l collar_c collar_angle flats_w flats_l neck_d neck_l'
            self.assertEqual((row['page'], *(s[k] for k in names.split())), LEFT[size], size)
            self.assertEqual(tuple(s[k] for k in 'right_c right_d right_l groove_far groove_w groove_d'.split()), RIGHT[d], size)
            self.assertEqual(tuple(n[k] for k in 'nut_d nut_l flange_d flange_t flange_w hole_d pcd'.split()), NUT[size], size)
            self.assertEqual((s['left_c'], s['fine_c'], s['end_thread'], s['end_depth']), (.3, .3, 'M2.5x0.45', 5) if d == 6 else (None,) * 4, size)
            self.assertEqual((row['d'], f"{row['lead']:g}", row['turns']), (d, re.sub(r'\.0$', '', size.split('-')[1].split('T')[0]), '1x3'), size)
            self.assertAlmostEqual(s['collar_cr'], checker.collar_across(s), delta=1e-4)
        self.assertEqual(cat.RULES, {'hole_angle': 30})
        self.assertEqual(cat.THREADS['M2.5x0.45']['drill'], 2.5 - .45)

    def test_code_tables(self):
        want = {f'{size}-{l1}-{l3}': (size, stroke, l1, l2, l3) for size, lines in OFFERS.items() for stroke, l1, l2, l3 in lines}
        self.assertEqual({k: tuple(r[n] for n in ('size', 'stroke', 'l1', 'l2', 'l3')) for k, r in cat.OFFERS.items()}, want)

    def test_the_printed_chains_of_lengths_close(self):
        for row in cat.OFFERS.values():
            s = cat.SCREWS[row['size']]
            self.assertEqual(row['l1'] + s['neck_l'], row['l2'])
            self.assertEqual(s['left_l'] + s['seat_l'] + row['l2'] + s['right_l'], row['l3'])


class Shape(unittest.TestCase):
    def fails(self, code, geometry, *names):
        found = failures(code, geometry)
        for name in names:
            self.assertTrue(any(f.startswith(name) for f in found), (code, name, sorted(found)))

    def test_every_sample_code_passes_its_check(self):
        for line in GEN.codes():
            if line.valid:
                with self.subTest(code=line.code):
                    self.assertEqual(failures(line.code, build(line.code)), set())

    def test_the_mirror_image_fails(self):
        for code in CODES:
            length = GEN.parse(code).length
            self.fails(code, moved(build(code), lambda p: [length - p[0], p[1], p[2]]), 'left journal, end face to the thread step',
                       'flange at the left face of the nut', 'barrel diameter at the right face')

    def test_a_reversed_nut_or_screw_fails(self):
        for code in CODES:
            box = next(b for b in build(code)[0]['bodies'] if b['name'] == 'Nut')['bbox']
            ends = box['min'][0] + box['max'][0]
            self.fails(code, moved(build(code), lambda p: [ends - p[0], p[1], p[2]], only=('Nut',)), 'flange at the left face', 'barrel diameter at the right face')
            length = GEN.parse(code).length
            self.fails(code, moved(build(code), lambda p: [length - p[0], p[1], p[2]], only=('Screw',)), 'left journal, end face', 'bearing seat with the fine thread')

    def test_a_nut_or_screw_turned_by_a_quarter_fails(self):
        for code in CODES:
            self.fails(code, moved(build(code), lambda p: [p[0], -p[2], p[1]], only=('Nut',)), 'flange width over the flats (Y)', 'flats of the flange', 'bolt hole at')
            self.fails(code, moved(build(code), lambda p: [p[0], -p[2], p[1]], only=('Screw',)), 'flats of the collar, facing', 'other flat faces', 'width across the flats')

    def test_swapped_letters_fail(self):
        """Two numbers of the page exchanged in the recipe: the check names the feature."""
        for code in CODES:
            part = GEN.parse(code)
            s, n = part.screw, part.nut
            cases = [
                (dict(left_l=s['left_l'] + 2, seat_l=s['seat_l'] - 2), 'left journal, end face'),
                (dict(left_l=s['left_l'] + 2, seat_l=s['seat_l'] - 2), 'bearing seat with the fine thread'),
                (dict(flats_l=s['collar_l'] - s['flats_l'] + .5), 'flats of the collar, length back'),
                (dict(flats_w=s['collar_d'] - .5), 'width across the flats of the collar'),
                (dict(collar_l=s['collar_l'] - 1), 'collar length'),
                (dict(collar_d=s['collar_d'] + .5), 'collar diameter'),
                (dict(fine_face=s['fine_l'] + 1), 'fine thread, step to its right end'),
                (dict(collar_c=s['collar_c'] + .1), 'chamfer, left face of the collar, along'),
                (dict(collar_cr=s['collar_cr'] + .1), 'chamfer, left face of the collar, across'),
                (dict(nut_d=n['nut_d'] + .5), 'barrel diameter at the right face'),
                (dict(flange_t=n['flange_t'] + 1), 'flange thickness'),
                (dict(flange_d=n['flange_d'] + 1), 'flange diameter (Z)'),
                (dict(flange_w=n['flange_w'] + 1), 'flange width over the flats'),
                (dict(pcd=n['pcd'] + 1), 'bolt hole at'),
                (dict(hole_d=n['hole_d'] + .5), 'bolt hole at'),
                (dict(nut_l=n['nut_l'] - n['flange_t']), 'nut length'),                          # L read without the flange
                (dict(length=part.length + 5), 'L3: end face to end face'),
                (dict(length=part.length + 5), 'L2: collar face')]
            if s['neck_d']:
                cases += [(dict(ball_x=s['left_l'] + s['seat_l'] + s['neck_l'] + 1), 'collar face to the start'), (dict(neck_d=s['neck_d'] - .5), 'shaft diameter right of the collar')]
            if s['right_l']:
                cases += [(dict(groove_far=s['groove_far'] + s['groove_w'], tail_l=s['right_l'] - s['groove_far'] - s['groove_w']), 'ring groove, shoulder to its far wall'),
                          (dict(groove_w=s['groove_w'] + .2), 'ring groove width'), (dict(groove_d=s['groove_d'] - .2), 'ring groove floor'),
                          (dict(right_l=s['right_l'] - 1, tail_l=s['right_l'] - 1 - s['groove_far']), 'right journal, shoulder to the end face')]
            for changed, name in cases:
                with self.subTest(code=code, changed=changed):
                    self.fails(code, build(code, **{k: str(v) for k, v in changed.items()}), name)

    def test_the_center_hole_is_checked(self):
        code = 'R6-1.0T3-FSI-65-105-0.008'
        self.fails(code, build(code, center_l='6'), 'center hole thread depth')
        measurement, faces, edges, threads = build(code)
        self.fails(code, (measurement, faces, edges, threads[:1]), 'threads, from the left', 'threads in the part', 'center hole thread opens')
        rows = checker.evaluate(GEN.parse(code), *build(code)).rows
        self.assertLessEqual({'center hole tap drill', 'center hole depth', 'L1: ball thread'}, {r[1] for r in rows if r[0] == 'GAP'})

    def test_a_missing_chamfer_fails(self):
        for code in (LONG, 'R8-2T3-FSI-110-168-0.008'):
            measurement, faces, edges, threads = build(code)
            part = GEN.parse(code)
            shoulder = part.length - part.screw['right_l']
            gone = lambda e: all(abs(p[0] - shoulder + part.screw['right_c']) < 1e-6 for p in e.values())
            edges['Screw'] = [e for e in edges['Screw'] if not gone(e)]
            self.fails(code, (measurement, faces, edges, threads), 'circles along the screw, places')

    def test_chosen_values_are_never_counted_as_checked(self):
        for changed in ({}, {'nut_x': '70'}):
            rows = checker.evaluate(GEN.parse(LONG), *build(LONG, **changed)).rows
            self.assertLessEqual({'nut bore', 'nut in the middle of the ball thread'}, {r[1] for r in rows if r[0] == 'GAP'})
        self.fails(LONG, build(LONG, nut_x='50'), 'nut on the ball thread')              # over the neck
        self.fails(LONG, build(LONG, nut_x='190'), 'nut on the ball thread')             # over the right shoulder

    def test_another_model_fails(self):
        self.assertTrue(failures(LONG, build('R14-2T3-FSI-85-166-0.008')))
        self.assertTrue(failures('R8-1.5T3-FSI-110-168-0.008', build('R8-2T3-FSI-110-168-0.008')))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_printed_code_and_its_spellings(self):
        printed = [f'R{size}-FSI-{o[1]}-{o[3]}-0.008' for size, lines in OFFERS.items() for o in lines]
        self.assertEqual([line.code for line in GEN.codes() if line.valid], printed + ['1R8-2T3-FSI-110-168-0.008'])
        for code in printed:
            self.assertEqual(self.same(code), (code, None))
        self.assertEqual(self.same('r 8-2t3-fsi-110-168-0.008'), ('R8-2T3-FSI-110-168-0.008', None))
        for other in ('2R8-2T3-FSI-110-168-0.008', 'R8-2T3-FSW-110-168-0.008', 'R8-2.5T3-FSI-80-138-0.008', 'R14-4T3-FSI', 'R16-2T3-FSI'):
            self.assertEqual(solidcraft(other), (None, 'no template'))
            self.assertRegex(python(other)[1], r'^`.*` is not a .* ordering code$')

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 15)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_only_the_printed_pairs_of_lengths(self):
        for size, lines in OFFERS.items():
            pairs = {(o[1], o[3]) for o in lines}
            for l1 in {o[1] for o in lines}:
                for l3 in {o[3] for o in lines}:
                    self.assertEqual(self.same(f'R{size}-FSI-{l1}-{l3}-0.008')[1] is None, (l1, l3) in pairs)
            l1, l3 = lines[0][1], lines[0][3]
            for bad in (f'{l1}.0-{l3}', f'0{l1}-{l3}', f'{l1 + 1}-{l3 + 1}', f'{l3}-{l1}'):
                self.assertIn('are not printed for this model', self.same(f'R{size}-FSI-{bad}-0.008')[1])
            for accuracy in ('0.018', '0.0080', 'C3', '0.0035'):
                self.assertIn('only 0.008, grade C3', self.same(f'R{size}-FSI-{l1}-{l3}-{accuracy}')[1])
            if size != '14-4T3':
                self.assertIn('is printed only complete', self.same(f'R{size}-FSI')[1])

    def test_the_short_spelling_names_the_printed_code(self):
        self.assertTrue(self.same('R6-1T3-FSI-65-105-0.008')[1].endswith('did you mean R6-1.0T3-FSI-65-105-0.008?'))
        self.assertIn('offered: R8-1.0T3-FSI-80-138-0.008, ', self.same('R8-1T3-FSI-81-139-0.008')[1])

    def test_options_and_note_letters_name_the_code_without_them(self):
        self.assertEqual(set(cat.MARKS), {'D', 'M', 'H', 'L', 'DIN', 'E2', 'R1', 'C1', 'C2', 'Q1'})
        for mark in cat.MARKS:
            for code in (f'R8-2T3-FSI-110-168-0.008-{mark}', f'R8-2T3-FSI{mark}-110-168-0.008'):
                message = self.same(code)[1]
                self.assertIn(f': {mark}, ', message)
                self.assertTrue(message.endswith('but not modeled; without it: R8-2T3-FSI-110-168-0.008'), message)
        self.assertTrue(self.same('R8-2T3-FSI-110-168-0.018-M')[1].endswith('but not modeled'))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(8897)
        for _ in range(1200):
            code = rng.choice(['R', '1R', 'r', 'R ', 'R-', '2R', '']) + rng.choice([*OFFERS, '6-1T3', '8-1T3', '8-2.5T3', '16-5T3'])
            code += rng.choice(['-', '-', '-', '', '--']) + rng.choice(['FSI', 'FSI', 'FSI', 'FSW'])
            fields = rng.choice([[], ['110', '168', '0.008'], ['148', '230', '0.008'], ['65', '105', '0.008'], ['110', '168'], ['110', '168', '0.018']])
            fields += rng.choice([[], [], ['M'], ['E2'], ['DIN'], ['']])
            code += ''.join('-' + f for f in fields)
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-RMT0.8') + code[at:]])
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertIsNone(ours[0], code)
                self.assertRegex(ours[1], r'^`.*` is not a .* ordering code$')
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in CODES:
            self.assertEqual(registry.find(code).id, ID)

    def test_a_design_reads_back_as_its_code(self):
        for code in (line.code for line in GEN.codes() if line.valid):
            reply = READER.parse(code)[0]
            again = READER.call('fields', reply['configuration'], reply['parameters'])
            self.assertEqual(READER.templates.print(again), code)

    def test_the_place_of_the_nut(self):
        for code in CODES:
            self.assertAlmostEqual(READER.parse(code)[0]['parameters']['nut_x'], GEN.parse(code).nut_x)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables(DES).items():
            with (DESIGN / 'tables' / name).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), rows, name)

    def test_recipe_and_reader_are_sound(self):
        self.assertEqual(recipe_static.check(DESIGN), [])
        names = [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add']
        self.assertNotIn('g', names)
        self.assertLessEqual(len(names), 64)

    def test_the_description_names_what_is_not_printed(self):
        for code in CODES:
            text = READER.parse(code)[0]['description']
            for words in ('appearance, approximate', 'a chosen place', 'Not made, endorsed or checked'):
                self.assertIn(words, text)

    THREADS = {'FineM8': ('8-2T3', 8), 'FineM10': ('12-2T3', 10), 'FineM12': ('14-4T3', 12), 'FineM6': ('6-1.0T3', 6), 'CenterThread': ('6-1.0T3', 2.05)}

    def test_each_thread_is_picked_on_its_own_wall(self):
        self.assertEqual(thread_picks.check_picks(self, RECIPE, DES), len(self.THREADS))
        for thread, _, live in thread_picks.picks(RECIPE):
            self.assertEqual(thread['faces'][0]['body'], 'Screw')
            on = [c for c in thread_picks.walls(thread_picks.pick_of(thread), live) if c['body'] == 'Screw']
            self.assertEqual([round(2 * c['radius'], 6) for c in on], [self.THREADS[thread['name']][1]], thread['name'])
            self.assertGreaterEqual(abs(thread['from'][0]), 1000)          # beyond the longest screw, 530 mm

    def test_each_thread_is_made_with_every_size_of_one_of_its_rows(self):
        live = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
        default, seen, off = dict(live), [], set()
        for command in RECIPE:
            p = command['params']
            if command['command'] == 'parameters.change':
                live[p['name']] = p['expression']
            elif command['command'] == 'timeline.suppress':
                (off.add if p['suppressed'] else off.discard)(p['feature'])
            elif command['command'] == 'solid.thread':
                values = ROWS[self.THREADS[p['name']][0]]
                row = {k[6:]: v for k, v in values.items() if k.startswith('param:')}
                self.assertEqual({k: live[k] for k in row}, row, p['name'])
                gone = {k[9:] for k, v in values.items() if k.startswith('suppress:') and v and 'Fine' not in k and 'Thread' not in k[-6:]}
                self.assertEqual({k for k in off if 'Fine' not in k and 'Thread' not in k[-6:]}, gone, p['name'])
                seen.append(p['name'])
        self.assertEqual(seen, list(self.THREADS))
        self.assertEqual(live, default)
        self.assertEqual(off, {k[9:] for k, v in ROWS['8-2T3'].items() if k.startswith('suppress:') and v})

    def test_each_row_switches_its_own_features(self):
        fine = {'M6x0.75': 'FineM6', 'M8x1': 'FineM8', 'M10x1': 'FineM10', 'M12x1': 'FineM12'}
        for size, values in ROWS.items():
            s = cat.SCREWS[size]
            expected = set(fine.values()) - {fine[s['fine_thread']]}
            expected |= {'Neck', 'RightCore', 'RightInner', 'RightOuter'} if size == '6-1.0T3' else {'LeftEndChamfer', 'ThreadChamfer', 'CenterHole', 'CenterThread'}
            expected |= set() if s['right_c'] else {'ShoulderChamfer'}
            self.assertEqual({k[9:] for k, v in values.items() if k.startswith('suppress:') and v}, expected, size)


if __name__ == '__main__':
    unittest.main()
