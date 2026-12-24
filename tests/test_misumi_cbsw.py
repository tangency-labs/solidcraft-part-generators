"""MISUMI square support units, standard (C-BSW, C-BSW-SET, C-BUN): the printed values, the check on the recipe's own shape, both readers."""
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

ID = 'misumi.cbsw.support-unit'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/support-unit'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['support-unit']
RECIPE = json.loads((PKG / 'support-unit.recipe.json').read_text())['commands']

# 2019 US pp.804-805, typed from the page a second time, one line for each letter.
LISTED = {'fixed': '6 8S 8 10S 10 12 15S 15 20', 'support': '6 8 10 12 15 20'}
COLUMNS = {
    'fixed': dict(d='6 8 8 10 10 12 15 15 20', L='20 23 23 24 24 24 25 25 42', L1='5.5 7 7 6 6 6 6 6 10',
                  L2='22 26 26 29.5 29.5 29.5 36 36 50', L3='3.5 4 4 6 6 6 5 5 10', B='42 52 52 70 70 70 80 80 95',
                  H='25 32 32 43 43 43 49 49 58', h='13 17 17 25 25 25 30 30 30', B1='18 25 25 36 36 36 41 41 56',
                  H1='20 26 26 24 24 24 25 25 25', P='30 38 38 52 52 52 60 60 75', d1='5.5 6.6 6.6 9 9 9 11 11 11',
                  d2='9.5 11 11 - - - - - -', ell='11 11 11 - - - - - -', T='12 14 14 16 16 19 22 22 30',
                  seal='9.5 10 11.5 12 14 15 19.5 20 25', M='M6x0.75 M8x1 M8x1 M10x1 M10x1 M12x1 M15x1 M15x1 M20x1'),
    'support': dict(d='6 6 8 10 15 20', L='12 14 20 20 20 26', B='42 52 70 70 80 95', H='25 32 43 43 49 58', h='13 17 25 25 30 30',
                    B1='18 25 36 36 41 56', H1='20 26 24 24 25 25', P='30 38 52 52 60 75', V='17 17 22 26 32 47', d1='5.5 6.6 9 9 9 11',
                    d2='9.5 11 - - - -', ell='11 11 - - - -', bearing='B606ZZ B606ZZ B608ZZ B6000ZZ B6002ZZ B6204ZZ'),
}
SETS = {'6': '6', '8S': '6', '8': '6', '10S': '10', '10': '10', '12': '12', '15': '15', '15S': '15', '20': '20'}
UNEVEN = ('8S', '8')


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


def offered():
    fixed = LISTED['fixed'].split()
    return (['C-BSW' + n for n in fixed] + [f'C-BSW{n}-SET' for n in fixed if n not in UNEVEN]
            + ['C-BUN' + n for n in LISTED['support'].split()])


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
            item = {'kind': kind[6:], 'body': p.get('body_name') or p['targets'][0], 'cut': p['operation'] == 'cut'}
            if kind == 'solid.box':
                item['low'] = [at(v) for v in p['corner']]
                item['high'] = [a + at(p[k]) for a, k in zip(item['low'], ('length', 'width', 'height'))]
            else:
                item.update(radius=at(p['diameter']) / 2, base=[at(v) for v in p['base']], axis='XYZ'.index(p['axis']), height=at(p['height']))
            solids[p['name']] = item
        elif kind == 'solid.thread':
            threads[p['name']] = [p['designation'], p['length']]
    return numbers, solids, threads


def span(item, i):
    if item['kind'] == 'box':
        return item['low'][i], item['high'][i]
    if i == item['axis']:
        return item['base'][i], item['base'][i] + item['height']
    return item['base'][i] - item['radius'], item['base'][i] + item['radius']


def circle(center, axis, r):
    """A closed edge as SolidCraft reports it: start and end are one point, mid is the opposite one."""
    a, b = [i for i in range(3) if i != axis]

    def point(t):
        p = list(center)
        p[a] += r * math.cos(t)
        p[b] += r * math.sin(t)
        return p
    return {'start': point(0.3), 'mid': point(0.3 + math.pi), 'end': point(0.3)}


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


