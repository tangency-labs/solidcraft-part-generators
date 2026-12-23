"""MISUMI knurled handwheels and knurled knobs: the printed values, the check against the recipe's own shape, the two code readers."""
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
from tests import rhai_reader, thread_picks

ID = 'misumi.hok.knurled-knob'
GEN = next(g for g in registry.generators() if g.id == ID)
cat, checker = GEN.module('catalogue'), GEN.module('check')
DESIGNS = ('hok-handwheel', 'hok-slit-handwheel', 'hok-tapped-knob', 'hok-threaded-knob')
READERS = rhai_reader.readers(GEN.dir)

# 2019 US p.3210, typed from the page a second time.
# D: d of HOK and HOKN only, d, d with slit, H, A, S, D1, Lr, h, P, B, G, M
WHEELS = {40: (6, 8, 8, 25, 12, 13, 22, 15, 6.5, 14.5, 13, 18.8, 5), 50: (8, 10, 10, 28, 13, 15, 27, 18, 7.5, 17, 13, 18.8, 5),
          63: (10, 12, 12, 32, 14, 18, 35, 22, 9, 23, 14, 20.8, 5), 80: (12, 16, None, 40, 15, 25, 45, 28, 12.5, 30, 16, 23.8, 6)}
SLIT = {40: (10, 1.5, 7, 4.5, 8.5, 4.5, 4), 50: (11, 1.5, 9, 5, 8.5, 4.5, 4), 63: (12, 1.5, 11, 6, 10, 5.5, 5)}   # h1, W, X, Y, d1, d2, M1
KC = {40: {10: 5, 11: 5}, 50: {10: 5, 11: 5, 12: 5}, 63: {12: 5, 14: 5, 15: 5, 16: 6, 17: 6}, 80: {v: 6 for v in range(16, 22)}}   # KC: M
KEYWAYS = {10: (4, 1.8), 11: (4, 1.8), 12: (4, 1.8), 14: (5, 2.3), 15: (5, 2.3), 16: (5, 2.3), 17: (5, 2.3),            # KC: b, t
           18: (6, 2.8), 19: (6, 2.8), 20: (6, 2.8), 21: (6, 2.8)}
HC = {40: (8, 12), 50: (10, 15), 63: (12, 20), 80: (16, 24)}
SC = {40: (10, 12), 50: (10, 12), 63: (10, 15), 80: (10, 23)}
# p.3211. M: D, d, A, T, H, S, l, L; thick: M: D, d, S, l, L, {A: (T, H)}
THIN = {3: (12, 6, 2.5, 3, 7.5, 5, 1, '6 10 16'), 4: (16, 8, 3.5, 4, 9.5, 6, 1.2, '6 10 16 20'), 5: (20, 10, 4, 5, 11.5, 7.5, 1.4, '10 16 20 25'),
        6: (24, 12, 5, 6, 15, 10, 1.5, '10 16 20 25 30'), 8: (30, 16, 6, 8, 18, 12, 2, '16 20 25 30'), 10: (36, 20, 8, 10, 23, 15, 2.5, '20 25 30 40')}
THICK = {3: (12, 6, 5, 1, '6 10', {5: (5.5, 10), 6: (6.5, 11), 8: (9, 13), 12: (13.5, 17)}),
         4: (16, 8, 6, 1.2, '6 10 16', {7: (7.5, 13), 9: (10.5, 15), 11: (12, 17), 17: (18.5, 23)}),
         5: (20, 10, 7.5, 1.4, '10 16 20', {8: (9, 15.5), 10: (11, 17.5), 12: (13, 19.5), 26: (29.5, 33.5)}),
         6: (24, 12, 10, 1.5, '10 16 20 25 30', {10: (11, 20), 13: (14, 23), 15: (16, 25), 25: (26.5, 35)}),
         8: (30, 16, 12, 2, '16 20 25 30', {12: (14, 24), 15: (17, 27), 30: (31.5, 42)}),
         10: (36, 20, 15, 2.5, '20 25 30 40', {16: (18, 31), 20: (22, 35), 40: (41.5, 55)})}
STUD_TYPES = {'thin': 'NOB NOOS NOBB NOOSF NKB NKOS NKBB NKOSF', 'thick': 'NOBA NOOSA NOBAB NOOSAF NKBA NKOSA NKBAB NKOSAF'}
TAP_TYPES = {'thin': 'NOM NOMS NOMB NKM NKMS NKMB', 'thick': 'NOMA NOMSA NOMAB NKMA NKMSA NKMAB'}
WHEEL_TYPES = 'HOK HBK HOKW HBKW HOKS HOKN HBKN HOKNW HBKNW HOKNS HBKNS HOKP HOKNP'
ALTERATION_PAGE = '(2019 US catalog p.3210)'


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


