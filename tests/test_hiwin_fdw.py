"""HIWIN FDW ball screws, ground double nut with round flange and return tubes inside the nut diameter: the printed values, the check on the recipe's own shape, wrong shapes, and the two code readers."""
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
from tests import rhai_reader

ID = 'hiwin.fdw.ball-screw'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGN = GEN.dir / 'parametric' / 'fdw-ball-screw'
READER = rhai_reader.readers(GEN.dir)['fdw-ball-screw']
RECIPE = json.loads((DESIGN / 'fdw-ball-screw.recipe.json').read_text())['commands']
CODES = ('R32-10B1-FDW', 'R32-10B1-FDW-800-1000-0.018', 'R16-5B1-FDW-200-300-0.008')
ROWS = {c['params']['name']: c['params']['values'] for c in RECIPE if c['command'] == 'config.row'}

# HIWIN S99TE22-2009 pp.64-66, as printed: D, L, F, T, E, X, Y, Z, S.
TABLE = {
    '16-5B2': (40, 110, 64, 12, 51, 5.5, 9.5, 5.5, 24), '16-5B1': (40, 80, 64, 12, 51, 5.5, 9.5, 5.5, 24),
    '16-5C1': (40, 90, 64, 12, 51, 5.5, 9.5, 5.5, 24), '20-5B1': (44, 80, 68, 12, 55, 5.5, 9.5, 5.5, 24),
    '20-5B2': (44, 110, 68, 12, 55, 5.5, 9.5, 5.5, 24), '20-6B1': (48, 92, 72, 12, 59, 5.5, 9.5, 5.5, 24),
    '20-6C1': (48, 104, 72, 12, 59, 5.5, 9.5, 5.5, 24), '25-5A2': (50, 102, 73, 12, 61, 5.5, 9.5, 5.5, 24),
    '25-5B1': (50, 80, 74, 12, 62, 5.5, 9.5, 5.5, 24), '25-5B2': (50, 110, 74, 12, 62, 5.5, 9.5, 5.5, 24),
    '25-5C1': (50, 90, 74, 12, 62, 5.5, 9.5, 5.5, 24), '25-6B2': (56, 128, 82, 12, 69, 6.6, 11, 6.5, 24),
    '25-6C1': (56, 104, 82, 12, 69, 6.6, 11, 6.5, 24), '25-10B1': (60, 122, 86, 16, 73, 6.6, 11, 6.5, 24),
    '28-5B1': (55, 80, 85, 12, 69, 6.6, 11, 6.5, 24), '28-5B2': (55, 110, 85, 12, 69, 6.6, 11, 6.5, 24),
    '28-6A2': (55, 110, 85, 12, 69, 6.6, 11, 6.5, 24), '28-6B2': (55, 123, 85, 12, 69, 6.6, 11, 6.5, 24),
    '32-4B2': (54, 93, 81, 12, 67, 6.6, 11, 6.5, 24), '32-5B1': (58, 80, 84, 12, 71, 6.6, 11, 6.5, 24),
    '32-5B2': (58, 110, 84, 12, 71, 6.6, 11, 6.5, 24), '32-5C1': (58, 90, 84, 12, 71, 6.6, 11, 6.5, 24),
    '32-6B1': (62, 92, 88, 12, 75, 6.6, 11, 6.5, 24), '32-6B2': (62, 128, 88, 12, 75, 6.6, 11, 6.5, 24),
    '32-6C1': (62, 104, 88, 12, 75, 6.6, 11, 6.5, 24), '32-8A2': (66, 135, 100, 15, 82, 9, 14, 8.5, 30),
    '32-8B1': (66, 110, 100, 16, 82, 9, 14, 8.5, 30), '32-8B2': (66, 158, 100, 16, 82, 9, 14, 8.5, 30),
    '32-8B3': (74, 205, 108, 16, 90, 9, 14, 8.5, 30), '32-8C1': (66, 126, 100, 16, 82, 9, 14, 8.5, 30),
    '32-10A2': (74, 167, 108, 15, 90, 9, 14, 8.5, 30), '32-10B1': (74, 122, 108, 16, 90, 9, 14, 8.5, 30),
    '32-10B2': (74, 182, 108, 16, 90, 9, 14, 8.5, 30), '32-10C1': (74, 142, 108, 16, 90, 9, 14, 8.5, 30),
    '32-12B1': (74, 153, 108, 18, 90, 9, 14, 8.5, 30), '32-12B2': (74, 232, 108, 16, 90, 9, 14, 8.5, 30),
    '32-12C1': (74, 166, 108, 16, 90, 9, 14, 8.5, 30), '36-6B1': (65, 92, 100, 12, 82, 6.6, 11, 6.5, 24),
    '36-6B2': (65, 128, 100, 12, 82, 6.6, 11, 6.5, 24), '36-12A2': (70, 155, 108, 15, 90, 9, 14, 8.5, 30),
    '36-12B1': (75, 126, 120, 16, 98, 11, 17.5, 11, 30), '36-10B2': (75, 184, 120, 18, 98, 11, 17.5, 11, 30),
    '36-12B2': (75, 206, 120, 18, 98, 11, 17.5, 11, 30), '36-8A2': (70, 135, 108, 15, 90, 9, 14, 8.5, 30),
    '36-8B2': (70, 158, 108, 15, 90, 9, 14, 8.5, 30), '40-5B1': (68, 84, 102, 16, 84, 9, 14, 8.5, None),
    '40-5B2': (68, 114, 102, 16, 84, 9, 14, 8.5, 30), '40-6B2': (70, 132, 104, 16, 86, 9, 14, 8.5, 30),
    '40-8B1': (74, 110, 108, 16, 90, 9, 14, 8.5, 30), '40-8B2': (74, 158, 108, 16, 90, 9, 14, 8.5, 30),
    '40-8B3': (74, 210, 108, 15, 90, 9, 14, 8.5, 30), '40-8C1': (74, 126, 108, 16, 90, 9, 14, 8.5, 30),
    '40-10A2': (82, 170, 124, 18, 102, 11, 17.5, 11, 30), '40-10B1': (84, 132, 125, 18, 104, 11, 17.5, 11, 30),
    '40-10B2': (84, 192, 125, 18, 104, 11, 17.5, 11, 30), '40-10C1': (84, 152, 125, 18, 104, 11, 17.5, 11, 30),
    '40-12A2': (86, 160, 128, 18, 106, 11, 17.5, 11, 30), '40-12B1': (86, 153, 128, 18, 106, 11, 17.5, 11, 40),
    '40-12B2': (86, 225, 128, 18, 106, 11, 17.5, 11, 40), '40-12C1': (86, 179, 128, 18, 106, 11, 17.5, 11, 30),
    '40-16A2': (86, 214, 128, 18, 106, 11, 17.5, 11, 40), '40-16B1': (86, 182, 128, 18, 106, 11, 17.5, 11, 40),
    '40-16B2': (86, 272, 128, 22, 106, 11, 17.5, 11, 30), '45-10B1': (88, 134, 132, 18, 110, 11, 17.5, 11, 30),
    '45-10B2': (88, 194, 132, 18, 110, 11, 17.5, 11, 30), '45-12B2': (96, 230, 142, 22, 117, 13, 20, 13, 40),
    '45-16B2': (90, 278, 132, 18, 110, 11, 17.5, 11, 30), '50-5A2': (80, 107, 114, 16, 96, 9, 14, 8.5, 30),
    '50-5A3': (80, 127, 114, 16, 96, 9, 14, 8.5, 30), '50-6B2': (84, 134, 118, 16, 100, 9, 14, 8.5, 30),
    '50-6B3': (84, 170, 118, 16, 100, 9, 14, 8.5, 30), '50-8B1': (87, 112, 128, 18, 107, 11, 17.5, 11, 30),
    '50-8B2': (87, 160, 128, 18, 107, 11, 17.5, 11, 30), '50-8B3': (87, 208, 128, 18, 107, 11, 17.5, 11, 30),
    '50-10B1': (93, 133, 135, 18, 113, 11, 17.5, 11, 30), '50-10B2': (94, 194, 135, 18, 114, 11, 17.5, 11, 30),
    '50-10B3': (94, 254, 135, 18, 114, 11, 17.5, 11, 30), '50-10C1': (94, 154, 135, 18, 114, 11, 17.5, 11, 30),
    '50-12B1': (100, 159, 146, 22, 122, 14, 20, 13, 40), '50-12B2': (102, 232, 150, 22, 125, 13, 20, 13, 40),
    '50-12C1': (102, 184, 150, 22, 125, 13, 20, 13, 40), '50-16B2': (100, 280, 146, 22, 122, 14, 20, 13, 40),
    '50-20B1': (100, 227, 146, 28, 122, 14, 20, 13, 40), '55-10C1': (100, 154, 140, 18, 118, 11, 17.5, 11, 40),
    '55-12B2': (105, 232, 154, 22, 127, 13, 20, 13, 40), '63-8A2': (104, 142, 146, 18, 124, 11, 17.5, 11, 40),
    '63-8A3': (104, 174, 146, 18, 124, 11, 17.5, 11, 40), '63-10B2': (110, 196, 152, 20, 130, 11, 17.5, 11, 30),
    '63-10B3': (110, 256, 152, 20, 130, 11, 17.5, 11, 30), '63-12B2': (118, 232, 166, 22, 141, 13, 20, 13, 40),
    '63-16B2': (124, 296, 172, 22, 147, 13, 20, 13, 40), '63-20B2': (124, 334, 172, 22, 147, 13, 20, 13, 40),
    '70-10B2': (124, 196, 170, 20, 145, 13, 20, 13, 40), '70-10B3': (124, 256, 170, 20, 145, 13, 20, 13, 40),
    '70-12B2': (130, 232, 178, 22, 152, 13, 20, 13, 40), '70-12B3': (130, 302, 178, 22, 152, 13, 20, 13, 40),
    '70-20B2': (130, 325, 186, 28, 158, 18, 26, 17.5, 60), '80-10B2': (130, 200, 178, 22, 152, 13, 20, 13, 40),
    '80-10B3': (130, 260, 178, 22, 152, 13, 20, 13, 40), '80-12B2': (136, 232, 185, 22, 159, 13, 20, 13, 40),
    '80-12B3': (136, 302, 185, 22, 159, 13, 20, 13, 40), '80-16B2': (145, 302, 210, 28, 174, 18, 26, 17.5, 50),
    '80-16B3': (145, 398, 210, 28, 174, 18, 26, 17.5, 50), '80-20B2': (145, 345, 210, 28, 174, 18, 26, 17.5, 50),
    '80-20B3': (145, 470, 210, 28, 174, 18, 26, 17.5, 50), '100-12B2': (160, 240, 224, 28, 188, 18, 26, 17.5, 50),
    '100-12B3': (160, 312, 224, 28, 188, 18, 26, 17.5, 50), '100-16B2': (170, 308, 248, 32, 205, 22, 32, 21.5, 60),
    '100-16B3': (170, 404, 248, 32, 205, 22, 32, 21.5, 60), '100-20B2': (170, 350, 248, 32, 205, 22, 32, 21.5, 60),
    '100-20B3': (170, 475, 248, 32, 205, 22, 32, 21.5, 60),
}