def top_of_housing(solids, body, x, y):
    """The highest material of the housing over (x, y)."""
    return max(s['high'][2] for s in solids.values() if s['body'] == body and s['kind'] == 'box' and not s['cut']
               and s['low'][0] < x < s['high'][0] and s['low'][1] < y < s['high'][1])


def measured(numbers, solids, threads):
    """inspect.measure, model.faces, model.edges and model.threads of the shape the recipe describes."""
    bodies, faces, edges = {}, {}, {}
    for s in solids.values():
        if not s['cut']:
            box = bodies.setdefault(s['body'], [[math.inf] * 3, [-math.inf] * 3])
            box[0] = [min(a, span(s, i)[0]) for i, a in enumerate(box[0])]
            box[1] = [max(a, span(s, i)[1]) for i, a in enumerate(box[1])]
    for name, s in solids.items():
        body = s['body']
        if s['kind'] == 'box':
            if not s['cut']:
                edges.setdefault(body, []).extend(box_edges(s['low'], s['high']))
                continue
            i, high = {'Right': (1, True), 'Left': (1, False), 'Top': (2, True), 'Bottom': (2, False)}[name.removeprefix('NutFlat')]
            box = bodies[body]                                     # a flat takes one whole side of the nut
            if high:
                box[1][i] = min(box[1][i], s['low'][i])
            else:
                box[0][i] = max(box[0][i], s['high'][i])
            continue
        axis = s['axis']
        low, high = span(s, axis)
        if s['cut']:                                               # only where there is material, and not where a wider hole is
            low, high = max(low, bodies[body][0][axis]), min(high, bodies[body][1][axis])
            if axis == 2:
                high = min(high, top_of_housing(solids, body, *s['base'][:2]))
            for o in solids.values():
                if o is not s and o['cut'] and o['kind'] == 'cylinder' and o['body'] == body and o['axis'] == axis \
                        and [v for i, v in enumerate(o['base']) if i != axis] == [v for i, v in enumerate(s['base']) if i != axis] \
                        and o['radius'] > s['radius']:
                    a, b = span(o, axis)
                    if a <= low < b:
                        low = b
                    if a < high <= b:
                        high = a
        ends = []
        for end in (low, high):
            center = list(s['base'])
            center[axis] = end
            ends.append(center)
        faces.setdefault(body, []).append({'cylinder': {'radius': s['radius'], 'origin': ends[0],
                                                        'axis': [1.0 if k == axis else 0.0 for k in range(3)]}})
        edges.setdefault(body, []).extend(circle(c, axis, s['radius']) for c in ends)
    found = [{'designation': d, 'axis_point': [span(solids['Nut'], 0)[1], 0, 0], 'axis': [-1, 0, 0], 'start': 0, 'end': length}
             for d, length in threads.values()]
    listed = [{'name': n, 'closed': True, 'bbox': {'min': b[0], 'max': b[1]}} for n, b in bodies.items()]
    return {'bodies': listed}, faces, edges, found


def rows(code, change=None, after=None):
    numbers, solids, threads = built(code)
    if change:
        change(numbers, solids, threads)
    model = measured(numbers, solids, threads)
    if after:
        after(*model)
    return checker.evaluate(GEN.parse(code), *model).rows


def failed(code, change=None, after=None):
    return {r[1] for r in rows(code, change, after) if not r[0]}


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