RECIPES = {d: json.loads((GEN.dir / 'parametric' / d / f'{d}.recipe.json').read_text())['commands'] for d in DESIGNS}
VALID = [line.code for line in GEN.codes() if line.valid]


def shape(code, **changed):
    """The features of the recipe that are on in the row the reader picks for `code`, with their numbers."""
    design, message = rhai_reader.read(GEN.dir, code)
    if design is None:
        raise ValueError(message)
    reply = READERS[design].parse(code)[0]
    commands = RECIPES[design]
    row = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    given = {k.removeprefix('param:'): v for k, v in row.items() if k.startswith('param:')}
    given.update(reply['parameters'])
    off = {k.removeprefix('suppress:') for k, v in row.items() if k.startswith('suppress:') and v in (True, 'true')}
    values = {}

    def at(expression):
        return thread_picks.value(expression, values)
    features, points = [], []
    for c in commands:
        p = c['params']
        if c['command'] == 'parameters.add' and p['unit'] != 'text':
            values[p['name']] = float(changed.get(p['name'], given.get(p['name'], p['expression'])))
    for c in commands:
        kind, p = c['command'], c['params']
        if kind == 'sketch.line':
            points = [tuple(at(v) for v in q) for q in p['points']]
        if not kind.startswith('solid.') or p['name'] in off:
            continue
        f = {'kind': kind, 'name': p['name'], 'body': p.get('body_name') or (p.get('targets') or [None])[0], 'op': p.get('operation')}
        if kind == 'solid.cylinder':
            f.update(axis='XYZ'.index(p['axis']), base=[at(v) for v in p['base']], r=at(p['diameter']) / 2, h=at(p['height']))
        elif kind == 'solid.box':
            f.update(low=[at(v) for v in p['corner']], size=[at(p[k]) for k in ('length', 'width', 'height')])
        elif kind == 'solid.extrude':
            f.update(points=points, h=at(p['distance']))
        elif kind == 'solid.thread':
            f.update(body=p['faces'][0]['body'], point=p['faces'][0]['point'], start=p['from'], designation=p['designation'],
                     length=at(p['length']) if 'length' in p else None)
        features.append(f)
    return features


def ring(axis, center, station, radius):
    """A circular edge as start, mid and end."""
    out = []
    for angle in (0, 2, 4):
        p = [center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)]
        p.insert(axis, station)
        out.append(p)
    return dict(zip(('start', 'mid', 'end'), out))


def flat(axis, centroid):
    return {'plane_normal': [float(i == axis) for i in range(3)], 'centroid': list(centroid)}