REFUSED_ALONE = {'32-10B2', '36-10B2', '40-5B1', '40-10B2', '40-12B2'}           # printed, and refused as a nut alone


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


def switched_off(values):
    """The features the rules of the recipe switch off for these parameter values."""
    out = set()
    for command in RECIPE:
        for rule in command['params']['rules'] if command['command'] == 'config.rule' else ():
            test, meet = rule['condition'], True
            if test['type'] == 'not':
                test, meet = test['condition'], False
            assert test['operator'] == 'eq'
            if (values[test['parameter']] == float(test['expression'])) == meet:
                (out.add if rule['effect']['value'] else out.discard)(rule['effect']['feature'])
    return out


def build(code, **changed):
    """The replies the recipe's own commands give for `code`: measurement, faces, edges, threads. `changed` overrides parameters."""
    reply = READER.parse(code)[0]
    row = ROWS[reply['configuration']]
    given = {k[6:]: v for k, v in row.items() if k.startswith('param:')}
    given.update(reply['parameters'])
    given.update(changed)
    values = {'sqrt': math.sqrt}

    def at(v):
        return [at(x) for x in v] if isinstance(v, list) else float(eval(v, {'__builtins__': {}}, values)) if isinstance(v, str) else float(v)
    for command in RECIPE:
        p = command['params']
        if command['command'] == 'parameters.add':
            raw = given.get(p['name'], p['expression'])
            values[p['name']] = raw if p['unit'] == 'text' else at(raw)
    off = {k[9:] for k, v in row.items() if k.startswith('suppress:') and v} | switched_off(values)
    disks, bores, faces, edges, threads, holes, boxes = {}, {}, {}, {}, [], [], []

    def ring(body, x, r, y=0.0, z=0.0):
        edges[body].append({'start': [x, y, z + r], 'mid': [x, y + r, z], 'end': [x, y, z - r]})

    for command in RECIPE:
        kind, p = command['command'], command['params']
        if p.get('name') in off or kind not in ('solid.cylinder', 'solid.box', 'solid.thread'):
            continue
        if kind == 'solid.thread':
            pick, = p['faces']
            assert pick['body'] == 'Nut' and p['from'][2] >= 1000
            top = values['flange_d'] / 2
            threads.append({'designation': p['designation'], 'axis': [0, 0, 1], 'axis_point': [at('nut_x+oil_x'), 0, 0],
                            'start': top - at(p['length']), 'end': top})
            continue
        body = p['body_name'] if p['operation'] == 'new' else p['targets'][0]
        faces.setdefault(body, [])
        edges.setdefault(body, [])
        if kind == 'solid.box':
            boxes.append((p['name'], at(p['corner']), [at(p[k]) for k in ('length', 'width', 'height')]))
            continue
        base, r, height = at(p['base']), at(p['diameter']) / 2, at(p['height'])
        axis = 'XYZ'.index(p['axis'])
        faces[body].append({'cylinder': {'radius': r, 'origin': base, 'axis': [int(i == axis) for i in range(3)]}})
        if axis == 2:
            holes.append((p['name'], base, r, height))
        elif p['operation'] == 'cut' and max(map(abs, base[1:])) < 1e-9:
            bores[body] = r
        elif p['operation'] == 'cut':
            holes.append((p['name'], base, r, height))
        else:
            disks.setdefault(body, []).append((base[0], base[0] + height, r))

    measured = []
    for body, parts in disks.items():
        stations = sorted({round(x, 9) for a, b, _ in parts for x in (a, b)})
        outer = [max(r for a, b, r in parts if a < (x + y) / 2 < b) for x, y in zip(stations, stations[1:])]
        for i, x in enumerate(stations):
            sides = {outer[j] for j in (i - 1, i) if 0 <= j < len(outer)}
            if len(sides) == 2 or i in (0, len(outer)):            # a step or an end face
                for r in sides:
                    ring(body, x, r)
            if i in (0, len(outer)) and body in bores:
                ring(body, x, bores[body])
        big = max(outer)
        low, high = [stations[0], -big, -big], [stations[-1], big, big]
        inner = bores.get(body, 0)
        volume = sum(math.pi * (r * r - inner * inner) * (b - a) for r, a, b in zip(outer, stations, stations[1:]))
        measured.append({'name': body, 'closed': True, 'bbox': {'min': low, 'max': high}, 'volume_mm3': volume})
    nut = next(b for b in measured if b['name'] == 'Nut')
    left, back = values['nut_x'], values['nut_x'] + values['flange_t']
    axial = [h for h in holes if h[0] != 'OilHole']
    for name, base, r, height in axial:
        start, stop = max(base[0], left), min(base[0] + height, back)
        for name2, base2, r2, height2 in axial:
            if r2 > r and math.dist(base[1:], base2[1:]) < 1e-9:   # its counterbore takes the first part of the hole away
                start = base2[0] + height2
        for x in (start, stop):
            ring('Nut', x, r, *base[1:])
    for name, (x, y, z), r, height in holes:
        if name == 'OilHole':
            for h in (z, values['flange_d'] / 2):
                edges['Nut'].append({'start': [x + r, y, h], 'mid': [x, y + r, h], 'end': [x - r, y, h]})
    return {'bodies': measured}, faces, edges, threads


