"""MISUMI square support units, fixed side: the printed values, the check on the recipe's own shape, the two code readers."""
import csv
import json
import math
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

ID = 'misumi.bsq.support-unit'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/support-unit'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['support-unit']
RECIPE = json.loads((PKG / 'support-unit.recipe.json').read_text())['commands']
TYPES = ('BSQ', 'BSQM', 'BSV', 'BSVM', 'BSA', 'BSAM', 'BSWG', 'BSWGN', 'BSWD')

# 2019 US pp.796-797, typed from the page a second time, one line for each letter.
LISTED = {'bsq': '8 10S 10 12 15', 'bsv': '6 8S 10S 10 12 15 20', 'bsa': '10S 10 12 15',
          'bswg': '8S 8 1022 10S 10 1223 12 1526 1528 15 20 25', 'bswd': '1022 10S 10 1223 12 1526 1528 15 20 25'}
COLUMNS = {
    'bsq': dict(d='8 10 10 12 15', L='23 27 27 27 29', L1='26 29.5 29.5 29.5 38', L2='4 6 6 6 5', B='32 36 36 36 46', H='32 43 43 43 52',
                h='17 25 25 25 30', P='23 26 26 26 34', M2='5 6 6 6 6', ell='6 10 10 10 12', C='14 17 17 17 19', T='14 17 17 19 22',
                seal='11.5 12 14 15 20'),
    'bsv': dict(L='20 23 24 24 24 25 42', L1='- - 6 6 6 6 10', L2='22.5 26 29.5 29.5 29.5 38 52', L3='3.5 4 6 6 6 5 10',
                B='42 52 70 70 70 80 95', H='22 28 36 36 36 41 56', h='11 14 18 18 18 21 28', P='30 38 52 52 52 60 75',
                d1='5.5 6.6 9 9 9 11 11', d2='9.5 11 14 14 14 17 17', ell='12 15 19 19 19 21 29', T='12 14 17 17 19 22 30',
                seal='- 10 12 14 15 20 25'),
    'bsa': dict(L='25 25 25 27', L1='4 4 4 6', L2='29.5 29.5 29.5 38', L3='5 5 5 6', B='60 60 60 70', H='39 39 43 48', h='22 22 25 28',
                B1='34 34 35 40', H1='21 21 24 27', P='46 46 46 54', C='13 13 13 15', d1='6.6 6.6 6.6 6.6', seal='12 14 15 20'),
    'bswg': dict(L='23 23 24 24 24 24 24 25 25 25 42 48', L1='- - 6 6 6 6 6 6 6 6 10 13', L2='26 26 29.5 29.5 29.5 29.5 29.5 38 38 38 52 59',
                 L3='4 4 6 6 6 6 6 5 5 5 10 14', B='52 52 70 70 70 70 70 80 80 80 95 105', H='32 32 40 43 43 41 43 46 48 50 58 68',
                 h='17 17 22 25 25 23 25 26 28 30 30 35', B1='25 25 36 36 36 36 36 41 41 41 56 66', H1='26 26 32 35 35 33 35 36 38 40 45 25',
                 P='38 38 52 52 52 52 52 60 60 60 75 85', Y='20 20 30 30 30 30 30 36 36 36 50 60', d1='6.6 6.6 9 9 9 9 9 11 11 11 11 11',
                 d2='11 11 14 14 14 14 14 17 17 17 17 -', ell='11 11 11 11 11 11 11 15 15 15 15 -',
                 seal='10 11.5 14 12 14 15 15 20 20 20 25 31'),
    'bswd': dict(L='24 24 24 24 24 25 25 25 42 48', H='40 43 43 41 43 46 48 50 58 68', h='22 25 25 23 25 26 28 30 30 35',
                 H1='32 35 35 33 35 36 38 40 45 25', a='34 34 34 34 34 46 46 46 50 60', b='10 10 10 10 10 12 12 12 15 19',
                 c='6 6 6 6 6 7 7 7 10 10', r='12 12 12 12 12 15.5 15.5 15.5 18 25', t='10 10 10 10 10 10 10 10 10 10',
                 seal='14 12 14 15 15 20 20 20 25 31'),
}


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


