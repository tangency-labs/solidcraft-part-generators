"""MISUMI disc couplings CPDW, CPDT, CPDD, CPDS: the printed values, the check on the recipe's own shape, the two code readers."""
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

ID = 'misumi.cpdw.disc-coupling'
GEN = next(g for g in registry.generators() if g.id == ID)
PKG = GEN.dir / 'parametric/disc-coupling'
cat, checker = GEN.module('catalogue'), GEN.module('check')
READER = rhai_reader.readers(GEN.dir)['disc-coupling']
RECIPE = json.loads((PKG / 'disc-coupling.recipe.json').read_text())['commands']
TYPES = ('CPDW', 'CPDT', 'CPDD', 'CPDS')

# 2019 US p.1096, typed from the page a second time. D: bores, L double, L single, l, d3, F, G, M, LDC range
WT = {'19': ('4 5 6 7 8', 27, 20, 8, 8.5, 2.5, 6.5, 'M2', 4, 8),
      '25': ('6 6.35 8 10 11 12', 31, 24, 10, 12.5, 3.5, 9, 'M2.5', 6, 12),
      '32': ('8 10 11 12 14 15', 40, 29, 12, 16, 4, 11, 'M3', 8, 15),
      '40': ('8 10 11 12 14 15 16 17 18 19 20', 44, 33, 14, 21, 5, 15, 'M4', 8, 20),
      '50': ('14 15 16 17 18 19 20 22 24 25', 57, 42, 18, 26, 6, 18, 'M5', 14, 25)}
# D: bores, L double, L single, l, l1, D1, M, A, F, LDC range
DS = {'32': ('6 8 10', 40, 32, 9, 13.7, 22, 'M3', 8, 4, 6, 10),
      '40': ('8 10 11 12 14', 46, 38, 12, 16.5, 28, 'M4', 10.5, 6, 8, 14),
      '50': ('12 14 15 16 18 19 20', 52, 44, 15, 19.4, 39, 'M5', 14.8, 7, 12, 20),
      '63': ('15 16 18 19 20 25', 58, 50, 18, 22.3, 45, 'M6', 17, 8, 15, 25)}
PRINTED = {'CPDW': WT, 'CPDT': WT, 'CPDD': DS, 'CPDS': DS}


def every_pair():
    for typ, table in PRINTED.items():
        for size, row in table.items():
            listed = row[0].split()
            for i, a in enumerate(listed):
                for b in listed[i:]:
                    yield f'{typ}{size}-{a}-{b}'


def end_pairs():
    for typ, table in PRINTED.items():
        for size, row in table.items():
            listed = row[0].split()
            yield f'{typ}{size}-{listed[0]}-{listed[-1]}'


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
    values.update({k: v for k, v in reply['parameters'].items() if k in ('d1', 'd2')})
    off = {k.removeprefix('suppress:') for k, v in row['values'].items() if k.startswith('suppress:') and v}
    numbers = {k: float(v) for k, v in values.items() if k not in ('part_type', 'size_no', 'bore1', 'bore2')}
    at = lambda v: float(eval(v, {'__builtins__': {}}, numbers)) if isinstance(v, str) else float(v)
    solids, threads = {}, {}
    for command in RECIPE:
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind in ('solid.box', 'solid.cylinder'):
            item = {'kind': kind[6:], 'body': p.get('body_name') or p['targets'][0], 'cut': p.get('operation') == 'cut'}
            if kind == 'solid.box':
                item['low'] = [at(v) for v in p['corner']]
                item['high'] = [a + at(p[k]) for a, k in zip(item['low'], ('length', 'width', 'height'))]
            else:
                item.update(radius=at(p['diameter']) / 2, base=[at(v) for v in p['base']], axis='XYZ'.index(p['axis']), height=at(p['height']))
            solids[p['name']] = item
        elif kind == 'solid.thread':
            size, _, pitch = p['designation'].partition('x')      # SolidCraft reports a coarse thread as its size alone
            threads[p['name']] = [size if float(pitch) == cat.PITCH[size] else p['designation'], p['length']]
    return numbers, solids, threads


def circle(x, r):
    point = lambda t: [x, r * math.cos(t), r * math.sin(t)]
    return {'start': point(0), 'mid': point(1), 'end': point(2)}