def failures(code, geometry):
    return {r[1] for r in checker.evaluate(GEN.parse(code), *geometry).rows if not r[0]}


def moved(geometry, change, only=None):
    """The replies with every point p of the bodies in `only` (all without it) at change(p)."""
    measurement, faces, edges, threads = copy.deepcopy(geometry)
    use = lambda name: only is None or name in only
    for body in filter(lambda b: use(b['name']), measurement['bodies']):
        ends = [change(body['bbox'][k]) for k in ('min', 'max')]
        body['bbox'] = {'min': [min(v) for v in zip(*ends)], 'max': [max(v) for v in zip(*ends)]}
    for name in filter(use, faces):
        for face in faces[name]:
            c = face['cylinder']
            origin, tip = change(c['origin']), change([a + b for a, b in zip(c['origin'], c['axis'])])
            face['cylinder'] = {'radius': c['radius'], 'origin': origin, 'axis': [b - a for a, b in zip(origin, tip)]}
    for name in filter(use, edges):
        edges[name] = [{k: change(p) for k, p in e.items()} for e in edges[name]]
    for thread in threads if use('Nut') else ():
        origin, tip = change(thread['axis_point']), change([a + b for a, b in zip(thread['axis_point'], thread['axis'])])
        thread.update(axis_point=origin, axis=[b - a for a, b in zip(origin, tip)])
    return measurement, faces, edges, threads