def built(code):
    """The recipe followed by calculation: the parameters and the active solids and threads of the code's configuration row."""
    reply = READER.parse(code)[0]
    values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
    row = next(c['params'] for c in RECIPE if c['command'] == 'config.row' and c['params']['name'] == reply['configuration'])
    values.update({k.removeprefix('param:'): v for k, v in row['values'].items() if k.startswith('param:')})
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    numbers = {k: float(v) for k, v in values.items() if k not in ('part_type', 'size_no')}
    at = lambda v: float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)
    solids, threads, owner = {}, {}, {}
    for command in RECIPE:
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind in ('solid.box', 'solid.cylinder'):
            body = p.get('body_name') or p['targets'][0]
            item = {'kind': kind[6:], 'body': body, 'cut': p.get('operation') == 'cut'}
            if kind == 'solid.box':
                item['low'] = [at(v) for v in p['corner']]
                item['high'] = [a + at(p[k]) for a, k in zip(item['low'], ('length', 'width', 'height'))]
            else:
                item.update(radius=at(p['diameter']) / 2, base=[at(v) for v in p['base']], axis='XYZ'.index(p['axis']), height=at(p['height']))
            solids[p['name']] = item
        elif kind == 'solid.thread':
            threads[p['name']] = [p['designation'], p['faces'][0]['body'], p['length']]
    return numbers, solids, threads


def circle(center, axis, r):
    a, b = [i for i in range(3) if i != axis]

    def point(t):
        p = list(center)
        p[a] += r * math.cos(t)
        p[b] += r * math.sin(t)
        return p
    return {'start': point(0), 'mid': point(1), 'end': point(2)}


def box_edges(low, high):
    out = []
    for axis in range(3):
        a, b = [i for i in range(3) if i != axis]
        for u in (low[a], high[a]):
            for v in (low[b], high[b]):
                start = [0, 0, 0]
                start[axis], start[a], start[b] = low[axis], u, v
                end = list(start)
                end[axis] = high[axis]
                out.append({'start': start, 'mid': [(x + y) / 2 for x, y in zip(start, end)], 'end': end})
    return out


def span(item, i):
    if item['kind'] == 'box':
        return item['low'][i], item['high'][i]
    if i == item['axis']:
        return item['base'][i], item['base'][i] + item['height']
    return item['base'][i] - item['radius'], item['base'][i] + item['radius']


def measured(numbers, solids, threads):
    """inspect.measure, model.faces, model.edges and model.threads of the shape the recipe describes."""
    bodies, faces, edges = {}, {}, {}
    ears, bottom = numbers['H1'] - numbers['h'], -numbers['h']
    for name, s in solids.items():
        body = s['body']
        if not s['cut']:
            low, high = [span(s, i)[0] for i in range(3)], [span(s, i)[1] for i in range(3)]
            box = bodies.setdefault(body, [low, high])
            box[0] = [min(a, b) for a, b in zip(box[0], low)]
            box[1] = [max(a, b) for a, b in zip(box[1], high)]
        if s['kind'] == 'box':
            edges.setdefault(body, []).extend(box_edges(s['low'], s['high']) if not s['cut'] else [])
            if s['cut'] and body == 'Housing':                     # the floor of the dowel slot
                top = [s['low'][0], s['low'][1], s['high'][2]], [s['high'][0], s['high'][1], s['high'][2]]
                edges[body].extend(box_edges(*top))
            if s['cut'] and body == 'Nut':                         # a flat takes the whole side of the nut
                box = bodies[body]
                if s['low'][2] > 0:
                    box[1][2] = min(box[1][2], s['low'][2])
                else:
                    box[0][2] = max(box[0][2], s['high'][2])
            continue
        axis = s['axis']
        low, high = span(s, axis)
        if axis == 2:
            low, high = max(low, bottom), min(high, ears)
            same = [o for o in solids.values() if o['kind'] == 'cylinder' and o['axis'] == 2 and o['base'][:2] == s['base'][:2]
                    and o['radius'] > s['radius']]
            if same:
                high = min(high, same[0]['base'][2])
        origin = list(s['base'])
        origin[axis] = low
        faces.setdefault(body, []).append({'cylinder': {'radius': s['radius'], 'origin': origin,
                                                        'axis': [1.0 if k == axis else 0.0 for k in range(3)]}})
        for end in (low, high):
            center = list(s['base'])
            center[axis] = end
            edges.setdefault(body, []).append(circle(center, axis, s['radius']))
    found = []
    for name, (designation, body, length) in threads.items():
        if body == 'Nut':
            end = span(solids[name.removesuffix('Thread')], 0)[1]
            found.append({'designation': designation, 'axis_point': [end, 0, 0], 'axis': [-1, 0, 0], 'start': 0, 'end': length})
        else:
            drill = solids[name[:-1] + 'Drill' + name[-1]]
            found.append({'designation': designation, 'axis_point': [drill['base'][0], drill['base'][1], bottom], 'axis': [0, 0, 1],
                          'start': 0, 'end': length})
    listed = [{'name': n, 'closed': True, 'bbox': {'min': b[0], 'max': b[1]}} for n, b in bodies.items()]
    return {'bodies': listed}, faces, edges, found