def measured(features):
    """What SolidCraft measures on these features: bodies, faces and edges of each body, and threads."""
    bodies, faces, edges, threads = [], {}, {}, []
    solids = [f for f in features if f['kind'] == 'solid.cylinder' and f['op'] in ('new', 'join')]
    for name in dict.fromkeys(f['body'] for f in solids):
        own = [f for f in solids if f['body'] == name]
        low = [min(f['base'][i] - (0 if i == 0 else f['r']) for f in own) for i in range(3)]
        high = [max(f['base'][i] + (f['h'] if i == 0 else f['r']) for f in own) for i in range(3)]
        bodies.append({'name': name, 'closed': True, 'bbox': {'min': low, 'max': high}})
        edges[name] = [ring(0, f['base'][1:], x, f['r']) for f in own for x in (f['base'][0], f['base'][0] + f['h'])]
        faces[name] = [{'cylinder': {'axis': [1., 0, 0], 'origin': f['base'], 'radius': f['r']}} for f in own]
        last = own[-1]                                        # the hub or the boss: what a cross hole goes through
        slits = [f for f in features if f['kind'] == 'solid.box' and f['body'] == name]
        slot = next((f for f in slits if f['name'] == 'HubSlot'), None)
        bores = [f for f in features if f['kind'] == 'solid.cylinder' and f['op'] == 'cut' and f['body'] == name and f['axis'] == 0]
        for f in features:
            if f['body'] != name or f['op'] != 'cut':
                continue
            if f['kind'] == 'solid.cylinder':
                others = [i for i in range(3) if i != f['axis']]
                center = [f['base'][i] for i in others]
                start, end = f['base'][f['axis']], f['base'][f['axis']] + f['h']
                faces[name].append({'cylinder': {'axis': [float(i == f['axis']) for i in range(3)], 'origin': f['base'], 'radius': f['r']}})
                stations = [min(max(s, low[0]), high[0]) for s in (start, end)] if f['axis'] == 0 else []
                if f['axis'] == 1 and slot:                   # clamp screw holes: flat ends at the seat and at the slot walls
                    half = slot['size'][1] / 2
                    if f['name'] == 'ScrewSeat':
                        stations = [end]
                    elif f['name'] == 'ScrewClearance':
                        seat = next(s for s in features if s['name'] == 'ScrewSeat')
                        stations = [seat['base'][1] + seat['h'], -half]
                    else:
                        stations = [half]
                edges[name] += [ring(f['axis'], center, s, f['r']) for s in stations]
            elif f['kind'] == 'solid.box':
                a, b = f['low'], [x + y for x, y in zip(f['low'], f['size'])]
                mid = [(x + y) / 2 for x, y in zip(a, b)]
                if f['name'] == 'KeyCut':                     # the two walls and the floor
                    faces[name] += [flat(1, (mid[0], y, mid[2])) for y in (a[1], b[1])] + [flat(2, (mid[0], 0, b[2]))]
                elif f['name'] == 'CrossSlit':
                    faces[name] += [flat(0, (x, 0, mid[2])) for x in (a[0], b[0])] + [flat(2, (mid[0], 0, a[2]))]
                else:
                    faces[name] += [flat(1, (mid[0], y, last['r'] / 2 if b[2] > 1 else -last['r'] / 2)) for y in (a[1], b[1])]
                    if not any(s['name'] == 'CrossSlit' for s in slits):
                        faces[name].append(flat(0, (a[0], 0, mid[2])))        # the end wall of the slot
            else:
                around = f['points'] + f['points'][:1]
                for (y1, z1), (y2, z2) in zip(around, around[1:]):
                    size = math.dist((y1, z1), (y2, z2))
                    faces[name].append({'plane_normal': [0., (z2 - z1) / size, (y1 - y2) / size], 'centroid': [1., (y1 + y2) / 2, (z1 + z2) / 2]})
                    edges[name].append({'start': [low[0], y1, z1], 'mid': [1., y1, z1], 'end': [min(high[0], f['h']), y1, z1]})
        for f in features:
            if f['kind'] != 'solid.thread' or f['body'] != name:
                continue
            axis = next(i for i in range(3) if abs(f['start'][i]) >= 1000)
            wall = [c for c in features if c['kind'] == 'solid.cylinder' and c['axis'] == axis
                    and f"M{f['name'].lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz')}" == f['designation']
                    and re.search(r'\d*$', c['name'])[0] == re.search(r'\d*$', f['name'])[0] and c['name'][:3] in (f['name'][:3], 'Bor')]
            host = wall[0] if wall else next(c for c in features if c['name'] == 'Stud')
            first, final = host['base'][axis], host['base'][axis] + host['h']
            if axis == 0:
                first, final = max(first, low[0]), min(final, high[0])
            else:
                if slot:
                    first = slot['size'][1] / 2
                elif bores:
                    first = bores[0]['r']
                else:                                         # a square hole: the screw meets its top corner
                    first = max(z for c in features if c['name'] == 'SquareHole' for y, z in c['points'])
                final = last['r']
            if f['length']:                                   # counted from the side of `from`
                first, final = (final - f['length'], final) if f['start'][axis] > 0 else (first, first + f['length'])
            threads.append({'designation': f['designation'], 'axis': [float(i == axis) for i in range(3)],
                            'axis_point': [0. if i == axis else host['base'][i] for i in range(3)], 'start': first, 'end': final})
    return {'bodies': bodies}, faces, edges, threads


def mirrored(result, axis, about=0.):
    """The same measurement of the mirror image."""
    def flip(p, vector=False):
        q = list(p)
        q[axis] = -q[axis] + (0 if vector else 2 * about)
        return q
    measurement, faces, edges, threads = result
    bodies = []
    for b in measurement['bodies']:
        a, z = flip(b['bbox']['min']), flip(b['bbox']['max'])
        bodies.append(dict(b, bbox={'min': [min(p) for p in zip(a, z)], 'max': [max(p) for p in zip(a, z)]}))
    out = {}
    for name, listed in faces.items():
        out[name] = [dict(f, cylinder=dict(f['cylinder'], origin=flip(f['cylinder']['origin']), axis=flip(f['cylinder']['axis'], True)))
                     if 'cylinder' in f else {'plane_normal': flip(f['plane_normal'], True), 'centroid': flip(f['centroid'])} for f in listed]
    return ({'bodies': bodies}, out, {n: [{k: flip(p) for k, p in e.items()} for e in listed] for n, listed in edges.items()},
            [dict(t, axis=flip(t['axis'], True), axis_point=flip(t['axis_point'])) for t in threads])


def failed(code, result=None, part=None):
    return {r[1] for r in checker.evaluate(part or GEN.parse(code), *(result or measured(shape(code)))).rows if not r[0]}