class Printed(unittest.TestCase):
    def test_table(self):
        names = 'nut_d nut_l flange_d flange_t pcd hole_d cb_d cb_depth fit_l'.split()
        self.assertEqual({k: tuple(r[n] for n in names) for k, r in cat.SIZES.items()}, TABLE)
        for size, row in cat.SIZES.items():
            d, model = size.split('-')
            self.assertEqual((str(row['d']), f"{row['lead']:g}"), (d, re.split('[ABCT]', model)[0]), size)

    def test_oil_hole_thread_is_printed_once_for_every_size(self):
        for size, row in cat.SIZES.items():
            self.assertEqual(row['oil'], '1/8PT', size)

    def test_scaled_values_are_the_smallest_result_rounded_down(self):
        # PDF points of the vector drawing on p.64: side view along X, then the end view.
        side, along = {'flange_t': 18.69, 'fit_l': 22.33, 'cb_depth': 8.01, 'nut_l': 161.45}, {'oil_x': 9.34}
        end, depth = {'flange_d': 93.23, 'pcd': 74.29, 'hole_d': 8.01, 'cb_d': 13.84}, 14.57
        for size, row in cat.SIZES.items():
            def scaled(points, printed):
                return math.floor(round(min(points / p * row[k] for k, p in printed.items() if row[k]), 6) * 10 + 1e-9) / 10
            for name, points in along.items():
                self.assertEqual(cat.SCALED[size][name], scaled(points, side), (size, name))
            self.assertEqual(cat.SCALED[size]['oil_depth'], scaled(depth, end), size)
            drill = cat.OIL[row['oil']]['drill']
            self.assertTrue(drill / 2 < cat.SCALED[size]['oil_x'] < row['flange_t'] - drill / 2, size)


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

    def test_a_reversed_nut_fails(self):
        for code in CODES:
            box = build(code)[0]['bodies'][0]['bbox']
            ends = box['min'][0] + box['max'][0]
            turned = moved(build(code), lambda p: [ends - p[0], p[1], p[2]], only=('Nut',))
            self.fails(code, turned, 'F: flange diameter at the left face')

    def test_an_oil_hole_on_the_wrong_side_fails(self):
        for code in CODES:
            self.fails(code, moved(build(code), lambda p: [p[0], p[1], -p[2]], only=('Nut',)), 'oil hole enters the rim')
            quarter = moved(build(code), lambda p: [p[0], -p[2], p[1]], only=('Nut',))
            self.fails(code, quarter, 'bores along Z', 'bolt hole')

    def test_swapped_letters_fail(self):
        """Two numbers of a row exchanged in the recipe: the check names the feature."""
        code = 'R32-10B1-FDW-800-1000-0.018'
        n = cat.SIZES['32-10B1']
        first = 'bolt hole 30 degrees from the oil hole'
        for changed, name in (
                (dict(flange_t=n['fit_l'], fit_l=n['flange_t']), 'T: flange thickness'),
                (dict(flange_t=n['fit_l'], fit_l=n['flange_t']), 'S: fit length'),
                (dict(fit_l=n['fit_l'] + n['flange_t']), 'S: fit length'),                  # S read from the flange face
                (dict(nut_l=n['nut_l'] + n['flange_t']), 'L: nut length'),                  # L read as the barrel alone
                (dict(flange_d=n['pcd'], pcd=n['flange_d']), 'F: flange diameter'),
                (dict(pcd=n['nut_d']), first + ': X, on the hole circle E'),
                (dict(hole_d=n['cb_d'], cb_d=n['cb_d'] + 1), first + ': X, on the hole circle E'),
                (dict(cb_d=n['cb_d'] + 1), first + ': Y counterbore'),
                (dict(cb_depth=n['flange_t'] - n['cb_depth']), first + ': Z counterbore depth'),
                (dict(fit_d=n['nut_d'] - 2), 'D: fit diameter'),
                (dict(barrel_d=n['nut_d']), 'barrel diameter at the right end'),
                (dict(length=800), 'total length of the shaft'),                                 # the thread length drawn
                (dict(d=n['nut_d'] - 4), 'nominal diameter at the left end')):
            with self.subTest(changed=changed):
                self.fails(code, build(code, **{k: str(v) for k, v in changed.items()}), name)

    def test_a_counterbore_in_the_barrel_side_fails(self):
        code = 'R32-10B1-FDW-800-1000-0.018'
        measurement, faces, edges, threads = build(code)
        left = measurement['bodies'][0]['bbox']['min'][0]
        back = left + cat.SIZES['32-10B1']['flange_t']
        for edge in edges['Nut']:
            if back >= edge['start'][0] == edge['mid'][0] == edge['end'][0]:
                spread = [math.hypot(p[1], p[2]) for p in edge.values()]
                if max(spread) - min(spread) > 1e-6:                # a circle of a bolt hole
                    for p in edge.values():
                        p[0] = left + back - p[0]
        self.fails(code, (measurement, faces, edges, threads), 'bolt hole 30 degrees from the oil hole: Y opens')

    def test_chosen_and_scaled_values_are_never_counted_as_checked(self):
        rows = checker.evaluate(GEN.parse('R32-10B1-FDW-800-1000-0.018'), *build('R32-10B1-FDW-800-1000-0.018')).rows
        gaps = {r[1] for r in rows if r[0] == 'GAP'}
        self.assertLessEqual({'oil hole from the flange face', 'oil hole depth from the top of the rim', 'oil hole bore', 'nut bore',
                              'nut in the middle of the shaft'}, gaps)

    def test_a_missing_or_extra_body_or_thread_fails(self):
        code = 'R32-10B1-FDW-800-1000-0.018'
        measurement, faces, edges, threads = build(code)
        measurement['bodies'] = measurement['bodies'][:1]
        self.fails(code, (measurement, faces, edges, threads), 'closed bodies', 'total length of the shaft')
        self.fails('R32-10B1-FDW', build(code), 'closed bodies')
        thread = {'designation': 'M6', 'axis': [0, 0, 1], 'axis_point': [5, 0, 0], 'start': 0, 'end': 5}
        self.fails('R32-10B1-FDW', (*build('R32-10B1-FDW')[:3], [thread]), 'threads in the part')


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_spellings(self):
        self.assertEqual(self.same('R32-10B1-FDW-800-1000-0.018'), ('R32-10B1-FDW-800-1000-0.018', None))
        self.assertEqual(self.same('1R32-10B1-FDW-800-1000-0.018'), ('1R32-10B1-FDW-800-1000-0.018', None))
        self.assertEqual(self.same('R32-10B1-FDW-800-1000-0.018'.lower().replace('r', 'r ', 1)), ('R32-10B1-FDW-800-1000-0.018', None))
        for other in ('2R32-10B1-FDW-800-1000-0.018', 'R32-10B1-FDW-800-1000-0.018'.replace('-FDW', '-FSW'), 'R33-10T4-FDW', 'LR32-10B1-FDW-800-1000-0.018'):
            self.assertEqual(solidcraft(other), (None, 'no template'))
            self.assertRegex(python(other)[1], r'^`.*` is not a .* ordering code$')

    def test_sample_refusals_state_their_reason(self):
        lines = [line for line in (GEN.dir / 'codes.txt').read_text().splitlines() if line.startswith('!')]
        self.assertGreater(len(lines), 15)
        for line in lines:
            code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_every_size_and_only_the_printed_sizes(self):
        self.assertEqual(set(cat.SIZES), set(TABLE))
        for size in TABLE:
            got = self.same(f'R{size}-FDW')
            self.assertEqual(got[1] is None, size not in REFUSED_ALONE, size)
        for size in ('32-7T4', '32-10X9', '40-10', '16-5T'):
            self.assertIn('offered for diameter', self.same(f'R{size}-FDW')[1])

    def test_the_longest_shaft_of_every_diameter_and_grade(self):
        limits = {16: (600, 720, 900, 1000, 1000, 1410, 1500),
                  20: (700, 950, 1300, 1400, 1400, 1700, 1800),
                  25: (1000, 1300, 1700, 1800, 1800, 2400, 2500),
                  28: (1000, 1500, 1800, 2000, 2000, 2500, 3000),
                  32: (1200, 1800, 2200, 2500, 2500, 3000, 3000),
                  36: (1300, 1800, 2200, 3200, 3200, 3200, 4000),
                  40: (1500, 2300, 2900, 3500, 3500, 3800, 4000),
                  45: (1600, 2500, 3200, 4000, 4000, 4000, 4000),
                  50: (1800, 3100, 4000, 4500, 4500, 5000, 5600),
                  55: (2000, 3500, 5000, 5000, 5000, 5500, 5600),
                  63: (2000, 4000, 5200, 6000, 6000, 6900, 6900),
                  70: (2000, 4000, 5500, 7100, 7100, 7100, 7100),
                  80: (2000, 4000, 6300, 10000, 10000, 10000, 10000),
                  100: (2000, 4000, 6300, 10000, 10000, 10000, 10000)}
        grades = {'0.0035': 0, '0.005': 1, '0.006': 2, '0.008': 3, '0.012': 4, '0.018': 5, '0.023': 6}
        self.assertEqual(list(cat.ACCURACY), list(grades))
        for d, most in limits.items():
            size, nut = min(((k, r['nut_l']) for k, r in cat.SIZES.items() if k.split('-')[0] == str(d) and k not in REFUSED_ALONE), key=lambda v: v[1])
            for accuracy, i in grades.items():
                code = f'R{size}-FDW-{nut}-{most[i]}-{accuracy}'
                self.assertEqual(self.same(code), (code, None))
                self.assertIn(f'is above {most[i]} mm', self.same(f'R{size}-FDW-{nut}-{most[i] + 1}-{accuracy}')[1])

    def test_lengths_against_each_other_and_the_nut(self):
        nut = cat.SIZES['32-10B1']['nut_l']
        code = lambda thread, total: f'R32-10B1-FDW-{thread}-{total}-0.018'
        self.assertIsNone(self.same(code(nut, nut))[1])
        self.assertIn('is shorter than the nut', self.same(code(nut - 1, 1000))[1])
        self.assertIn('is longer than total length', self.same(code(801, 800))[1])
        for bad in ('0', '0800', '800.5', '800000', 'X'):
            self.assertIn('is not a whole number of millimeters', self.same(code(bad, 1000))[1])
            self.assertIn('is not a whole number of millimeters', self.same(code(800, bad))[1])
        for accuracy in ('0.05', '0.050', '0.0180', 'C5', '1'):
            self.assertIn('is not offered', self.same(f'R32-10B1-FDW-800-1000-{accuracy}')[1])

    def test_options_and_note_letters_name_the_code_without_them(self):
        self.assertEqual(set(cat.MARKS), {'D', 'M', 'H', 'L', 'DIN', 'E2', 'R1', 'C1', 'C2', 'Q1'})
        for mark in cat.MARKS:
            for code in (f'R32-10B1-FDW-800-1000-0.018-{mark}', f'R32-10B1-FDW{mark}-800-1000-0.018'):
                message = self.same(code)[1]
                self.assertIn(f': {mark}, ', message)
                self.assertTrue(message.endswith('but not modeled; without it: R32-10B1-FDW-800-1000-0.018'), message)
        self.assertTrue(self.same('R32-10B1-FDW-M-E2')[1].endswith('but not modeled'))      # two of them: no code without one is offered

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(6466)
        for _ in range(1200):
            code = rng.choice(['R', '1R', 'r', 'R ', 'R-', '2R', '']) + rng.choice([*TABLE, '32-7T4', '8-2T3', '33-5T4'])
            code += rng.choice(['-', '-', '-', '', '--']) + rng.choice(['FDW', 'FDW', 'FDW', 'FSW'])
            fields = rng.choice([[], ['800', '1000', '0.018'], ['200', '300', '0.023'], ['400', '5000', '0.0035'], ['800', '1000'], ['0800', '1000', '0.018'],
                                 ['10', '200', '0.05']])
            fields += rng.choice([[], [], ['M'], ['E2'], ['DIN'], ['']])
            code += ''.join('-' + f for f in fields)
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-RMT0.4') + code[at:]])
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


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('fdw-ball-screw').items():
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
            for words in ('drawn at the nominal diameter', 'Not made, endorsed or checked'):
                self.assertIn(words, text)
            self.assertEqual('a chosen place' in text, code.count('-') > 2)


if __name__ == '__main__':
    unittest.main()