class Printed(unittest.TestCase):
    def test_listed_numbers(self):
        self.assertEqual({s: ' '.join(t) for s, t in cat.TABLES.items()}, LISTED)
        self.assertEqual({k: (t['series'], t['material'], t['nut_material'], t['surface']) for k, t in cat.TYPES.items()},
                         {'C-BSW': ('fixed', 'EN 1.1191 equivalent steel', 'EN 1.0038 equivalent steel', 'black oxide'),
                          'C-BUN': ('support', 'EN 1.1191 equivalent steel', '', 'black oxide')})

    def test_columns_typed_a_second_time(self):
        for series, columns in COLUMNS.items():
            for letter, text in columns.items():
                got = [row[letter] or '-' for row in cat.TABLES[series].values()]
                if letter == 'M':
                    got = [cat.thread(v) for v in got]
                self.assertEqual(got, text.split(), f'{series} {letter}')

    def test_the_set_table(self):
        self.assertEqual(cat.SETS, SETS)
        self.assertEqual([n for n in SETS if cat.uneven(n)], list(UNEVEN))
        for no, unit in SETS.items():
            same = [cat.TABLES['fixed'][no][k] == cat.TABLES['support'][unit][k] for k in ('h', 'H', 'B', 'P', 'B1', 'H1')]
            self.assertEqual(all(same), no not in UNEVEN, no)

    def test_where_l1_ends(self):
        """No. 6 to 8: L + L1 = L3 + L2, the nut end. No. 10 to 20: it is not, by 5.5 to 10 mm."""
        over = {}
        for no in cat.TABLES['fixed']:
            u = cat.fixed_row(no)
            over[no] = u.L3 + u.L2 - u.L - u.L1
        self.assertEqual(over, {'6': 0, '8S': 0, '8': 0, '10S': 5.5, '10': 5.5, '12': 5.5, '15S': 10, '15': 10, '20': 8})

    def test_every_data_row_has_a_source_a_page_and_a_status(self):
        for path in (GEN.dir / 'data').glob('*.csv'):
            with path.open(newline='') as f:
                for row in csv.DictReader(f):
                    self.assertTrue(row['source'] == 'S1' and row['page'] in ('804', '805') and row['status'], (path.name, row))


class Scaled(unittest.TestCase):
    """data/scaled.csv is data/drawn.csv times the smallest printed / drawn ratio of the same figure and direction, rounded down."""

    def drawn(self):
        with (GEN.dir / 'data/drawn.csv').open(newline='') as f:
            return list(csv.DictReader(f))

    def value(self, figure, way, name, printed):
        pick = {(r['use'], r['name']): float(r['points']) for r in self.drawn() if (r['figure'], r['direction']) == (figure, way)}
        ratio = min(float(printed[n]) / pt for (use, n), pt in pick.items() if use == 'scale')
        return math.floor(10 * pick['feature', name] * ratio + 1e-6) / 10

    def test_fixed_side(self):
        for no, row in cat.SCALED.items():
            figure = 'small' if no in ('6', '8S', '8') else 'large'
            features = [r for r in self.drawn() if r['figure'] == figure and r['use'] == 'feature']
            self.assertEqual({r['name'] for r in features}, {k for k, v in row.items() if v and k not in ('key', 'source', 'page', 'status')})
            for r in features:
                want = self.value(figure, r['direction'], r['name'], cat.TABLES['fixed'][no])
                self.assertEqual(float(row[r['name']]), want, (no, r['name']))

    def test_support_side_one_bearing_one_length(self):
        table = cat.TABLES['support']
        for no, row in cat.SCALED_SUPPORT.items():
            same = [self.value('support', 'along', 'bearing_w', r) for r in table.values() if r['bearing'] == table[no]['bearing']]
            self.assertEqual(float(row['bearing_w']), min(same), no)
        self.assertEqual(cat.SCALED_SUPPORT['8']['bearing_w'], cat.SCALED_SUPPORT['6']['bearing_w'])


