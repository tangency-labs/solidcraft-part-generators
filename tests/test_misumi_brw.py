"""MISUMI round support units: the printed values, the check on the recipe's own shape, the two code readers."""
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
from tests import rhai_reader, thread_picks

ID = 'misumi.brw.support-unit'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/support-unit'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['support-unit']
RECIPE = json.loads((PKG / 'support-unit.recipe.json').read_text())['commands']

# 2019 US pp.808, 809 and 802, typed from the pages a second time, one line for each letter.
LISTED = {'brw': '6 8S 8 10S 10 12 15S 15 20', 'cbur': '6 10 12 15 20', 'bur': '6 10 12 15 20 25'}
COLUMNS = {
    'brw': dict(d='6 8 8 10 10 12 15 15 20', L='20 23 23 27 27 27 32 32 52', H='7 9 9 10 10 10 15 15 22', F='13 14 14 17 17 17 17 17 30',
                E='22 26 26 29.5 29.5 29.5 36 36 50', D='22 28 28 34 34 36 57 57 50', A='35 43 43 52 52 54 63 63 85',
                PCD='28 35 35 42 42 44 50 50 70', B='28 35 35 42 42 44 52 52 68', L1='5.5 7 7 7.5 7.5 7.5 10 10 8',
                T1='3.5 4 4 5 5 5 6 6 10', d1='2.9 3.4 3.4 4.5 4.5 4.5 5.5 5.5 6.6', d2='5.5 6.5 6.5 8 8 8 9.5 9.5 11',
                ell='3.5 4 4 4 4 4 6 6 10', T='12 14 14 16 16 19 22 22 30', seal='9.5 10 11.5 12 14 15 19.5 20 25'),
    'cbur': dict(d='6 8 10 15 20', L='10 12 15 17 20', H='6 7 7 9 11', F='4 5 8 8 9', D='22 28 34 40 57', A='36 43 52 63 85',
                 PCD='28 35 42 50 70', B='28 35 42 52 68', V='17 22 26 32 47', d1='3.4 3.4 4.5 5.5 6.6', d2='6.5 6.5 8 9.5 11',
                 ell='4 4 4 5.5 6.5'),
    'bur': dict(d='6 8 10 15 20 25', L='10 12 15 17 20 24', H='6 7 7 9 11 14', F='4 5 8 8 9 10', D='22 28 34 40 57 63',
                A='36 43 52 63 85 98', PCD='28 35 42 50 70 80', B='28 35 42 52 68 79', V='17 22 26 32 47 52',
                d1='3.4 3.4 4.5 5.5 6.6 9', d2='6.5 6.5 8 9.5 11 14', ell='4 4 4 5.5 6.5 8.5'),
}
THREADS = {'6': 'M6x0.75', '8S': 'M8x1', '8': 'M8x1', '10S': 'M10x1', '10': 'M10x1', '12': 'M12x1', '15S': 'M15x1', '15': 'M15x1',
           '20': 'M20x1'}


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
    solids, threads = {}, {}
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
                item.update(radius=at(p['diameter']) / 2, base=[at(v) for v in p['base']], height=at(p['height']))
            solids[p['name']] = item
        elif kind == 'solid.thread':
            threads[p['name']] = [p['designation'], p['length']]
    return numbers, solids, threads


def span(item, i):
    if item['kind'] == 'box':
        return item['low'][i], item['high'][i]
    if i == 0:
        return item['base'][0], item['base'][0] + item['height']
    return item['base'][i] - item['radius'], item['base'][i] + item['radius']


def circle(x, y, z, r):
    point = lambda t: [x, y + r * math.cos(t), z + r * math.sin(t)]
    return {'start': point(0), 'mid': point(1), 'end': point(2)}