def failed(code, change=None, after=None):
    numbers, solids, threads = built(code)
    if change:
        change(numbers, solids, threads)
    model = measured(numbers, solids, threads)
    if after:
        after(*model)
    return {r[1] for r in checker.evaluate(GEN.parse(code), *model).rows if not r[0]}


def offered():
    return [t + no for t in TYPES for no in LISTED[cat.TYPES[t]['series']].split()]


class Printed(unittest.TestCase):
    def test_listed_numbers(self):
        self.assertEqual({s: ' '.join(rows) for s, rows in cat.TABLES.items()}, LISTED)
        self.assertEqual(tuple(cat.TYPES), TYPES)

    def test_columns_typed_a_second_time(self):
        for series, columns in COLUMNS.items():
            for letter, text in columns.items():
                got = [row[letter] or '-' for row in cat.TABLES[series].values()]
                self.assertEqual(got, text.split(), f'{series} {letter}')

    def test_the_letters_of_bsq_differ(self):
        bsq, bsv = GEN.parse('BSQ10'), GEN.parse('BSV10')
        self.assertEqual((bsq.face, bsq.reach, bsq.boss), (6, 29.5, 0))
        self.assertEqual((bsv.face, bsv.reach, bsv.boss), (6, 29.5, 6))

    def test_every_drawing_row_has_a_page_and_a_status(self):
        with (GEN.dir / 'data' / 'drawing.csv').open(newline='') as stream:
            for row in csv.DictReader(stream):
                self.assertTrue(row['source'] and row['page'] and row.get('status') == 'published', row['key'])

    def test_drawing_values(self):
        self.assertEqual(cat.DRAWING, {'dowel_d': 6, 'dowel_depth': 6, 'slot_length': 7, 'rows_20': 22, 'rows_25': 30, 'screw_head': 2})