class Printed(unittest.TestCase):
    def test_handwheel_sizes(self):
        columns = 'd_star d_std d_slit H A S D1 Lr h P B G M'.split()
        self.assertEqual({int(k): tuple(r[c] for c in columns) for k, r in cat.WHEELS.items()}, WHEELS)
        self.assertEqual({int(k): tuple(r[c] for c in 'h1 W X Y d1 d2 M1'.split()) for k, r in cat.SLIT.items()}, SLIT)
        for row in cat.WHEELS.values():
            self.assertEqual(row['H'], row['A'] + row['S'])
        self.assertEqual(cat.DRAWING['slot_w']['value'], 1.5)

    def test_alterations(self):
        self.assertEqual({int(k): (r['HC_min'], r['HC_max']) for k, r in cat.HC.items()}, HC)
        self.assertEqual({int(k): (r['SC_min'], r['SC_max']) for k, r in cat.SC.items()}, SC)
        for bore, m in [(8, 5), (15, 5), (16, 6), (22, 6), (23, 8), (24, 8)]:
            d = next(k for k, (a, b) in HC.items() if a <= bore <= b)
            self.assertEqual(GEN.parse(f'HBK{d}-HC{bore}').taps, (('top', m), ('side', m)))
        for square, c in [(10, .5), (14, .5), (15, 1), (23, 1)]:
            self.assertEqual(GEN.parse(f'HBK80-SC{square}').corner, c)
        self.assertEqual({int(k): r['MC'] for k, r in cat.MC.items()}, {6: 3, 8: 4, 10: 5})
        self.assertEqual({(int(d), v): m for (d, v), m in cat.KC.items()}, {(d, v): m for d, row in KC.items() for v, m in row.items()})
        self.assertEqual(cat.KEYWAYS, KEYWAYS)

    def test_knob_sizes(self):
        want = {str(m): ('thin', m, D, d, A, T, H, S, l, length) for m, (D, d, A, T, H, S, l, length) in THIN.items()}
        for m, (D, d, S, l, length, heads) in THICK.items():
            want.update({f'{m}-{A}': ('thick', m, D, d, A, T, H, S, l, length) for A, (T, H) in heads.items()})
        got = {k: tuple(r[c] for c in 'group M D d A T H S l'.split()) + (str(r['L_stock']).replace('|', ' '),) for k, r in cat.KNOBS.items()}
        self.assertEqual(got, want)
        for row in cat.KNOBS.values():
            stock = [int(v) for v in str(row['L_stock']).split('|')]
            self.assertEqual((row['L_min'], row['L_max'], row['H']), (stock[0], stock[-1], row['A'] + row['S']))

    def test_types(self):
        self.assertEqual({k for k, t in cat.KNOB_TYPES.items() if t['design'] == 'hok-threaded-knob'}, set(' '.join(STUD_TYPES.values()).split()))
        self.assertEqual({k for k, t in cat.KNOB_TYPES.items() if t['design'] == 'hok-tapped-knob'}, set(' '.join(TAP_TYPES.values()).split()))
        self.assertEqual(list(cat.WHEEL_TYPES), WHEEL_TYPES.split())
        for typ, t in cat.KNOB_TYPES.items():
            self.assertEqual((t['step'], t['group']), ('plain' if typ[1] == 'O' else 'stepped', 'thick' if 'A' in typ else 'thin'))
            self.assertEqual(t['L_form'], None if typ[2] == 'M' else 'every mm' if typ[-1] == 'F' else 'stock')
        for typ, t in cat.WHEEL_TYPES.items():
            self.assertEqual((t['handle'], t['tapped']), ('without' if 'N' in typ else 'with', 'yes' if typ[1] == 'O' else 'no'))
            self.assertEqual(t['small_d'], 'yes' if typ in ('HOK', 'HOKN') else 'no')
            self.assertEqual(t['material'], '304 stainless steel' if typ[-1] == 'S' else '5056 aluminum alloy')

    def test_threads(self):
        self.assertEqual({int(k): (r['pitch'], r['drill']) for k, r in cat._load('threads.csv').items()},
                         {3: (.5, 2.5), 4: (.7, 3.3), 5: (.8, 4.2), 6: (1, 5), 8: (1.25, 6.8), 10: (1.5, 8.5)})

    def test_scaled_slit_depth_only_for_the_drawn_size(self):
        drawn = dict(D=34.21, D1=18.79, d=6.845, P=12.41, B=11.12, X=5.98, d1=7.26, d2=3.85, M1=3.43)     # vertical lengths only (sources.toml)
        h1, w, x, y, d1, d2, m1 = SLIT[40]
        printed = dict(D=40, D1=22, d=8, P=14.5, B=13, X=x, d1=d1, d2=d2, M1=m1)
        depth = min(12.80 / drawn[k] * printed[k] for k in drawn)
        self.assertEqual({k: r['slit_depth'] for k, r in cat.SCALED.items()}, {40: math.floor(depth * 10) / 10} if 40 in cat.SCALED
                         else {'40': math.floor(depth * 10) / 10})
        # The drawing ends the slit at the far wall of the bore: D1/2 + d/2 = 15 for D 40. For D 50 and 63 the same smallest
        # scaling (14.9, 16.1) ends short of the axis or in mid-bore, so no scaled value is used there.
        self.assertLess(abs(depth - (22 + 8) / 2), 0.1)
        for d, code in ((50, 'HOKP50-10'), (63, 'HOKP63-12')):
            self.assertEqual(GEN.parse(code).slit_depth, 0)
            self.assertNotIn('CrossSlit', {f['name'] for f in shape(code)})
            gaps = [r for r in checker.evaluate(GEN.parse(code), *measured(shape(code))).rows if r[0] == checker.GAP]
            self.assertIn('cross slit', {r[1] for r in gaps})
        self.assertIn('CrossSlit', {f['name'] for f in shape('HOKP40-8')})
        rows = checker.evaluate(GEN.parse('HOKP40-8'), *measured(shape('HOKP40-8'))).rows
        self.assertEqual([r[0] for r in rows if r[1] == 'cross slit depth'], [checker.GAP])

    def test_clamp_screw_seat_stays_inside_the_hub_end(self):
        """Why the clamp screw is at h1/2 and not at h/2: with h/2 the d1 seat would break out of the hub end."""
        for d, z in SLIT.items():
            self.assertGreater(z[0] / 2, z[4] / 2)
            self.assertLess(WHEELS[d][8] / 2, z[4] / 2)