def measured(numbers, solids, threads):
    """inspect.measure, model.faces, model.edges and model.threads of the shape the recipe describes."""
    bodies, faces, edges = {}, {}, {}
    for s in solids.values():
        if s['kind'] != 'cylinder':
            continue
        body = s['body']
        axis = s['axis']
        faces.setdefault(body, []).append({'cylinder': {'radius': s['radius'], 'origin': list(s['base']),
                                                        'axis': [1.0 if k == axis else 0.0 for k in range(3)]}})
        if s['cut']:
            continue
        low = [s['base'][0], -s['radius'], -s['radius']]
        high = [s['base'][0] + s['height'], s['radius'], s['radius']]
        box = bodies.setdefault(body, [low, high])
        box[0] = [min(a, b) for a, b in zip(box[0], low)]
        box[1] = [max(a, b) for a, b in zip(box[1], high)]
        edges.setdefault(body, []).extend(circle(x, s['radius']) for x in (low[0], high[0]))
    found = []
    for name, (designation, length) in threads.items():
        drill = solids['Tap' + name.removeprefix('Thread')]
        i = drill['axis']
        head = 1 if drill['base'][i] + drill['height'] / 2 < 0 else -1
        point = list(drill['base'])
        point[i] = -head * numbers['w'] / 2
        found.append({'designation': designation, 'axis_point': point, 'axis': [-head if k == i else 0 for k in range(3)],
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


class Printed(unittest.TestCase):
    def test_wt_table_typed_a_second_time(self):
        for size, (bores, long, short, length, d3, F, G, M, low, high) in WT.items():
            row = cat.TABLES['wt'][size]
            self.assertEqual(cat.bores('CPDW', size), bores.split(), size)
            self.assertEqual([float(row[k]) for k in ('L_w', 'L_t', 'l', 'd3', 'F', 'G')], [long, short, length, d3, F, G], size)
            self.assertEqual((row['M'], int(cat.LDC['W' + size]['min']), int(cat.LDC['W' + size]['max'])), (M, low, high), size)
        self.assertEqual(list(cat.TABLES['wt']), list(WT))

    def test_ds_table_typed_a_second_time(self):
        for size, (bores, long, short, length, l1, D1, M, A, F, low, high) in DS.items():
            row = cat.TABLES['ds'][size]
            self.assertEqual(cat.bores('CPDS', size), bores.split(), size)
            self.assertEqual([float(row[k]) for k in ('L_d', 'L_s', 'l', 'l1', 'D1', 'A', 'F')], [long, short, length, l1, D1, A, F], size)
            self.assertEqual((row['M'], int(cat.LDC['S' + size]['min']), int(cat.LDC['S' + size]['max'])), (M, low, high), size)
        self.assertEqual(list(cat.TABLES['ds']), list(DS))


class Shape(unittest.TestCase):
    def test_every_size_passes_its_check(self):
        for code in end_pairs():
            with self.subTest(code=code):
                self.assertEqual(failed(code), set())
        for code in ('CPDW40-LDC8.5-RDC19.5', 'CPDS32-LDC6-10'):
            self.assertEqual(failed(code), set(), code)

    def test_cpdt25_followed_by_hand(self):
        numbers, solids, threads = built('CPDT25-6.35-12')
        self.assertEqual((solids['Neck1']['base'][0], solids['Neck1']['height'], solids['Neck1']['radius']), (0, 10, 12.5))
        self.assertEqual((solids['Neck2']['base'][0], solids['Neck2']['height']), (14, 10))
        self.assertEqual((solids['Bore1']['radius'], solids['Bore2']['radius']), (3.175, 6))
        self.assertNotIn('Flange1', solids)
        self.assertEqual((solids['DiscSingle']['base'][0], solids['DiscSingle']['height']), (10, 4))
        taps = sorted((s['axis'], tuple(s['base'])) for n, s in solids.items() if n.startswith('Tap'))
        self.assertEqual([(a, b[0], abs(b[1 if a == 2 else 2])) for a, b in taps], [(1, 20.5, 9)] * 2 + [(2, 3.5, 9)] * 2)
        self.assertEqual([t[0] for t in threads.values()], ['M2.5'] * 4)

    def test_cpdd63_followed_by_hand(self):
        numbers, solids, threads = built('CPDD63-15-25')
        self.assertEqual((solids['Neck1']['radius'], solids['Neck1']['height']), (22.5, 18))
        self.assertEqual((solids['Flange1']['radius'], solids['Flange1']['base'][0], solids['Flange1']['height']), (31.5, 18, 4.300000000000001))
        self.assertEqual(solids['Neck2']['base'][0] + solids['Neck2']['height'], 58)
        self.assertEqual(len(threads), 2)
        self.assertEqual(sorted((s['base'][0], s['base'][1]) for n, s in solids.items() if n.startswith('Tap')), [(8, 17), (50, -17)])

    def test_screw_features_stay_in_the_hub_and_clear_of_the_bore(self):
        for code in end_pairs():
            p = GEN.parse(code)
            numbers, solids, threads = built(code)
            chord = math.sqrt((p.D1 / 2) ** 2 - p.off ** 2)
            self.assertLess(p.off + numbers['head'] / 2, p.D1 / 2, code)
            self.assertGreater(p.off - numbers['clear'] / 2, p.d2 / 2, code)
            self.assertLess(numbers['F'] + numbers['head'] / 2, numbers['s'], code)
            self.assertLessEqual(numbers['s'], p.l, code)
            self.assertGreater(numbers['hz'], numbers['w'] / 2, code)
            for _, length in threads.values():
                self.assertLess(length, chord - numbers['w'] / 2, code)

    def test_wrong_values_fail_by_name(self):
        def move(name, key, index, by):
            def change(numbers, solids, threads):
                solids[name][key][index] += by
            return change

        def set_(name, **values):
            def change(numbers, solids, threads):
                solids[name].update(values)
            return change
        self.assertIn('Hub1: d1 bore', failed('CPDW40-12-14', set_('Bore1', radius=7)))
        self.assertIn('Hub2: d2 bore', failed('CPDW40-12-14', set_('Bore2', radius=6)))
        self.assertIn('L overall length', failed('CPDT40-12-14', move('Neck2', 'base', 0, 1)))
        self.assertIn('Hub1: l hub length', failed('CPDW19-4-8', set_('Neck1', height=9)))
        self.assertIn('Hub1: l neck length from the outer end', failed('CPDD40-8-14', set_('Neck1', height=13)))
        self.assertIn('Hub1: flange from l to l1', failed('CPDD40-8-14', set_('Flange1', height=6)))
        self.assertIn('d3 spacer bore', failed('CPDW32-8-15', set_('MiddleBore', radius=9)))
        name = [n for n in built('CPDD40-8-14')[1] if n.startswith('Tap') and 'Hub1' in n][0]
        self.assertTrue(any(n.endswith('A from the shaft axis') for n in failed('CPDD40-8-14', move(name, 'base', 1, .5))))
        self.assertTrue(any(n.endswith('A from the shaft axis') for n in failed('CPDD40-8-14', move(name, 'base', 0, 1))))

    def test_a_thread_of_the_wrong_size_or_pitch_fails(self):
        for wrong in ('M4', 'M3x0.35', 'M3x0.5'):
            def change(numbers, solids, threads):
                threads[next(iter(threads))][0] = wrong
            self.assertTrue(any(n.endswith(': M thread') for n in failed('CPDW32-8-15', change)), wrong)

    def test_the_committed_bores_let_every_configuration_rebuild(self):
        values = {c['params']['name']: c['params']['expression'] for c in RECIPE if c['command'] == 'parameters.add'}
        smallest = min(float(cat.bores(typ, size)[0]) for typ in TYPES for size in cat.sizes(typ))
        self.assertEqual((float(values['d1']), float(values['d2'])), (smallest, smallest))

    def test_single_disc_hubs_must_be_turned(self):
        def not_turned(numbers, solids, threads):
            for name, s in solids.items():
                if name.startswith('Tap') and s['body'] == 'Hub2':
                    s['axis'] = 2
        self.assertTrue(any(n.startswith('Hub2 screw') for n in failed('CPDS50-12-20', not_turned)))

    def test_the_screw_of_the_second_cpds_hub_is_the_one_the_side_view_shows(self):
        # p.1096 CPDS: seen from +Z, the right hub shows a screw head at the top and the thread end at the bottom.
        for size in ('32', '40', '50', '63'):
            part = cat.parse(f'CPDS{size}-' + {'32': '6-10', '40': '8-14', '50': '12-20', '63': '15-25'}[size])
            found = [s for s in cat.screws(part) if s[0] == 'Hub2']
            self.assertEqual(found, [('Hub2', part.L - part.F, 'Y', part.off, 1)], size)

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
        for code in ('CPDW40-12-14', 'CPDT19-4-8', 'CPDD32-6-10', 'CPDS63-15-25'):
            self.assertIn('outer end of the d1 hub at x = 0', failed(code, after=mirror(0)), code)
        for code in ('CPDD32-6-10', 'CPDS63-15-25', 'CPDT19-4-8'):
            for axis in (1, 2):
                self.assertTrue(failed(code, after=mirror(axis)), (code, axis))
        for code in ('CPDW40-12-14',):
            for axis in (1, 2):
                self.assertTrue(any('away from the head' in n or 'from the shaft axis' in n for n in failed(code, after=mirror(axis))))


class Codes(unittest.TestCase):
    def same(self, code):
        got = python(code)
        self.assertEqual(solidcraft(code), got, code)
        return got

    def test_every_listed_pair(self):
        for code in every_pair():
            self.assertEqual(self.same(code), (code, None))

    def test_codes_txt_builds_every_size_and_refuses_as_written(self):
        valid = {l.code for l in GEN.codes() if l.valid}
        self.assertLessEqual(set(end_pairs()), valid)
        lines = [l for l in (GEN.dir / 'codes.txt').read_text().splitlines() if l.startswith('!')]
        self.assertGreaterEqual(len(lines), 8)
        for text in lines:
            code, message = text[1:].split('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.same(code), (None, message))

    def test_ldc_and_rdc(self):
        self.assertEqual(self.same('cpdd40-ldc8-14'), ('CPDD40-LDC8-14', None))
        self.assertEqual(self.same('CPDW40-LDC15.0-RDC19.7'), ('CPDW40-LDC15-RDC19.7', None))
        self.assertEqual(GEN.parse('CPDW40-LDC15.2-20').d1, 15.2)
        for code in ('CPDW19-LDC3.9-8', 'CPDW19-4-RDC8.1', 'CPDW19-RDC5-8', 'CPDW19-4-LDC8', 'CPDW19-LDC4.55-8'):
            self.assertIsNone(self.same(code)[0], code)

    def test_one_separator_between_type_and_size(self):
        for code in ('cpdw40-12-14', 'CPDW-40-12-14', 'CPDW 40-12-14'):
            self.assertEqual(self.same(code), ('CPDW40-12-14', None))

    def test_near_codes(self):
        self.assertEqual(self.same('CPDW40-14-12')[1], 'CPDW40-14-12: the smaller bore comes first (d1 ≤ d2): did you mean CPDW40-12-14?')
        self.assertEqual(self.same('CPDW40-LDC14.5-12')[1].rsplit(' ', 1)[1], 'CPDW40-12-RDC14.5?')
        self.assertIn('ordered as LDC7.5', self.same('CPDW19-7.5-8')[1])
        self.assertIn('keyways', self.same('CPDD40-8-14-RK5')[1])

    def test_both_readers_agree_on_garbled_codes(self):
        rng = random.Random(1096)
        bores = ['4', '6', '6.35', '8', '8.0', '10', '12', '14', '20', '25', '26', '0', '08', 'LDC8', 'RDC8', 'LDC8.5', 'LDC', 'X', 'LK4']
        for _ in range(1500):
            code = (rng.choice([*TYPES, 'cpdd', 'CPD', 'CPDX']) + rng.choice(['19', '25', '32', '40', '50', '63', '20', '4', ''])
                    + '-' + rng.choice(bores) + rng.choice(['-', '-', '-', '', ' ', '--']) + rng.choice(bores)
                    + rng.choice(['', '', '', '-LK4', '-RK5', '-LK4-RK5', '-8', '-']))
            at = rng.randrange(len(code))
            code = rng.choice([code, code, code, code[:at] + code[at + 1:], code[:at] + rng.choice('-.0 LD') + code[at:]]).strip()
            theirs, ours = solidcraft(code), python(code)
            if theirs == (None, 'no template'):            # SolidCraft's own words: no design reads the code
                self.assertRegex(ours[1] or 'accepted', r'^`.*` is not a .* ordering code$', code)
            else:
                self.assertEqual(theirs, ours, code)


class Package(unittest.TestCase):
    def test_tables_follow_the_data(self):
        for name, rows in GEN.module('tables').tables('disc-coupling').items():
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
        for code in ('CPDW40-12-14', 'CPDS32-LDC7.5-10'):
            values = READER.parse(code)[0]['parameters']
            self.assertEqual(f"{values['part_type']}{values['size_no']}-{values['bore1']}-{values['bore2']}", code)


if __name__ == '__main__':
    unittest.main()