class Shape(unittest.TestCase):
    def test_every_offered_code_passes_its_check(self):
        for code in offered():
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_bswg25_followed_by_hand(self):
        numbers, solids, threads = built('BSWG25')
        self.assertEqual((solids['Housing']['low'], solids['Housing']['high']), ([0, -52.5, -35], [48, 52.5, -10]))
        self.assertEqual((solids['Raised']['low'], solids['Raised']['high']), ([0, -33, -10], [48, 33, 33]))
        holes = sorted((s['base'][0], s['base'][1], s['radius']) for n, s in solids.items() if n.startswith('Quad'))
        self.assertEqual(holes, [(x, y, 5.5) for x in (9, 39) for y in (-42.5, 42.5)])
        self.assertFalse([n for n in solids if n.startswith('Pair') or 'Cbore' in n])
        self.assertEqual(solids['DowelRound']['base'][:2], [24, 30])
        self.assertEqual(solids['SlotEndA']['base'][:2], [24, -30.5])
        self.assertEqual([t[0] for t in threads.values()], ['M25x1.5'])
        self.assertEqual(measured(numbers, solids, threads)[0]['bodies'][-1]['bbox']['max'][0], 73)

    def test_bsq8_followed_by_hand(self):
        numbers, solids, threads = built('BSQM8')
        taps = sorted((s['base'][0], s['base'][1], s['base'][2] + s['height']) for n, s in solids.items() if n.startswith('Tap'))
        self.assertEqual(taps, [(x, y, -11) for x in (4.5, 18.5) for y in (-11.5, 11.5)])
        self.assertEqual(sorted((t[0], t[2]) for t in threads.values()), [('M5', 6)] * 4 + [('M8x1', 6.5)])
        self.assertNotIn('Raised', solids)
        self.assertNotIn('Damper', solids)

    def test_walls_stay_around_the_holes(self):
        for code in offered():
            p = GEN.parse(code)
            numbers, solids, _ = built(code)
            seat = solids['BearingSeat']['radius']
            self.assertLess(seat, min(p.h, p.H - p.h, p.B1 / 2), code)
            for name, s in solids.items():
                if s['body'] != 'Housing' or s['kind'] != 'cylinder' or s['axis'] != 2:
                    continue
                x, y, r = s['base'][0], s['base'][1], s['radius']
                top = min(s['base'][2] + s['height'], p.H1 - p.h)
                self.assertTrue(r < x < p.L - r, (code, name))
                self.assertGreater(p.B / 2 - abs(y), r, (code, name))
                if abs(y) - r < seat and top > -seat:
                    self.assertGreater(math.hypot(abs(y) - r, top), seat, (code, name))
                if p.H1 < p.H and name.startswith(('Pair', 'Quad')):
                    self.assertGreater(abs(y) - r, p.B1 / 2, (code, name))
            if p.Y:
                mounts = [s for n, s in solids.items() if n.startswith(('Pair', 'Quad'))]
                for n, d in solids.items():
                    if n.startswith(('Dowel', 'SlotEnd')):
                        for m in mounts:
                            if m['base'][2] < d['base'][2] + d['height']:       # the counterbores sit higher than the dowels
                                self.assertGreater(math.dist(d['base'][:2], m['base'][:2]), d['radius'] + m['radius'], (code, n))

    def test_a_wrong_letter_fails_by_its_name(self):
        def edit(name, value):
            def change(numbers, solids, threads):
                item = solids[name]
                value(item)
            return change

        def move(key, index, by):
            return lambda item: item[key].__setitem__(index, item[key][index] + by)
        self.assertIn('L housing along the axis', failed('BSV10', edit('Housing', move('high', 0, 1))))
        self.assertIn('B1 width of the top face', failed('BSA10', edit('Raised', move('high', 1, 1))))
        self.assertIn('H height', failed('BSA10', edit('Raised', move('high', 2, 1))))
        self.assertIn('H1 height of the full-width part, +Y side', failed('BSWG10', edit('Housing', move('high', 2, 1))))
        self.assertIn('bearing face from the screw-side face', failed('BSQ15', edit('Bearing', move('base', 0, 1))))
        self.assertIn('L1 cover beyond the housing', failed('BSV20', edit('CoverFlange', move('high', 0, -4))))
        self.assertIn('oil seal shaft diameter', failed('BSWG10S', edit('SealBore', lambda i: i.update(radius=7))))
        self.assertIn('mounting hole x 10, y +37.5: d2 counterbore ell deep from the top',
                      failed('BSWG20', edit('QuadFirstCboreA', move('base', 2, 1))))
        self.assertIn('mounting hole x 12, y +26: d1 through', failed('BSV10', edit('PairA', move('base', 1, 1))))
        self.assertIn('damper c below the axis', failed('BSWD15', edit('Damper', move('high', 2, -1))))
        self.assertIn('damper r about the axis', failed('BSWD15', edit('DamperRelief', lambda i: i.update(radius=14))))
        self.assertIn('T nut across the flats', failed('BSQ8', edit([n for n in built('BSQ8')[1] if n.endswith('FlatUpper')][0],
                                                                  move('low', 2, .5))))

    def test_a_screw_head_seam_is_not_the_cover(self):
        """A screw head's cylinder has a straight seam 2 mm out of the cover; L1 ends at the cover, not there."""
        def seam(x):
            def add(measurement, faces, edges, threads):
                edges['Cover'].append({'start': [x, 16, 13], 'mid': [x + 1, 16, 13], 'end': [x + 2, 16, 13]})
            return add
        part = GEN.parse('BSA10')
        self.assertNotIn('L1 cover beyond the housing', failed('BSA10', after=seam(part.L + part.boss)))

        def longer(numbers, solids, threads):                    # a cover 2 mm too long still fails
            solids['CoverFlange']['high'][0] += 2
        self.assertIn('L1 cover beyond the housing', failed('BSA10', longer, seam(part.L + part.boss + 2)))

    def test_bsq_letters_swapped_fail(self):
        def swapped(numbers, solids, threads):
            solids['Bearing']['base'][0] = 29.5
        self.assertIn('bearing face from the screw-side face', failed('BSQ10', swapped))

    def test_wrong_threads_fail(self):
        def other(numbers, solids, threads):
            next(t for n, t in threads.items() if n.startswith('Tap'))[0] = 'M5'

        def short(numbers, solids, threads):
            next(t for n, t in threads.items() if n.startswith('Tap'))[2] = 6

        def gone(numbers, solids, threads):
            del threads[next(n for n in threads if n.startswith('Nut'))]
        self.assertTrue(any(n.endswith(': thread') for n in failed('BSQ15', other)))
        self.assertTrue(any(n.endswith(': thread ell deep') for n in failed('BSQ15', short)))
        self.assertLessEqual({'nut thread', 'threads in the part'}, failed('BSQ15', gone))

    def test_a_mirror_image_fails(self):
        def mirror(axis):
            def after(measurement, faces, edges, threads):
                for body in measurement['bodies']:
                    box = body['bbox']
                    box['min'][axis], box['max'][axis] = -box['max'][axis], -box['min'][axis]
                for listed in faces.values():
                    for face in listed:
                        face['cylinder']['origin'][axis] *= -1
                for listed in edges.values():
                    for edge in listed:
                        for key in ('start', 'mid', 'end'):
                            edge[key] = [-v if i == axis else v for i, v in enumerate(edge[key])]
                for thread in threads:
                    thread['axis_point'] = [-v if i == axis else v for i, v in enumerate(thread['axis_point'])]
                    thread['axis'] = [-v if i == axis else v for i, v in enumerate(thread['axis'])]
            return after
        for code in ('BSQ8', 'BSV10', 'BSA12', 'BSWG25', 'BSWD15'):
            self.assertIn('screw-side housing face at x = 0', failed(code, after=mirror(0)), code)
        for code in ('BSQ8', 'BSA12', 'BSWG25', 'BSWD15'):
            self.assertIn('h axis above the mounting face', failed(code, after=mirror(2)), code)
        # BSV's outline is the same upside down (H is twice h): its counterbores tell the sides apart.
        self.assertIn('mounting hole x 12, y +26: d2 counterbore ell deep from the top', failed('BSV10', after=mirror(2)))
        # Across the width only BSWG has two sides: the slot and the round dowel hole.
        self.assertIn('round dowel hole on the right seen from the nut end (+Y), diameter and depth', failed('BSWG10', after=mirror(1)))
        for code in ('BSQ8', 'BSV10', 'BSA12', 'BSWD15'):
            self.assertEqual(failed(code, after=mirror(1)), set(), code)


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_type_and_number(self):
        numbers = sorted({n for text in LISTED.values() for n in text.split()} | {'7', '9S', '11', '16', '30', '1530'})
        for typ in TYPES:
            listed = LISTED[cat.TYPES[typ]['series']].split()
            for no in numbers:
                got = self.same(typ + no)
                self.assertEqual(got[0] == typ + no, no in listed, typ + no)

    def test_codes_txt_builds_every_code_and_refuses_as_written(self):
        self.assertEqual(sorted(l.code for l in GEN.codes() if l.valid), sorted(offered()))
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreaterEqual(len(lines), 8)
        for text in lines:
            code, message = text[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_near_codes(self):
        for code, meant in (('BSV8', 'BSV8S'), ('BSQ8S', 'BSQ8'), ('BSQM08', 'BSQM8'), ('BSWD10X', None), ('BSA010', 'BSA10')):
            message = self.same(code)[1]
            if meant:
                self.assertEqual(message, f'{code}: did you mean {meant}?')

    def test_one_separator_between_the_parts(self):
        for code in ('bsqm8', 'BSQM-8', 'BSQM 8'):
            self.assertEqual(self.same(code), ('BSQM8', None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(796)
        for _ in range(900):
            code = (rng.choice([*TYPES, 'bsv', 'bswg', 'BSW', 'BSX']) + rng.choice(['', '', '-', ' ', '--'])
                    + rng.choice(['6', '8', '8S', '10', '10S', '1022', '1528', '25', '08', '100', '12345', 'S'])
                    + rng.choice(['', '', 'S', '-S', 'M', ' 10']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-SMGN0.W ') + code[at:]]).strip()
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('support-unit').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), [[str(v) for v in row] for row in rows], name)

    def test_recipe_is_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        names = [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add']
        self.assertNotIn('g', names)
        self.assertLessEqual(len(names), 64)

    def test_reader_within_the_rhai_limits(self):
        self.assertEqual(rhai_static.check((PKG / 'generator.rhai').read_text()), [])

    def test_each_thread_length_has_its_own_feature(self):
        for command in RECIPE:
            if command['command'] == 'solid.thread':
                self.assertIsInstance(command['params']['length'], (int, float))

    def test_a_design_reads_back_as_its_code(self):
        for code in ('BSQM8', 'BSWD1528'):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['size_no'], code)


if __name__ == '__main__':
    unittest.main()