def measured(numbers, solids, threads):
    """inspect.measure, model.faces, model.edges and model.threads of the shape the recipe describes. All its cylinders lie along X."""
    bodies, faces, edges = {}, {}, {}
    for s in solids.values():
        if not s['cut']:
            box = bodies.setdefault(s['body'], [[math.inf] * 3, [-math.inf] * 3])
            box[0] = [min(a, span(s, i)[0]) for i, a in enumerate(box[0])]
            box[1] = [max(a, span(s, i)[1]) for i, a in enumerate(box[1])]
    for name, s in solids.items():
        body = s['body']
        if s['cut'] and s['kind'] == 'box':                        # a trim or a nut flat takes one whole side
            if name.endswith(('Right', 'Top')):
                i = 1 if name.endswith('Right') else 2
                bodies[body][1][i] = min(bodies[body][1][i], s['low'][i])
            else:
                i = 1 if name.endswith('Left') else 2
                bodies[body][0][i] = max(bodies[body][0][i], s['high'][i])
        if s['kind'] == 'box':
            continue
        low, high = span(s, 0)
        y, z = s['base'][1:]
        if s['cut']:                                               # only where there is material, and not where a wider hole is
            around = [o for o in solids.values() if not o['cut'] and o['body'] == body
                      and math.hypot(y - o['base'][1], z) + 1e-9 < o['radius']]
            low, high = max(low, min(span(o, 0)[0] for o in around)), min(high, max(span(o, 0)[1] for o in around))
            for o in solids.values():
                if o is not s and o['cut'] and o['kind'] == 'cylinder' and o['body'] == body and o['base'][1:] == [y, z] \
                        and o['radius'] > s['radius']:
                    a, b = span(o, 0)
                    if a <= low < b:
                        low = b
                    if a < high <= b:
                        high = a
        faces.setdefault(body, []).append({'cylinder': {'radius': s['radius'], 'origin': [low, y, z], 'axis': [1.0, 0.0, 0.0]}})
        edges.setdefault(body, []).extend([circle(low, y, z, s['radius']), circle(high, y, z, s['radius'])])
        if s['cut']:                                               # a wider cut inside a bore leaves a rim at each of its walls
            for o in solids.values():
                if o['cut'] and o['kind'] == 'cylinder' and o['body'] == body and o['base'][1:] == [y, z] and o['radius'] > s['radius']:
                    edges[body].extend(circle(x, y, z, s['radius']) for x in span(o, 0) if low < x < high)
    found = [{'designation': d, 'axis_point': [span(solids[n.removesuffix('Thread')], 0)[1], 0, 0], 'axis': [-1, 0, 0], 'start': 0,
              'end': length} for n, (d, length) in threads.items()]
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
    fixed = ['C-BRW' + n for n in LISTED['brw'].split() if n not in ('15', '15S', '20')]
    return (fixed + [c + '-SET' for c in fixed] + ['C-BUR' + n for n in LISTED['cbur'].split()]
            + [t + n for t in ('BUR', 'BURM', 'BURR') for n in LISTED['bur'].split()]
            + [t + n for t in ('BTR', 'BTRM') for n in LISTED['bur'].split() if n != '25'])


class Printed(unittest.TestCase):
    def test_listed_numbers(self):
        self.assertEqual({s: ' '.join(rows) for s, rows in cat.TABLES.items()}, dict(LISTED, btr='6 10 12 15 20'))

    def test_columns_typed_a_second_time(self):
        for series, columns in COLUMNS.items():
            for letter, text in columns.items():
                got = [float(row[letter]) for row in cat.TABLES[series].values()]
                self.assertEqual(got, [float(v) for v in text.split()], f'{series} {letter}')
        for no, row in cat.TABLES['brw'].items():
            self.assertEqual(cat.thread(row['M']), THREADS[no], no)
            # p.808 itself: T1 and E together reach the nut end, as L and L1 do; F and H make L.
            u = cat.fixed_row(no)
            self.assertEqual((u.T1 + u.E, u.F + u.H), (u.L + u.L1, u.L), no)

    def test_the_inside_ring_of_p802(self):
        self.assertEqual([row['C'] for row in cat.TABLES['bur'].values()], ['3', '3', '3', '4', '4.5', '4.5'])
        # Scaled from the drawing (width, depth), not from C alone.
        units = [GEN.parse('BTR' + n).support for n in cat.TABLES['btr']]
        self.assertEqual([(u.groove_width, u.groove_depth) for u in units], [(1.3, .9), (1.4, 1.2), (1.4, 1.5), (1.9, 2.0), (2.1, 2.9)])

    def test_the_sets_of_p809(self):
        self.assertEqual(cat.SETS, {'6': '6', '8S': '6', '8': '6', '10S': '10', '10': '10', '12': '12', '15': '15', '15S': '15', '20': '20'})