class Shape(unittest.TestCase):
    def test_every_offered_code_passes_its_check(self):
        for code in offered():
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())

    def test_c_bsw6_followed_by_hand(self):
        numbers, solids, threads = built('C-BSW6')
        self.assertEqual((solids['Housing']['low'], solids['Housing']['high']), ([0, -21, -13], [20, 21, 7]))
        self.assertEqual((solids['Raised']['low'], solids['Raised']['high']), ([0, -9, 7], [20, 9, 12]))
        bores = [(s['base'], s['radius'], s['height']) for n, s in solids.items() if n.startswith('Counterbore')]
        self.assertEqual(bores, [([10, 15, -4], 4.75, 12), ([10, -15, -4], 4.75, 12)])
        self.assertEqual(solids['CoverRing']['base'][0] + solids['CoverRing']['height'], 20)
        self.assertNotIn('CoverPlate', solids)
        self.assertEqual(list(threads.values()), [['M6x0.75', 4.6]])
        self.assertEqual(span(solids['Nut'], 0)[1], 25.5)

    def test_c_bsw20_followed_by_hand(self):
        numbers, solids, threads = built('C-BSW20')
        self.assertEqual((solids['Housing']['low'], solids['Housing']['high']), ([0, -47.5, -30], [42, 47.5, -5]))
        self.assertEqual((solids['Raised']['low'], solids['Raised']['high']), ([0, -28, -5], [42, 28, 28]))
        self.assertEqual((solids['HoleA']['base'][:2], solids['HoleA']['radius']), ([21, 37.5], 5.5))
        self.assertFalse([n for n in solids if n.startswith(('Counterbore', 'CoverRing', 'Support'))])
        self.assertEqual((solids['CoverPlate']['low'][0], solids['CoverPlate']['high'][0]), (42, 52))
        self.assertEqual((solids['Bearing']['base'][0], span(solids['Nut'], 0)[1]), (10, 60))
        self.assertEqual(list(threads.values()), [['M20x1', 12.4]])

    def test_c_bun10_has_a_bore_of_8_and_no_counterbore(self):
        _, solids, threads = built('C-BUN10')
        self.assertEqual((solids['SupportBearingBore']['radius'], solids['SupportBore']['radius']), (4, 11))
        self.assertFalse([n for n in solids if 'Counterbore' in n or not n.startswith('Support')])
        self.assertEqual((threads, solids['SupportHousing']['low']), ({}, [0, -35, -25]))

    def test_a_set_stands_on_the_screw_side(self):
        _, solids, _ = built('C-BSW15S-SET')
        self.assertEqual((solids['SupportHousing']['low'], solids['SupportHousing']['high']), ([-120, -40, -30], [-100, 40, -5]))
        self.assertEqual(solids['Housing']['low'], [0, -40, -30])
        self.assertEqual((solids['SupportHoleA']['radius'], solids['HoleA']['radius']), (4.5, 5.5))
        self.assertEqual(solids['SealBore']['radius'], 9.75)

    def test_the_nut_bore_is_the_tap_drill(self):
        for no in LISTED['fixed'].split():
            numbers, _, threads = built('C-BSW' + no)
            ((designation, length),) = threads.values()
            size, pitch = designation[1:].split('x')
            self.assertEqual(designation, cat.fixed_row(no).M)
            self.assertEqual((numbers['tap'], numbers['nut_w']), (float(size) - float(pitch), length), no)

    def test_parts_have_walls_and_stay_apart(self):
        for code in offered():
            part = GEN.parse(code)
            n, solids, _ = built(code)
            with self.subTest(code=code):
                if part.fixed:
                    u = part.fixed
                    seat = max(n['bearing_d'], n['cover_d'] if u.flush else 0) / 2
                    self.assertLess(seat, min(u.h, u.H - u.h, u.B1 / 2))
                    self.assertGreater(u.P / 2 - max(u.d1, u.d2) / 2, max(seat, u.B1 / 2))
                    self.assertGreater(min(u.B - u.P, u.L), max(u.d1, u.d2))
                    self.assertLess(u.seal, n['seal_d'])
                    self.assertLess(n['seal_d'], n['bearing_d'])
                    self.assertLessEqual(n['seal_w'], u.L3)
                    self.assertLess(u.L3 + n['bearing_w'], u.L)
                    self.assertGreater(n['nut_end'] - n['nut_w'], u.L)
                    self.assertTrue(u.T < n['nut_d'] < u.T * math.sqrt(2))      # four flats, rounded corners
                    self.assertLess(u.d, n['bearing_d'])
                    if not u.flush:
                        self.assertLess(n['nut_d'], n['cover_bore'])
                        self.assertLess(n['cover_bore'], n['cover_w'])
                        self.assertLessEqual(n['cover_w'] / 2, min(u.h, u.H - u.h, u.B1 / 2))
                if part.support:
                    u = part.support
                    self.assertLess(u.V / 2, min(u.h, u.H - u.h, u.B1 / 2))
                    self.assertGreater(u.P / 2 - max(u.d1, u.d2) / 2, max(u.V / 2, u.B1 / 2))
                    self.assertGreater(min(u.B - u.P, u.L), max(u.d1, u.d2))
                    self.assertTrue(u.d < u.V and n['sbw'] < u.L)

    def test_a_wrong_letter_fails_by_its_name(self):
        def edit(name, value):
            return lambda numbers, solids, threads: value(solids[name])

        def move(key, index, by):
            return lambda item: item[key].__setitem__(index, item[key][index] + by)

        def longer(by):
            return lambda item: item.update(height=item['height'] + by)
        radius = lambda r: lambda item: item.update(radius=r)
        hole = 'mounting hole +Y, at L/2 and P/2: '
        for name, code, change in (
                ('L housing along the shaft', 'C-BSW10', edit('Housing', move('high', 0, 1))),
                ('B width of the wide part', 'C-BSW10', edit('Housing', move('high', 1, 1))),
                ('B/2, side face to the bore axis', 'C-BSW10', edit('Housing', move('low', 1, 1))),
                ('B1 raised middle, +Y side face', 'C-BSW10', edit('Raised', move('high', 1, 1))),
                ('B1 raised middle, -Y side face', 'C-BSW10', edit('Raised', move('low', 1, 1))),
                ('H, mounting face to the top', 'C-BSW12', edit('Raised', move('high', 2, 1))),
                ('H1, mounting face to the top of the wide part, +Y side', 'C-BSW12', edit('Housing', move('high', 2, 1))),
                ('h, mounting face to the bore axis', 'C-BSW12', edit('Housing', move('low', 2, 1))),
                ('L3, screw-side face to the bearing face', 'C-BSW15', edit('Bearing', move('base', 0, 1))),
                ('L2, bearing face to the nut end', 'C-BSW15', edit('Nut', longer(1))),
                ('L1, nut-side face to the nut end', 'C-BSW8', edit('Nut', longer(1))),
                ('cover flush with the nut-side face, as drawn', 'C-BSW8', edit('CoverRing', longer(1))),
                ('cover on the nut-side face, as drawn', 'C-BSW20', edit('CoverPlate', move('low', 0, 1))),
                ('d bore of the bearing', 'C-BSW12', edit('BearingBore', radius(5))),
                ('oil seal shaft diameter', 'C-BSW10S', edit('SealBore', radius(7))),
                ('oil seal at the screw-side face', 'C-BSW10S', edit('Seal', move('base', 0, 1))),
                ('T nut across the flats, Z', 'C-BSW12', edit('NutFlatTop', move('low', 2, .5))),
                ('T nut across the flats, Y', 'C-BSW12', edit('NutFlatLeft', move('high', 1, -.5))),
                (hole + 'd1 through, not counterbored', 'C-BSW15', edit('HoleA', move('base', 1, 1))),
                (hole + 'd1 through, not counterbored', 'C-BSW15', edit('HoleA', move('base', 0, 1))),
                (hole + 'd1 through from the mounting face to the counterbore', 'C-BSW6', edit('HoleA', radius(3))),
                (hole + 'd2 counterbore, its depth from the top of the wide part', 'C-BSW6', edit('CounterboreA', move('base', 2, 1))),
                ('V bore through the whole length', 'C-BUN12', edit('SupportBore', radius(11))),
                ('d bore of the bearing', 'C-BUN15', edit('SupportBearingBore', radius(8))),
                ('V, outer diameter of the bearing', 'C-BUN15', edit('SupportBearing', radius(15))),
                ('support unit: ' + hole + 'd1 through, not counterbored', 'C-BSW15-SET', edit('SupportHoleA', radius(5.5)))):
            with self.subTest(name=name):
                self.assertIn(name, failed(code, change))

    def test_swapped_letters_fail(self):
        def l2_and_l3(numbers, solids, threads):
            solids['Bearing']['base'][0] = numbers['nut_end'] - numbers['L3']
        self.assertLessEqual({'L3, screw-side face to the bearing face', 'L2, bearing face to the nut end'}, failed('C-BSW10', l2_and_l3))

        def h_and_h1(numbers, solids, threads):
            solids['Housing']['high'][2] = numbers['h'] - numbers['h']
        self.assertIn('H1, mounting face to the top of the wide part, -Y side', failed('C-BSW10', h_and_h1))

        def l1_as_drawn(numbers, solids, threads):
            solids['Nut']['base'][0] = numbers['L'] + numbers['boss'] - numbers['nut_w']      # the nut end where p.804 draws L1
        self.assertIn('L2, bearing face to the nut end', failed('C-BSW15', l1_as_drawn))

        def t_on_the_corners(numbers, solids, threads):
            for name, i in (('NutFlatTop', 2), ('NutFlatRight', 1)):
                solids[name]['low'][i] = numbers['nut_d'] / 2
        self.assertIn('T nut across the flats, Y', failed('C-BSW12', t_on_the_corners))

    def test_counterbores_belong_to_the_top_and_to_6_and_8(self):
        def under(numbers, solids, threads):
            for name in ('CounterboreA', 'CounterboreB'):
                solids[name]['base'][2] = -numbers['h'] - 1
        name = 'mounting hole -Y, at L/2 and P/2: d2 counterbore, its depth from the top of the wide part'
        self.assertIn(name, failed('C-BSW8S', under))

        def extra(numbers, solids, threads):
            solids['Extra'] = dict(solids['HoleA'], radius=7, base=[*solids['HoleA']['base'][:2], numbers['H1'] - numbers['h'] - 8])
        self.assertIn('mounting hole +Y, at L/2 and P/2: d1 through, not counterbored', failed('C-BSW10', extra))
        self.assertIn('upright cylinders in the housing', failed('C-BSW10', extra))

    def test_wrong_threads_fail(self):
        def other(numbers, solids, threads):
            next(iter(threads.values()))[0] = 'M10x1'

        def gone(numbers, solids, threads):
            threads.clear()
        self.assertIn('M nut thread', failed('C-BSW12', other))
        self.assertLessEqual({'M nut thread', 'threads in the part'}, failed('C-BSW12', gone))

    def test_a_mirror_image_fails(self):
        for code in ('C-BSW6', 'C-BSW10', 'C-BSW20', 'C-BSW15-SET'):
            self.assertIn('screw-side housing face at x = 0', failed(code, after=mirror(0)), code)
        self.assertIn('housing face at x = 0', failed('C-BUN12', after=mirror(0)))
        for code in offered():
            self.assertTrue(any('H1, mounting face' in name for name in failed(code, after=mirror(2))), code)
            self.assertEqual(failed(code, after=mirror(1)), set(), code)      # both units are the same left and right

    def test_a_unit_turned_about_its_own_middle_fails(self):
        """The housing alone looks the same from both ends; the seal, the bearing, the cover and the nut do not."""
        def turned(measurement, faces, edges, threads):
            length = GEN.parse('C-BSW10').fixed.L
            for body in measurement['bodies']:
                box = body['bbox']
                box['min'][0], box['max'][0] = length - box['max'][0], length - box['min'][0]
            for thread in threads:
                thread['axis_point'][0], thread['axis'][0] = length - thread['axis_point'][0], -thread['axis'][0]
        self.assertLessEqual({'L3, screw-side face to the bearing face', 'oil seal at the screw-side face', 'L2, bearing face to the nut end',
                              'cover on the nut-side face, as drawn', 'nut thread to the nut end'}, failed('C-BSW10', after=turned))

    def test_a_support_unit_on_the_nut_side_or_off_the_axis_fails(self):
        def shift(axis, by):
            def change(numbers, solids, threads):
                for name, s in solids.items():
                    if name.startswith('Support'):
                        for key in ('low', 'high', 'base'):
                            if key in s:
                                s[key][axis] += by
            return change
        self.assertIn('support unit: on the screw side of the fixed unit, clear of it', failed('C-BSW10-SET', shift(0, 200)))
        self.assertIn('SET: both units stand on one mounting plane with their bores in line', failed('C-BSW10-SET', shift(2, 4)))

    def test_values_the_page_does_not_print_are_gaps(self):
        gaps = [r[1] for r in rows('C-BSW10-SET') if r[0] == 'GAP']
        for part in ('L1 to the nut end', 'L1 to the outer face of the cover', 'length between the two housings', 'outer diameter and length, seal, cover',
                     'the tap drill', 'length of the support bearing'):
            self.assertTrue(any(part in name for name in gaps), part)
        self.assertFalse([r[1] for r in rows('C-BSW6') if r[0] == 'GAP' and r[1].startswith('L1')])


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_type_and_number(self):
        numbers = sorted({n for text in LISTED.values() for n in text.split()} | {'7', '6S', '9S', '20S', '11', '16', '25', '100', '06', '08'})
        for typ in ('C-BSW', 'C-BUN', 'CBSW', 'CBUN'):
            for no in numbers:
                for code in (typ + no, typ + no + '-SET', typ + no + 'SET'):
                    got = self.same(code)
                    self.assertEqual(got[0] == code, code in offered(), code)

    def test_codes_txt_builds_every_code_and_refuses_as_written(self):
        self.assertEqual(sorted(l.code for l in GEN.codes() if l.valid), sorted(offered()))
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreaterEqual(len(lines), 15)
        for text in lines:
            code, message = text[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_sets_whose_axes_do_not_line_up(self):
        for no in UNEVEN:
            message = self.same(f'C-BSW{no}-SET')[1]
            for words in ('not made here', 'C-BUN6, whose bore axis is 13 mm above the base, not 17 mm', f'C-BSW{no} and C-BUN8 (17 mm)'):
                self.assertIn(words, message)
        self.assertNotIn('did you mean', self.same('C-BSW08-SET')[1])      # never points at a refused SET

    def test_one_separator_between_the_parts(self):
        for code in ('c-bsw10', 'C-BSW-10', 'C-BSW 10'):
            self.assertEqual(self.same(code), ('C-BSW10', None))

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(804)
        for _ in range(900):
            code = (rng.choice(['C-BSW', 'C-BUN', 'c-bsw', 'c-bun', 'BSW', 'C-BSWM', 'CBSW', 'CBUN']) + rng.choice(['', '', '-', ' ', '--'])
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
        for name, table in GEN.module('tables').tables('support-unit').items():
            with (PKG / 'tables' / name).open(newline='') as f:
                self.assertEqual(list(csv.reader(f)), [[str(v) for v in row] for row in table], name)

    def test_recipe_is_sound(self):
        self.assertEqual(recipe_static.check(PKG), [])
        names = [c['params']['name'] for c in RECIPE if c['command'] == 'parameters.add']
        self.assertNotIn('g', names)
        self.assertLessEqual(len(names), 64)
        self.assertEqual(RECIPE[-1]['command'], 'config.activate')
        self.assertLessEqual(len(GEN.name if hasattr(GEN, 'name') else GEN.manifest['name']), 128)

    def test_reader_within_the_rhai_limits(self):
        self.assertEqual(rhai_static.check((PKG / 'generator.rhai').read_text()), [])

    def test_a_design_reads_back_as_its_code(self):
        for code in ('C-BSW12-SET', 'C-BSW8S', 'C-BUN20'):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(values['part_type'] + values['size_no'], code)

    def test_every_row_switches_every_feature(self):
        features = {c['params']['name'] for c in RECIPE if c['command'].startswith('solid.')}
        for c in RECIPE:
            if c['command'] == 'config.row':
                self.assertEqual({k[9:] for k in c['params']['values'] if k.startswith('suppress:')}, features, c['params']['name'])


class ThreadSteps(unittest.TestCase):
    """Each thread is added while the whole size row of its own nut is set, and everything is set back afterwards."""

    def test_threads_are_picked_on_the_wall_of_their_own_nut(self):
        self.assertEqual(thread_picks.check_picks(self, RECIPE, 'support-unit'), 6)
        fixed = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
        fixed = [n for n in fixed if n in built('C-BSW6')[0] and not (n.startswith('s') and not n.startswith('seal'))]
        for thread, numbers, _ in thread_picks.picks(RECIPE):
            code = 'C-BSW' + thread['name'].removeprefix('NutThread')
            row = built(code)[0]
            self.assertEqual({n: numbers[n] for n in fixed}, {n: row[n] for n in fixed}, code)
            self.assertGreater(thread['from'][0], 60)
            self.assertEqual(list(built(code)[2]), [thread['name']])

    def test_the_sizes_are_set_back(self):
        start = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
        now = dict(start)
        now.update({c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.change'})
        self.assertEqual(now, start)

    def test_no_second_body_of_the_same_name(self):
        # A second new body "Cover" would be named "Cover (2)": later cuts would then miss it.
        off, names = set(), {}
        for command in RECIPE[:next(i for i, c in enumerate(RECIPE) if c['command'] == 'config.configure')]:
            p = command['params']
            if command['command'] == 'timeline.suppress':
                (off.add if p['suppressed'] else off.discard)(p['feature'])
            elif p.get('operation') == 'new':
                self.assertFalse(set(names.get(p['body_name'], ())) - off, p['name'])
                names.setdefault(p['body_name'], []).append(p['name'])


if __name__ == '__main__':
    unittest.main()