class Shape(unittest.TestCase):
    def test_every_code_of_codes_txt_passes(self):
        for code in VALID:
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_every_row_is_built_once(self):
        built = {(GEN.parse(c).design, READERS[GEN.parse(c).design].parse(c)[0]['configuration']) for c in VALID}
        rows = {(d, c['params']['name']) for d in DESIGNS for c in RECIPES[d] if c['command'] == 'config.row'}
        self.assertEqual(built, rows)

    def test_mirror_images_fail(self):
        for code, axis, middle, name in [
                ('NOB6-20', 0, 12.5, 'A head thickness'), ('NKB6-20', 0, 17.5, 'A head thickness'), ('NKM6', 0, 7.5, 'A head thickness'),
                ('NKMS6-MC', 2, 0, 'MC set screw: on its side, inside the boss wall'), ('HOK40-8', 0, 12.5, 'A rim width'),
                ('HOKN40-8', 0, 12.5, 'bore opens in the hub end'), ('HOKN40-8', 2, 0, 'set screw, top: on its side, inside the boss wall'),
                ('HBK40-8', 2, 0, 'P handle axis below the wheel axis'), ('HBKN50-HC10', 1, 0, 'set screw, right: on its side, inside the boss wall'),
                ('HBKN50-HC10', 2, 0, 'set screw, top: on its side, inside the boss wall'), ('HOKNP50-10', 1, 0, 'Y screw seat, left of the axis'),
                ('HOKNP50-10', 1, 0, 'M1 clamp screw, right of the slot: on its side, inside the boss wall'),
                ('HOKNP50-10', 2, 0, 'slot on the top side only'), ('HOKNP40-8', 0, 12.5, 'h1 hub end to the cross slit'), ('HBKN63-KC16', 2, 0, 't keyway depth from where its walls meet the bore')]:
            with self.subTest(code=code, axis='XYZ'[axis]):
                self.assertIn(name, failed(code, mirrored(measured(shape(code)), axis, middle)))

    def test_swapped_letters_fail(self):
        for code, first, second, name in [
                ('HOK50-10', 'A', 'S', 'A rim width'), ('HOK50-10', 'Lr', 'S', 'Lr bore depth from the hub end'), ('HOK50-10', 'h', 'M', 'set screw, top: hole at its printed place'),
                ('HOK50-10', 'P', 'B', 'P handle axis below the wheel axis'), ('HOK50-10', 'G', 'P', 'G handle end in front of the rim'),
                ('HOK50-10', 'H', 'D1', 'H front face to hub end'), ('NKB6-20', 'A', 'S', 'A head thickness'), ('NKB6-20', 'H', 'S', 'H outer face to the end of the boss'),
                ('NKB6-20', 'D', 'd', 'D head diameter (Y)'), ('NKB6-20', 'l', 'S', 'l, seat to the start of the thread'), ('NOM6', 'T', 'A', 'T outer face to the end of the boss'),
                ('NOM6', 'T', 'H', 'T outer face to the end of the boss')]:
            with self.subTest(code=code, swapped=f'{first} <-> {second}'):
                part = GEN.parse(code)
                part.size = dict(part.size, **{first: part.size[second], second: part.size[first]})
                self.assertIn(name, failed(code, part=part))
        for first, second, name in [('X', 'Y', 'Y screw seat, left of the axis'), ('d1', 'd2', 'd2 clearance hole ends in the slot'), ('h1', 'X', 'slot ends h1 + W from the hub end'),
                                    ('W', 'd2', 'slot ends h1 + W from the hub end'), ('M1', 'Y', 'M1 clamp screw, right of the slot: thread')]:
            with self.subTest(code='HOKP50-10', swapped=f'{first} <-> {second}'):
                part = GEN.parse('HOKP50-10')
                part.slit = dict(part.slit, **{first: part.slit[second], second: part.slit[first]})
                self.assertIn(name, failed('HOKP50-10', part=part))

    def test_wrong_shapes_fail(self):
        for code, changed, name in [
                ('HOK50-10', dict(bore_x=-1), 'Lr bore depth from the hub end'), ('HBK50-HC10', dict(bore_x=10), 'bore depth: through to the front face'),
                ('HOK50-10', dict(tap_h=9), 'set screw, top: hole at its printed place'), ('HOK50-10', dict(grip_p=-17), 'P handle axis below the wheel axis'),
                ('HOK50-10', dict(bore_d=8), 'bore opens in the hub end'), ('HBK50-SC12', dict(square=11), 'SC across the flats, side 1'),
                ('HBK50-SC12', dict(square_c=1), 'C leg along the side, corner 1'), ('HOKP40-8', dict(slit_depth=12), 'cross slit cut to the scaled depth'),
                ('HOKP63-12', dict(slot_w=2), 'slot 1.5 wide, centered on the axis'), ('HOKP63-12', dict(screw_z=9), 'Y screw seat, left of the axis'),
                ('HBK63-KC16', dict(key_top=11), 't keyway depth from where its walls meet the bore'), ('HBK63-KC16', dict(key_b=4), 'b keyway width'),
                ('NOB6-20', dict(seat_x=15), 'M stud starts at the seat'), ('NOB6-20', dict(stud_l=25), 'L stud length outside the seat'),
                ('NKB6-20', dict(neck=0), 'l, seat to the start of the thread'), ('NOM6', dict(boss_s=10), 'T outer face to the end of the boss')]:
            with self.subTest(code=code, changed=changed):
                self.assertIn(name, failed(code, measured(shape(code, **changed))))

    def test_types_are_told_apart(self):
        for want, built, name in [('NOB6-20', 'NKB6-20', 'no boss: the stud starts at the back of the head'), ('NKB6-20', 'NOB6-20', 'M stud starts at the seat'),
                                  ('NOM6', 'NKM6', 'T outer face to the end of the boss'), ('NKMS6-MC', 'NKMS6', 'MC set screw: thread'),
                                  ('NOM6', 'NOB6-20', 'one tapped hole on the axis'), ('NOB6-20', 'NOM6', 'no hole on the axis'),
                                  ('HBK50-10', 'HOK50-10', 'threads in all'), ('HOK50-10', 'HOKN50-10', 'closed bodies'),
                                  ('HBK50-HC10', 'HOK50-10', 'set screw, right: thread'), ('HBK50-SC10', 'HBK50-HC10', 'square hole: four sides at 45 degrees'),
                                  ('HOKP40-8', 'HOK40-8', 'h1 hub end to the cross slit'), ('HBK50-KC12', 'HBK50-HC12', 'one keyway floor'),
                                  ('HOK50-SC12', 'HBK50-SC12', 'set screw, top: thread')]:
            with self.subTest(want=want, built=built):
                self.assertIn(name, failed(want, measured(shape(built))))

    def test_a_corner_cut_in_two_by_the_set_screw_counts_once(self):
        measurement, faces, edges, threads = measured(shape('HOK50-SC12'))
        top = [f for f in faces['Handwheel'] if f.get('plane_normal') and abs(f['plane_normal'][1]) < 1e-6 and f['centroid'][2] > 0]
        self.assertEqual(len(top), 1)
        halves = faces['Handwheel'] + [dict(top[0], centroid=[9.0, *top[0]['centroid'][1:]])]
        self.assertEqual(failed('HOK50-SC12', (measurement, {**faces, 'Handwheel': halves}, edges, threads)), set())

    def test_square_hole_stands_on_a_corner(self):
        measurement, faces, edges, threads = measured(shape('HBKN50-SC10'))
        turned = [dict(f, plane_normal=[0., (n[1] - n[2]) / math.sqrt(2), (n[1] + n[2]) / math.sqrt(2)],
                       centroid=[c[0], (c[1] - c[2]) / math.sqrt(2), (c[1] + c[2]) / math.sqrt(2)])
                  if (n := f.get('plane_normal')) and (c := f['centroid']) else f for f in faces['Handwheel']]
        self.assertIn('SC across the flats, side 1', failed('HBKN50-SC10', (measurement, {'Handwheel': turned}, edges, threads)))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_printed_examples(self):
        # The page sets the letter O of three examples as a digit zero; the type tables print the letter.
        for code in ('HOK40-6', 'HBKNW40-8', 'HOKP63-12', 'HBK50-HC10', 'NOB3-10', 'NOBA4-6-7', 'NKMS6-MC'):
            self.assertEqual(self.same(code), (code, None))
        for d, bore in (('40', '8'), ('50', '10'), ('63', '12'), ('80', '16')):       # printed: when d is not specified
            self.assertEqual(self.same(f'HOK{d}'), (f'HOK{d}-{bore}', None))

    def test_exactly_the_offered_handwheels(self):
        for typ in WHEEL_TYPES.split():
            for d, row in WHEELS.items():
                offered = {row[1]} | ({row[0]} if typ in ('HOK', 'HOKN') else set())
                if typ.endswith('P'):
                    offered = {row[2]} - {None}
                got = {bore for bore in range(5, 21) if self.same(f'{typ}{d}-{bore}')[0]}
                self.assertEqual(got, offered, f'{typ}{d}')
                for letters, sizes in (('HC', HC), ('SC', SC)):
                    low, high = sizes[d]
                    free = not typ.endswith('P')
                    got = [v for v in (low - 1, low, high, high + 1) if self.same(f'{typ}{d}-{letters}{v}')[0]]
                    self.assertEqual(got, [low, high] if free else [], f'{typ}{d} {letters}')

    def test_exactly_the_offered_keyways(self):
        for typ in WHEEL_TYPES.split():
            for d in WHEELS:
                want = [] if typ.endswith('P') else sorted(KC[d])
                self.assertEqual([v for v in range(8, 24) if self.same(f'{typ}{d}-KC{v}')[0]], want, f'{typ}{d}')

    def test_exactly_the_offered_knobs(self):
        for group, types in STUD_TYPES.items():
            for typ in types.split():
                for m in range(2, 12):
                    size = (THIN if group == 'thin' else THICK).get(m)
                    stock = [int(v) for v in size[-1 if group == 'thin' else 4].split()] if size else []
                    lengths = range(stock[0], stock[-1] + 1) if stock and typ.endswith('F') else stock
                    tail = f'-{next(iter(size[5]))}' if size and group == 'thick' else '-5' if group == 'thick' else ''
                    tried = (5, 6, 7, 10, 11, 16, 17, 20, 21, 25, 26, 30, 31, 40, 41)
                    got = [v for v in tried if self.same(f'{typ}{m}-{v}{tail}')[0]]
                    self.assertEqual(got, [v for v in tried if v in lengths], f'{typ}{m}')
        for group, types in TAP_TYPES.items():
            for typ in types.split():
                for m in range(2, 12):
                    if group == 'thin':
                        self.assertEqual(bool(self.same(f'{typ}{m}')[0]), m in THIN, f'{typ}{m}')
                        self.assertEqual(bool(self.same(f'{typ}{m}-MC')[0]), typ == 'NKMS' and m in (6, 8, 10), f'{typ}{m}-MC')
                    else:
                        got = [a for a in range(4, 42) if self.same(f'{typ}{m}-{a}')[0]]
                        self.assertEqual(got, list(THICK[m][5]) if m in THICK else [], f'{typ}{m}')

    def test_refusals(self):
        p, q = ALTERATION_PAGE, '(2019 US catalog p.3211)'
        for code, message in [
                ('HBK40-6', f'HBK40-6: d 6 mm is printed for HOK and HOKN only {p}; HBK40-8 is offered'),
                ('HBKS40-8', f'HBKS40-8: a stainless steel handwheel with handle and without tap is not offered {p}; HBKNS40-8 is offered'),
                ('HOKP80-16', f'HOKP80-16: D 80 mm is not listed for HOKP {p}; listed: 40, 50, 63'),
                ('HOKP50-HC10', f'HOKP50-HC10: HC, KC and SC are not applicable to the types with slit {p}'),
                ('HBK50-KC14', f'HBK50-KC14: KC 14 mm is not listed for D 50 mm {p}; listed: 10, 11, 12'),
                ('HBK50-10-HC12', f'HBK50-10-HC12: an alteration takes the place of d {p}; HBK50-HC12 is offered'),
                ('HOK408', 'HOK408: did you mean HOK40-8?'), ('NOB1016', f'NOB1016: M1016 is not listed {q}; listed: 3, 4, 5, 6, 8, 10'),
                ('NOOS3-12', f'NOOS3-12: L 12 mm is not a stock length for M3 {q}; listed: 6, 10, 16; NOOSF3-12 is offered'),
                ('NOB3-10-5', f'NOB3-10-5: a thin knob takes no A, M3 has A 2.5 mm {q}; NOBA3-10-5 is offered'),
                ('NOBA4-10', f'NOBA4-10: the head thickness A is missing {q}; printed for M4: 7, 9, 11, 17'),
                ('NOBA3-16-5', f'NOBA3-16-5: L 16 mm is not a stock length for M3 {q}; listed: 6, 10'),
                ('NOMA4-6-7', f'NOMA4-6-7: a tapped knob takes no length L {q}; NOMA4-7 is offered'),
                ('NKM6-MC', f'NKM6-MC: MC is printed for NKMS only {q}; NKMS6-MC is offered'),
                ('NKMS5-MC', f'NKMS5-MC: MC is printed for M6, M8, M10 only {q}')]:
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_codes_txt_states_the_reasons(self):
        count = 0
        for line in (GEN.dir / 'codes.txt').read_text().splitlines():
            if line.startswith('!'):
                code, message = re.fullmatch(r'!(\S+)  # (.*)', line).groups()
                self.assertEqual(self.same(code), (None, message))
                count += 1
        self.assertGreater(count, 30)

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(3210)
        parts = ['3', '4', '5', '6', '8', '10', '12', '16', '20', '40', '50', '63', '80', '05', '7', 'HC10', 'HC', 'KC12', 'SC12', 'SC15', 'MC', 'S', 'X', '2.5', '']
        for _ in range(500):
            code = rng.choice([*cat.TYPES, 'HBKS', 'NOBC', 'hok'])
            code += rng.choice(['', '', '', '', '-', ' ']) + rng.choice(parts)
            for _ in range(rng.choice([0, 1, 1, 2, 3])):
                code += rng.choice(['-', '-', '-', '', '--', '.']) + rng.choice(parts)
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            elif 'ordering code' in (theirs[1] or ''):         # HOKP-S fits HOK and HOKP; the reader cannot see which separator was typed
                self.assertEqual(theirs[1].replace('-', ''), (ours[1] or 'accepted').replace('-', ''), code)
            else:
                self.assertEqual(theirs, ours, code)

    def test_the_registry_gives_the_codes_to_this_generator(self):
        for code in VALID:
            self.assertEqual(registry.find(code).id, ID)

    def test_each_declared_pattern_names_the_design_that_makes_the_code(self):
        matches = tomllib.loads((GEN.dir / 'generator.toml').read_text())['declares']['matches']
        for code in VALID + [f'{typ}50-10' for typ in cat.WHEEL_TYPES]:
            fit = [m['generator'] for m in matches if re.match(m['pattern'], code, re.I)]
            self.assertEqual(fit, [GEN.parse(code).design], code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for design in DESIGNS:
            for name, rows in GEN.module('tables').tables(design).items():
                with (GEN.dir / 'parametric' / design / 'tables' / name).open(newline='') as f:
                    self.assertEqual(list(csv.reader(f)), rows, name)

    def test_recipes_and_readers_are_sound(self):
        for design in DESIGNS:
            self.assertEqual(recipe_static.check(GEN.dir / 'parametric' / design), [])
            names = [c['params']['name'] for c in RECIPES[design] if c['command'] == 'parameters.add']
            self.assertLessEqual(len(names), 64)
            self.assertNotIn('g', names)

    def test_every_reader_sends_what_the_rows_leave_out(self):
        for design in DESIGNS:
            code = next(c for c in VALID if GEN.parse(c).design == design)
            sent = set(READERS[design].parse(code)[0]['parameters'])
            names = {c['params']['name'] for c in RECIPES[design] if c['command'] == 'parameters.add'}
            row = next(c['params']['values'] for c in RECIPES[design] if c['command'] == 'config.row')
            held = {k.removeprefix('param:') for k in row if k.startswith('param:')}
            self.assertEqual((names - held, sent & held), (sent, set()), design)

    def test_threads_start_beyond_the_part_and_on_a_wall_of_their_size(self):
        drills = {f'M{m}': d for m, d in cat.DRILLS.items()}
        for design in DESIGNS:
            self.assertGreater(thread_picks.check_picks(self, RECIPES[design], design), 0)
            for thread, _, live in thread_picks.picks(RECIPES[design]):
                self.assertEqual(max(abs(v) for v in thread['from']), 1000)
                on = {round(2 * c['radius'], 3) for c in thread_picks.walls(thread_picks.pick_of(thread), live)}
                size = thread['designation']
                self.assertEqual(on, {float(size[1:]) if design == 'hok-threaded-knob' else drills[size]}, (design, thread['name']))


if __name__ == '__main__':
    unittest.main()