class Shape(unittest.TestCase):
    def test_every_offered_code_passes_its_check(self):
        for code in offered():
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_c_brw10_followed_by_hand(self):
        numbers, solids, threads = built('C-BRW10')
        self.assertEqual((solids['Pilot']['base'], solids['Pilot']['height'], solids['Pilot']['radius']), ([0, 0, 0], 17, 17))
        self.assertEqual((solids['Flange']['base'][0], solids['Flange']['height'], solids['Flange']['radius']), (17, 5, 26))
        self.assertEqual((solids['CoverPlate']['base'][0], solids['CoverPlate']['height']), (22, 5))
        bores = [solids[n] for n in solids if n.startswith('PlateCounterbore')]
        self.assertEqual({(s['base'][0], s['radius']) for s in bores}, {(23, 4)})
        self.assertEqual({(round(s['base'][1], 3), round(s['base'][2], 3)) for s in bores},
                         {(y, z) for y in (-14.849, 14.849) for z in (-14.849, 14.849)})
        self.assertEqual(list(threads.values()), [['M10x1', 7.4]])
        box = {b['name']: b['bbox'] for b in measured(numbers, solids, threads)[0]['bodies']}
        self.assertEqual((box['Housing']['min'], box['Nut']['max'][0]), ([0, -21, -21], 34.5))

    def test_small_units_have_no_cover_plate(self):
        _, solids, _ = built('C-BRW8')
        self.assertNotIn('CoverPlate', solids)
        self.assertEqual(sum(n.startswith('Counterbore') for n in solids), 4)

    def test_bur25_and_a_set_followed_by_hand(self):
        _, solids, threads = built('BUR25')
        self.assertEqual((solids['SupportPilot']['radius'], solids['SupportPilot']['height'], solids['SupportFlange']['height']),
                         (31.5, 10, 14))
        self.assertEqual({(s['base'][0], s['radius']) for n, s in solids.items() if n.startswith('SupportCounterbore')}, {(15.5, 7)})
        self.assertEqual((solids['SupportBore']['radius'], solids['SupportBearingBore']['radius'], threads), (26, 12.5, {}))
        self.assertNotIn('Pilot', solids)
        numbers, solids, threads = built('C-BRW8-SET')
        self.assertEqual((solids['SupportPilot']['base'], solids['SupportPilot']['radius']), ([0, 41.5, 0], 11))
        self.assertEqual(solids['SupportBearingBore']['radius'], 3)

    def test_btr20_followed_by_hand(self):
        _, solids, _ = built('BTR20')
        groove = solids['SupportRingGroove']
        self.assertEqual((groove['base'][0], groove['height'], round(groove['radius'], 3)), (15.5, 2.1, 26.4))
        self.assertEqual(solids['SupportBearing']['base'][0] + solids['SupportBearing']['height'], 15.5)
        self.assertNotIn('SupportRingGroove', built('BUR20')[1])

    def test_a_groove_the_page_does_not_list_fails(self):
        self.assertNotIn('SupportRingGroove', built('BUR20')[1])

        def extra(numbers, solids, threads):
            body = next(s for s in solids.values() if s['cut'] and s['body'] == 'Support housing'
                        and s['kind'] == 'cylinder' and abs(s['radius'] - numbers['V'] / 2) < 1e-9)
            solids['Extra'] = dict(body, radius=body['radius'] + 1, base=[numbers['L'] / 2, *body['base'][1:]], height=1.5)
        self.assertEqual(failed('BUR20', extra), {'groove walls in the V bore'})

        def one_wall(numbers, solids, threads):
            solids['SupportRingGroove']['height'] = numbers['L']                   # open at the far face: no second wall
        self.assertIn('groove walls in the V bore', failed('BTR10', one_wall))

    def test_the_groove_of_the_inside_ring(self):
        def moved(numbers, solids, threads):
            solids['SupportRingGroove']['base'][0] = numbers['C']                  # measured from the pilot end instead
        self.assertIn('C, face at L to the deeper wall of the ring groove', failed('BTR10', moved))

        def gone(numbers, solids, threads):
            del solids['SupportRingGroove']
        self.assertIn('C, face at L to the deeper wall of the ring groove', failed('BTRM15', gone))

        for code in ('BTR6', 'BTR20'):
            part = GEN.parse(code).support
            n = built(code)[0]
            self.assertLess(part.V + 2 * part.groove_depth, part.D, code)
            self.assertLess(part.V / 2 + part.groove_depth, n['sPCD'] / 2 - n['sd2'] / 2, code)
            self.assertGreaterEqual(n['sbx'], 0, code)

    def test_walls_stay_around_the_holes_and_parts_stay_apart(self):
        for code in offered():
            part = GEN.parse(code)
            numbers, solids, _ = built(code)
            n = numbers
            if part.fixed:
                q = n['PCD'] / 2
                self.assertLess(n['seal'], n['Db'], code)
                self.assertLess(n['Db'], n['Dp'], code)
                self.assertLess(n['Dc'], n['cb'], code)
                self.assertLess(n['cb'], n['Db'], code)
                self.assertGreater(q - n['d2'] / 2, n['Db'] / 2, code)
                self.assertLess(n['T1'] + n['bw'], n['ns'], code)
                self.assertLess(n['T1'] + n['bw'], n['L'], code)
                self.assertGreater(n['B'] / 2 - q / math.sqrt(2), n['d2'] / 2, code)
                self.assertLessEqual(n['ell'], n['H'] - (n['Hh'] if n['Hh'] < n['H'] else 0), code)
            if part.support:
                self.assertLess(n['sd'], n['V'], code)
                self.assertLess(n['V'], n['sDp'], code)
                self.assertGreater(n['sPCD'] / 2 - n['sd2'] / 2, n['V'] / 2, code)
                self.assertGreater(n['sB'] / 2 - n['sPCD'] / 2 / math.sqrt(2), n['sd2'] / 2, code)
                self.assertLess(n['sell'], n['sL'] - n['sF'], code)

    def test_a_wrong_letter_fails_by_its_name(self):
        def edit(name, value):
            return lambda numbers, solids, threads: value(solids[name])

        def move(key, index, by):
            return lambda item: item[key].__setitem__(index, item[key][index] + by)

        def longer(by):
            return lambda item: item.update(height=item['height'] + by)
        self.assertIn('L, pilot end to the far face of the flange', failed('C-BRW8', edit('Flange', longer(1))) | failed(
            'C-BRW8', edit('Cover', longer(1))))
        self.assertIn('D pilot from x = 0 to F', failed('C-BRW10', edit('Pilot', lambda i: i.update(radius=18))))
        self.assertIn('F, mounting face of the flange', failed('C-BRW10', edit('Flange', move('base', 0, 1))))
        self.assertIn('B width', failed('C-BRW10', edit('FlangeTrimRight', move('low', 1, 1))))
        self.assertIn('T1, pilot end to the bearing face', failed('C-BRW12', edit('Bearing', move('base', 0, 1))))
        self.assertIn('oil seal shaft diameter', failed('C-BRW8S', edit('SealBore', lambda i: i.update(radius=5.75))))
        self.assertIn('T nut across the flats, z', failed('C-BRW12', edit('Nut4FlatTop', move('low', 2, .5))))
        self.assertIn('L1, far face of the flange to the nut end', failed('C-BRW12', edit('Nut4', longer(1))))
        self.assertIn('hole at y +, z +: d2 counterbore ell deep in the face at L',
                      failed('C-BRW12', edit('PlateCounterboreA', move('base', 0, 1))))
        self.assertIn('hole at y -, z +: d1 on the P.C.D. diagonal, from the mounting face to the counterbore',
                      failed('C-BRW6', edit('ThroughB', move('base', 1, 1))))
        self.assertIn('V bore through the whole length', failed('C-BUR12', edit('SupportBore', lambda i: i.update(radius=14))))
        self.assertIn('d bore of the bearing', failed('BUR15', edit('SupportBearingBore', lambda i: i.update(radius=8))))
        self.assertIn('support unit: D pilot from x = 0 to F',
                      failed('C-BRW10-SET', edit('SupportPilot', lambda i: i.update(radius=18))))

    def test_swapped_letters_fail(self):
        def f_and_h(numbers, solids, threads):
            solids['SupportPilot']['height'] = numbers['sL'] - numbers['sF']
            solids['SupportFlange']['base'][0] = numbers['sL'] - numbers['sF']
            solids['SupportFlange']['height'] = numbers['sF']
        self.assertIn('F, mounting face of the flange', failed('BUR25', f_and_h))

        def fixed_and_support(numbers, solids, threads):
            solids['SupportPilot']['radius'] = 17          # D of C-BRW10 on the unit beside it, whose D is 28
        self.assertIn('support unit: D pilot from x = 0 to F', failed('C-BRW10-SET', fixed_and_support))

    def test_wrong_threads_fail(self):
        def other(numbers, solids, threads):
            next(iter(threads.values()))[0] = 'M10x1'

        def gone(numbers, solids, threads):
            threads.clear()
        self.assertIn('nut thread', failed('C-BRW12', other))
        self.assertLessEqual({'nut thread', 'threads in the part'}, failed('C-BRW12', gone))

    def test_a_mirror_image_fails(self):
        def mirror(measurement, faces, edges, threads):
            for body in measurement['bodies']:
                box = body['bbox']
                box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
            for listed in faces.values():
                for face in listed:
                    face['cylinder']['origin'][0] *= -1
            for listed in edges.values():
                for edge in listed:
                    for key in ('start', 'mid', 'end'):
                        edge[key] = [-edge[key][0], *edge[key][1:]]
            for thread in threads:
                thread['axis_point'][0] *= -1
                thread['axis'][0] *= -1
        for code in ('C-BRW6', 'C-BRW10', 'C-BUR12', 'BUR25'):
            self.assertIn('pilot end at x = 0', failed(code, after=mirror), code)

    def test_counterbores_on_the_pilot_side_fail(self):
        def turned(numbers, solids, threads):
            for name, s in solids.items():
                if name.startswith('SupportCounterbore'):
                    s['base'][0], s['height'] = numbers['sF'] - 1, numbers['sell'] + 1
        self.assertIn('hole at y +, z +: d2 counterbore ell deep in the face at L', failed('C-BUR20', turned))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_type_and_number(self):
        numbers = sorted({n for text in LISTED.values() for n in text.split()} | {'7', '9S', '11', '16', '30', '100', '06'})
        for typ in ('C-BRW', 'C-BUR', 'BUR', 'BURM', 'BURR', 'BTR', 'BTRM', 'CBRW', 'CBUR'):
            for no in numbers:
                for code in (typ + no, typ + no + '-SET', typ + no + 'SET'):
                    got = self.same(code)
                    self.assertEqual(got[0] == code, code in offered(), code)

    def test_codes_txt_builds_every_code_and_refuses_as_written(self):
        self.assertEqual(sorted(l.code for l in GEN.codes() if l.valid), sorted(offered()))
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreaterEqual(len(lines), 12)
        for text in lines:
            code, message = text[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_the_rows_left_out(self):
        for code in ('C-BRW15', 'C-BRW15S', 'C-BRW15-SET', 'C-BRW15S-SET', 'C-BRW20', 'C-BRW20-SET'):
            self.assertIn('not made here', self.same(code)[1])
            self.assertIn('ask MISUMI', self.same(code)[1])
        self.assertIn('C-BUR20 (p.809) and BRW20 (p.800) print 57', self.same('C-BRW20')[1])
        self.assertEqual(self.same('C-BRW015')[1], 'C-BRW015: No. 015 is not listed for C-BRW; listed: 6, 8S, 8, 10S, 10, 12, 15S, 15, '
                         '20 (2019 US catalog p.808)')

    def test_one_separator_between_the_parts(self):
        for code in ('c-brw10', 'C-BRW-10', 'C-BRW 10'):
            self.assertEqual(self.same(code), ('C-BRW10', None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(808)
        for _ in range(900):
            code = (rng.choice(['C-BRW', 'C-BUR', 'BUR', 'BURM', 'c-brw', 'BRW', 'C-BURM', 'CBRW'])
                    + rng.choice(['', '', '-', ' ', '--'])
                    + rng.choice(['6', '8', '8S', '10', '10S', '12', '15', '20', '25', '08', '100', '1234', 'S'])
                    + rng.choice(['', '', '-SET', ' SET', 'SET', '-S', 'M', ' 10']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-SET0.W ') + code[at:]]).strip()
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

    def test_a_design_reads_back_as_its_code(self):
        for code in ('C-BRW12-SET', 'BURM20'):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['size_no'], code)


class ThreadPicks(unittest.TestCase):
    def test_threads_are_picked_on_a_nut_that_is_alone_under_its_name(self):
        # A second new body "Nut" is named "Nut (2)": later cuts and the thread then miss it.
        self.assertEqual(thread_picks.check_picks(self, RECIPE, 'support-unit'), 4)
        off, names = set(), {}
        for command in RECIPE[:next(i for i, c in enumerate(RECIPE) if c['command'] == 'config.configure')]:
            p = command['params']
            if command['command'] == 'timeline.suppress':
                (off.add if p['suppressed'] else off.discard)(p['feature'])
            elif p.get('operation') == 'new' and p.get('body_name'):
                self.assertFalse(set(names.get(p['body_name'], ())) - off, p['name'])
                names.setdefault(p['body_name'], []).append(p['name'])

if __name__ == '__main__':
    unittest.main()
