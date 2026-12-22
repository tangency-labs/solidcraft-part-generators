"""MISUMI US stepped shafts and shafts with ring grooves: the printed values, what is offered, the two readings, and the path of every
printed letter through the recipe to the feature it drives.

No model is built here: every recipe feature is a cylinder on the X axis, so its faces and volume follow from the recipe text."""
import ast
import csv
import json
import math
import operator
import re
import sys
import unittest
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import recipe_static, registry, rhai_static
from tests import rhai_reader

GENERATOR = next(g for g in registry.generators() if g.id == 'misumi.sfa.stepped-shaft')
GEN = GENERATOR.dir
STEPPED = ('one-end-stepped', 'both-ends-stepped', 'stepped-tapped-end')

# Pages 246, 250, 254. D: L max (one end / both ends), P with the g6-only minimum first, F factor of g6 types, M, N of p.254, Y max.
PRINTED = {
    8: (1098, 1096, 3, 6, 6, 5, '3', '3 4 5', 1100), 10: (1198, 1196, 3, 6, 8, 5, '3 4 5', '3 4 5 6', 1200),
    12: (1398, 1396, 3, 6, 10, 5, '3 4 5 6', '3 4 5 6 8', 1400), 13: (1398, 1396, 4, 6, 11, 5, '3 4 5 6 8', '3 4 5 6 8', 1400),
    15: (1398, 1396, 4, 6, 13, 5, '3 4 5 6 8 10', '3 4 5 6 8 10', 1400), 16: (1398, 1396, 4, 6, 14, 5, '3 4 5 6 8 10', '4 5 6 8 10', 1400),
    18: (1398, 1396, 5, 8, 16, 5, '4 5 6 8 10 12', '4 5 6 8 10 12', 1400), 20: (1398, 1396, 5, 8, 17, 5, '4 5 6 8 10 12', '4 5 6 8 10 12', 1400),
    25: (1398, 1396, 6, 8, 22, 5, '4 5 6 8 10 12 16', '4 5 6 8 10 12 16', 1400),
    30: (1498, 1496, 8, 9, 27, 5, '5 6 8 10 12 16 20 24', '6 8 10 12 16 20', 1500),
    35: (1498, 1496, 9, 9, 32, 4, '5 6 8 10 12 16 20 24', '8 10 12 16 20 24', 1500),
    40: (1498, 1496, 11, 11, 37, 4, '6 8 10 12 16 20 24 30', '10 12 16 20 24 30', 1500),
    50: (1498, 1496, 11, 11, 47, 4, '6 8 10 12 16 20 24 30', '12 16 20 24 30', 1500)}
GROOVES = {   # Page 272. D: L min, L max, N, m, upper limit of m, d, its limits.
    3: (10, 400, 2, 0.5, 0.05, 2, 0.06, 0), 4: (10, 400, 2, 0.7, 0.1, 3, 0.06, 0),
    5: (10, 400, 2, 0.7, 0.1, 4, 0.075, 0), 6: (20, 896, 2, 0.7, 0.1, 5, 0.075, 0),
    8: (20, 1094, 3, 0.9, 0.1, 7, 0.09, 0), 10: (20, 1194, 3, 1.15, 0.14, 9.6, 0, -0.09),
    12: (20, 1392, 4, 1.15, 0.14, 11.5, 0, -0.11), 13: (25, 1392, 4, 1.15, 0.14, 12.4, 0, -0.11),
    15: (25, 1392, 4, 1.15, 0.14, 14.3, 0, -0.11), 16: (30, 1392, 4, 1.15, 0.14, 15.2, 0, -0.11),
    18: (30, 1392, 4, 1.35, 0.14, 17, 0, -0.11), 20: (30, 1392, 4, 1.35, 0.14, 19, 0, -0.21),
    25: (35, 1390, 5, 1.35, 0.14, 23.9, 0, -0.21), 30: (35, 1490, 5, 1.65, 0.14, 28.6, 0, -0.21)}
BANDS = {   # D: g6, h5, f8 as upper and lower limit; no f8 type below D6.
    3: (-.002, -.008, 0, -.004, None, None), 4: (-.004, -.012, 0, -.005, None, None),
    5: (-.004, -.012, 0, -.005, None, None), 6: (-.004, -.012, 0, -.005, -.01, -.028),
    8: (-.005, -.014, 0, -.006, -.013, -.035), 10: (-.005, -.014, 0, -.006, -.013, -.035),
    12: (-.006, -.017, 0, -.008, -.016, -.043), 13: (-.006, -.017, 0, -.008, -.016, -.043),
    15: (-.006, -.017, 0, -.008, -.016, -.043), 16: (-.006, -.017, 0, -.008, -.016, -.043),
    18: (-.006, -.017, 0, -.008, -.016, -.043), 20: (-.007, -.02, 0, -.009, -.02, -.053),
    25: (-.007, -.02, 0, -.009, -.02, -.053), 30: (-.007, -.02, 0, -.009, -.02, -.053),
    35: (-.009, -.025, 0, -.011, -.025, -.064), 40: (-.009, -.025, 0, -.011, -.025, -.064),
    50: (-.009, -.025, 0, -.011, -.025, -.064)}
DRILLS = {3: (0.5, 2.5), 4: (0.7, 3.3), 5: (0.8, 4.2), 6: (1, 5), 8: (1.25, 6.8), 10: (1.5, 8.5), 12: (1.75, 10.2), 16: (2, 14), 20: (2.5, 17.5), 24: (3, 21), 30: (3.5, 26.5)}   # Pages 2409 and 2431: pitch; bore
FAMILY = {'G': 'FPM', 'C': 'FP', 'H': 'FPMT', 'J': 'FPT', 'A': 'FPMN', 'NA': 'FPN'}


def shaft():
    return GENERATOR.module('shaft')


def answer(code):
    """The checker's reading: (Shaft, None) or (None, message)."""
    try:
        return GENERATOR.parse(code), None
    except ValueError as error:
        return None, str(error)


def rows(name):
    with (GEN / 'data' / name).open(newline='') as stream:
        return list(csv.DictReader(stream))


def one_of_each_kind():
    """One type for each family and tolerance: the limits depend on nothing else but black chrome and the precision types."""
    kinds = {}
    for row in rows('types.csv'):
        kinds.setdefault((row['family'], row['tolerance'], row['key'].startswith('RSF'), row['modeled']), row)
    return list(kinds.values())


@lru_cache(maxsize=None)
def recipe(design):
    return json.loads((GEN / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']


OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def number(expression, values):
    """The recipe's arithmetic over the parameters."""
    def walk(node):
        if isinstance(node, ast.BinOp):
            return OPERATORS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp):
            return -walk(node.operand)
        return values[node.id] if isinstance(node, ast.Name) else float(node.value)
    return walk(ast.parse(str(expression), mode='eval').body)


def suppressed(design, values):
    """What the recipe's rules turn off for these parameters."""
    off = set()
    for command in recipe(design):
        if command['command'] != 'config.rule':
            continue
        for rule in command['params']['rules']:
            test = rule['condition']
            inner = test.get('condition', test)
            met = abs(values[inner['parameter']] - float(inner['expression'].split()[0])) < 1e-9
            if met == (test['type'] == 'parameter') and rule['effect']['value']:
                off.add(rule['effect']['feature'])
    return off


def build(design, parameters, left_from=None):
    """The replies of inspect.measure, model.faces and model.threads for the recipe with these parameters."""
    values = {}
    for command in recipe(design):
        if command['command'] == 'parameters.add' and command['params']['unit'] != 'text':
            values[command['params']['name']] = float(command['params']['expression'])
    for name, value in parameters.items():
        if name in values:
            values[name] = float(value)
    off, solids, bores, threads, pilots = suppressed(design, values), [], [], [], {}
    for command in recipe(design):
        kind, p = command['command'], command['params']
        if p.get('name') in off:
            continue
        if kind == 'solid.extrude':
            solids.append((0, number(p['distance'], values), values['diameter']))
        elif kind == 'solid.cylinder':
            start = number(p['base'][0], values)
            item = (start, start + number(p['height'], values), number(p['diameter'], values))
            (bores if p['operation'] == 'cut' else solids).append(item)
            pilots[p['name']] = item
        elif kind == 'solid.thread':
            left = p['name'].startswith('TapL')
            at = min(a for a, _, _ in solids) if left else max(b for _, b, _ in solids)
            # SolidCraft takes the bore end nearest to `from`: the shaft's end face, or the flat bottom.
            first, last, _ = pilots[p['name'].replace('Tap', 'Pilot')]
            bottom = last if left else first
            seed_from = left_from if left and left_from is not None else p['from'][0]
            inner = abs(seed_from - bottom) < abs(seed_from - at)
            x0 = (bottom - p['length'] if inner else at) if left else (bottom if inner else at - p['length'])
            threads.append({'designation': p['designation'], 'axis': [1, 0, 0], 'axis_point': [at - 1, 0, 0],
                            'start': x0 - (at - 1), 'end': x0 + p['length'] - (at - 1)})
    low, high = min(a for a, _, _ in solids), max(b for _, b, _ in solids)
    cuts = sorted({round(min(max(x, low), high), 9) for a, b, _ in solids + bores for x in (a, b)})

    def section(x, items):
        return max([d for a, b, d in items if a < x < b], default=0)
    spans = [(a, b, section((a + b) / 2, solids), section((a + b) / 2, bores)) for a, b in zip(cuts, cuts[1:])]
    faces, area = [], lambda outer, inner: math.pi * (outer ** 2 - inner ** 2) / 4
    for (_, x, big, bore), (_, _, next_big, next_bore) in zip([(0, low, 0, 0)] + spans, spans + [(high, 0, 0, 0)]):
        steps = [(big, next_big, bore if big > next_big else next_bore)] if not (big and next_big) else [(big, next_big, None)]
        for one, other, hole in steps:
            if one != other:
                faces.append((x, 1 if one > other else -1, area(max(one, other), min(one, other) if hole is None else hole)))
        if big and next_big and bore != next_bore:      # the flat bottom of a bore looks out of the shaft
            faces.append((x, 1 if next_bore > bore else -1, area(max(bore, next_bore), min(bore, next_bore))))
    r = max(d for _, _, d in solids) / 2
    volume = sum((b - a) * area(d, h) for a, b, d, h in spans)
    return ({'bodies': [{'closed': True, 'volume_mm3': volume, 'bbox': {'min': [low, -r, -r], 'max': [high, r, r]}}]},
            [{'plane_normal': [sign, 0, 0], 'centroid': [x, 0, 0], 'area': a} for x, sign, a in faces]
            + [{'cylinder': {'origin': [0, 0, 0], 'axis': [1, 0, 0], 'radius': r}, 'plane_normal': None, 'centroid': [0, 0, 0], 'area': 1}], threads)


def reply(code):
    design, message = rhai_reader.read(GEN, code)
    assert message is None, f'{code}: {message}'
    return design, rhai_reader.readers(GEN)[design].parse(code)[0]


def failed(code, design, parameters):
    """The names of the check rows that fail for this part built with these parameters."""
    found = GENERATOR.module('check').evaluate(GENERATOR.parse(code), *build(design, parameters))
    return {row[1] for row in found.rows if not row[0]}


SAMPLES = ('SFAG20-400-F25-P16-M10', 'SFAC20-500-F25-P16', 'SFAH20-400-F25-P16-M10-T20', 'SFAJ20-400-F25-P16-T20', 'SFAA20-400-F30-P16-M10-N12',
           'SFNA20-400-F25-P15-N10', 'SFAR20-300', 'SFAR20-300-NWC', 'SFAG30-400.5-F25-P16-M10-LKC')


class Printed(unittest.TestCase):
    def test_stepped_tables(self):
        sizes = {r['key']: r for r in rows('sizes.csv')}
        self.assertEqual(len(sizes), 3 * len(PRINTED))
        for d, (one, both, p_g6, p_min, p_max, factor, m, n, y) in PRINTED.items():
            for group, l_max, tapped in (('ONE', one, None), ('BOTH', both, None), ('END', one, n)):
                with self.subTest(row=f'{group}{d}'):
                    row = sizes[f'{group}{d}']
                    self.assertEqual([row[c] for c in ('l_min', 'l_max', 'p_min_g6', 'p_min', 'p_max', 'f_factor_g6', 'f_factor', 'y_max')],
                                     [str(v) for v in (25, l_max, p_g6, p_min, p_max, factor, 4, y)])
                    self.assertEqual(row['m_options'].split('|'), m.split())
                    self.assertEqual(row['n_options'].split('|'), tapped.split() if tapped else ['NONE'])
                    self.assertEqual(row['n_g6_only'], '3' if tapped and d in (12, 13, 15) else 'NONE')

    def test_groove_table(self):
        found = {int(r['key']): r for r in rows('grooves.csv')}
        self.assertEqual(set(found), set(GROOVES))
        for d, printed in GROOVES.items():
            with self.subTest(d=d):
                self.assertEqual(tuple(float(found[d][c]) for c in ('l_min', 'l_max', 'end_n', 'groove_m', 'm_upper', 'root_d', 'd_upper', 'd_lower')), printed)
                self.assertEqual(float(found[d]['m_lower']), 0)
                self.assertLess(printed[3], printed[2])           # the groove lies inside N
        for d in (6, 8, 10, 12, 20, 30):                           # L plus both ends is the round overall length of the other shafts
            self.assertEqual((found[d]['l_max'] and int(found[d]['l_max']) + 2 * float(found[d]['end_n'])) % 100, 0, d)

    def test_types_and_tolerances(self):
        types = {r['key']: r for r in rows('types.csv')}
        self.assertEqual((len(types), sum(r['modeled'] == '1' for r in types.values())), (95, 77))
        for names, family, tolerance in (('SFAG SSFAG PSFAG PSSFAG RSFAG', 'G', 'g6'), ('SFUG', 'G', 'h5'), ('PSFGG PSSFGG', 'G', 'f8'),
                                         ('SFAC', 'C', 'g6'), ('SFCU', 'C', 'h5'), ('PSCGC PSSCGC', 'C', 'f8'), ('SFAH', 'H', 'g6'), ('SFUH', 'H', 'h5'),
                                         ('PSFGH', 'H', 'f8'), ('SFAJ', 'J', 'g6'), ('SFUJ', 'J', 'h5'), ('PSFGJ', 'J', 'f8'), ('SFAA', 'A', 'g6'),
                                         ('SFUE', 'A', 'h5'), ('PSFGA', 'A', 'f8'), ('SFNA', 'NA', 'g6'), ('SFEU', 'NA', 'h5'), ('PSNGA', 'NA', 'f8'),
                                         ('SFAR RSFAR', 'R', 'g6'), ('SFUR', 'R', 'h5'), ('PSFGR PSSFGR', 'R', 'f8')):
            for name in names.split():
                self.assertEqual((types[name]['family'], types[name]['tolerance']), (family, tolerance), name)
        bands = {int(r['key']): r for r in rows('tolerances.csv')}
        found = {d: tuple(None if r[c] == 'NONE' else float(r[c]) for c in ('g6_upper', 'g6_lower', 'h5_upper', 'h5_lower', 'f8_upper', 'f8_lower'))
                 for d, r in bands.items()}
        self.assertEqual(found, BANDS)
        steel = {('g6', 0): '52100 bearing steel', ('g6', 1): '440C stainless steel equivalent', ('f8', 0): '1045 carbon steel equivalent', ('f8', 1): '304 stainless steel'}
        for name, r in types.items():
            if r['modeled'] == '1':
                stainless = name.startswith(('SSF', 'PSS'))
                self.assertEqual(r['material'], steel['f8' if r['tolerance'] == 'f8' else 'g6', stainless], name)
                self.assertEqual(r['finish'], {'P': 'hard chrome', 'R': 'low temperature black chrome'}.get(name[0], 'none'), name)

    def test_threads_limits_and_lkc_bands(self):
        self.assertEqual({int(r['key']): (float(r['pitch']), float(r['pilot'])) for r in rows('threads.csv')}, DRILLS)
        self.assertEqual({r['key']: r['value'] for r in rows('rules.csv')},
                         {'step_min': '2', 'step_wall': '3', 'thread_depth': '2', 'n_length': '3', 'lkc_step': '2', 'black_d_max': '30', 'black_l_max': '500',
                          'concentricity': '0.1', 'perpendicularity': '0.2', 'pilot_depth': '2.5', 'pilot_margin': '4',
                          'step_chamfer': '0.2', 'step_chamfer_gap': '4'})
        for r in rows('sizes.csv'):
            d = int(r['key'].lstrip('ONEBTHD'))
            self.assertEqual((r['r_max'], r['c_max']), ('0.3' if d <= 30 else '0.5', '0.5' if d <= 18 else '1'), r['key'])
        for r in rows('grooves.csv'):
            d = int(r['key'])
            self.assertEqual((r['ring'], r['c_max']), (f'NETW_{d - 1}' if d <= 8 else f'STW_{d}', '0.5' if d <= 18 else '1'))
        for length, band in (('199.9', .03), ('200', .05), ('499.9', .05), ('500', .1)):
            code = f'SFAG20-{length}-F25-P16-M10-LKC'
            design, got = reply(code)
            found = GENERATOR.module('check').evaluate(GENERATOR.parse(code), *build(design, got['parameters']))
            self.assertEqual([r[4] for r in found.rows if r[1] == 'L (LKC)'], [f'+-{band:g}'], code)


class Offered(unittest.TestCase):
    """Every accepted value is printed, and every printed value is accepted unless the README names the reason."""

    def test_diameter_p_and_threads(self):
        for row in one_of_each_kind():
            typ, family, g6 = row['key'], row['family'], row['tolerance'] == 'g6'
            if row['modeled'] != '1' or family == 'R':
                continue
            order = FAMILY[family]
            for d in range(1, 56):
                size = PRINTED.get(d)
                if size is None or (typ.startswith('RSF') and d > 30):
                    self.assertIsNone(answer(f'{typ}{d}-300' + ''.join({'P': '-P20', 'M': '-M8', 'N': '-N8'}.get(c, f'-{c}20') for c in order))[0])
                    continue
                low, high, ms, ns = size[2] if g6 else size[3], size[4], size[6].split(), size[7].split()
                for p in range(low - 2, high + 3):
                    for m in (['3', '4', '5', '6', '7', '8', '10', '12', '14', '16', '20', '24', '30'] if 'M' in order else ['0']):
                        n = '10' if '10' in ns else ns[-1]
                        code = f'{typ}{d}-300' + ''.join({'P': f'-P{p}', 'M': f'-M{m}', 'N': f'-N{n}'}.get(c, f'-{c}8') for c in order)
                        good = low <= p <= high and ('M' not in order or m in ms and int(m) + 3 <= p)
                        self.assertEqual(answer(code)[0] is not None, good, code)
                if 'N' in order:
                    for n in range(1, 34):
                        code = f'{typ}{d}-300' + ''.join({'P': f'-P{high}', 'M': '-M' + ms[0], 'N': f'-N{n}'}.get(c, f'-{c}8') for c in order)
                        good = str(n) in ns and (g6 or n != 3 or d not in (12, 13, 15))
                        self.assertEqual(answer(code)[0] is not None, good, code)

    def test_step_lengths_l_and_y(self):
        for row in rows('types.csv'):
            typ, family = row['key'], row['family']
            if row['modeled'] != '1' or family == 'R':
                continue
            order = FAMILY[family]
            for d, size in PRINTED.items():
                if typ.startswith('RSF') and d > 30:
                    continue
                factor = size[5] if row['tolerance'] == 'g6' else 4
                most = 500 if typ.startswith('RSF') else size[1] if 'T' in order else size[0]
                p, m, n = size[4], size[6].split()[0], size[7].split()[1]

                def code(length, f=2, t=2, tail=''):
                    text = {'F': f, 'P': p, 'M': m, 'T': t, 'N': n}
                    return f'{typ}{d}-{length}' + ''.join(f'-{c}{text[c]}' for c in order) + tail
                for f, good in ((1, 0), (2, 1), (factor * p, 1), (factor * p + 1, 0)):
                    self.assertEqual(answer(code(300, f=f))[0] is not None, bool(good), code(300, f=f))
                    if 'T' in order:
                        self.assertEqual(answer(code(300, t=f))[0] is not None, bool(good), code(300, t=f))
                for length, good in ((24, 0), (most, 1), (most + 1, 0), ('300.5', 0)):
                    self.assertEqual(answer(code(length))[0] is not None, bool(good), code(length))
                if most != 500:                                     # F 1 mm longer passes Y
                    self.assertIn('the overall length Y', answer(code(most, f=3))[1])
                loose = d - p > 2
                self.assertEqual(answer(code('300.5', tail='-LKC'))[0] is not None, loose, code('300.5', tail='-LKC'))
                self.assertIsNone(answer(code('300.55', tail='-LKC'))[0])

    def test_grooved_lengths(self):
        for row in rows('types.csv'):
            if row['family'] != 'R':
                continue
            typ = row['key']
            for d in range(1, 56):
                size = GROOVES.get(d)
                if size is None or row['tolerance'] == 'f8' and d < 6:
                    self.assertIsNone(answer(f'{typ}{d}-100')[0], (typ, d))
                    continue
                low, high = int(size[0]), min(int(size[1]), 500 if typ == 'RSFAR' else 9999)
                for length, good in ((low - 1, 0), (low, 1), (high, 1), (high + 1, 0), (f'{low}.5', 0)):
                    for tail in ('', '-NWC'):
                        self.assertEqual(answer(f'{typ}{d}-{length}{tail}')[0] is not None, bool(good), f'{typ}{d}-{length}{tail}')


class Readers(unittest.TestCase):
    def same(self, code):
        part, message = answer(code)
        design, said = rhai_reader.read(GEN, code)
        self.assertEqual((part is not None, message), (design is not None, said), code)
        return part

    def test_codes_file(self):
        accepted = set()
        for line in (GEN / 'codes.txt').read_text().splitlines():
            code, _, note = line.partition('#')
            code = code.strip()
            if not code:
                continue
            with self.subTest(code=code):
                part = self.same(code.lstrip('!'))
                if code[0] == '!':
                    self.assertEqual(answer(code[1:])[1], note.strip())
                else:
                    self.assertEqual(part.code, code)
                    accepted.add((part.part_type, part.d))
                    design, got = reply(code)
                    self.assertEqual(got['properties']['part_number'], code)
                    reader = rhai_reader.readers(GEN)[design]
                    values = {k: v if k in ('part_type', 'alts') else float(v)
                              for k, v in reader.call('fields', got['configuration'], got['parameters']).items()}
                    self.assertEqual(reader.templates.print(values, 0), code)
        types = {r['key'] for r in rows('types.csv') if r['modeled'] == '1'}
        self.assertEqual({t for t, _ in accepted}, types)

    def test_both_readings_agree_on_every_type_and_size(self):
        whole = [row['key'] for row in one_of_each_kind()]
        for row in rows('types.csv'):
            typ, order = row['key'], FAMILY.get(row['family'])
            sizes = (3, 5, 6, 7, 20, 30, 35) if order is None else (7, 12, 20, 35)
            for d in sizes if typ in whole else (20, 35):
                if order is None:
                    codes = [f'{typ}{d}-{tail}' for tail in ('9', '20', '500', '501', '1200', '100.5', '100-NWC', '100-NWC-NWC', '100-LKC', '100NWC')]
                else:
                    codes = []
                    for change in ({}, {'P': 4}, {'P': 99}, {'M': 3}, {'M': 7}, {'M': 16}, {'N': 3}, {'N': 7}, {'F': 1}, {'F': 41}, {'F': 999}, {'T': 1}, {'T': 999}):
                        text = {'F': 25, 'P': 10, 'M': 5, 'T': 20, 'N': 6, **change}
                        codes.append(f'{typ}{d}-400' + ''.join(f'-{c}{text[c]}' for c in order))
                    body = ''.join(f'-{c}{v}' for c, v in zip('FPMTN', (25, 10, 5, 20, 6)) if c in order)
                    codes += [f'{typ}{d}-{length}{body}{tail}' for length, tail in (('24', ''), ('25', ''), ('501', ''), ('1390', ''), ('1500', ''), ('100.5', ''),
                              ('100.5', '-LKC'), ('100', '-LKC-LKC'), ('100', '-FC5'), ('100', '-T5'), ('100', 'LKC'), ('100', '-'))]
                    codes += [f'{typ}{d}400{body}', f'{typ}{d}-400', f'{typ}{d}-400{body[:-1]}']
                for code in codes if typ in whole else codes[::5]:
                    self.same(code)

    def test_shapes_the_page_leaves_open(self):
        for code, words in (('SFAG8-25-F2-P6-M3', None),
                            ('SFAH50-30-F20-P40-M20-T20', 'must hold every thread at twice its size'),
                            ('SFAH50-50-F20-P40-M20-T20', 'the tap pilot holes would go through'),
                            ('SFAG50-30-F20-P40-M20', 'the tap pilot holes would go through'),
                            ('SFAA50-60-F20-P40-M16-N16', 'the smaller thread may be shorter'),
                            ('SFAA50-69-F20-P40-M16-N16', None),
                            ('SFAA50-68-F20-P40-M16-N16', 'the smaller thread may be shorter'),
                            ('SFNA50-60-F20-P40-N24', 'needs L of 72 or more'),
                            ('SFAA50-40-F60-P40-M16-N20', 'would run into the step'),
                            ('PSFGA50-60-F25-P11-M6-N24', 'would run into the step'), ('PSFGA50-61-F25-P11-M6-N24', None)):
            with self.subTest(code=code):
                part = self.same(code)
                message = answer(code)[1]
                self.assertEqual(part is None, words is not None, message)
                if words:
                    self.assertIn(words, message)

    def test_the_stepped_readers_share_their_rules(self):
        texts = [(GEN / 'parametric' / d / 'generator.rhai').read_text() for d in STEPPED + ('ring-groove',)]
        rules = {t.split('// ---- End of the shared rules. ----')[0] for t in texts[:3]}
        self.assertEqual(len(rules), 1)
        hyphens = {re.search('// ---- A code that lacks.*?// ---- End of the missing hyphen. ----', t, re.S)[0] for t in texts}
        self.assertEqual(len(hyphens), 1)

    def test_threads_start_beyond_every_sold_length(self):
        """SolidCraft starts a thread at the bore end nearest to `from`; a start inside a long step or shaft picks the flat bottom."""
        longest = max(int(r['y_max']) for r in rows('sizes.csv'))
        for design in STEPPED:
            starts = {side: [c['params']['from'][0] for c in recipe(design)
                             if c['command'] == 'solid.thread' and c['params']['name'].startswith('Tap' + side)] for side in 'LR'}
            self.assertLess(max(starts['L']), -longest, design)
            if starts['R']:
                self.assertGreater(min(starts['R']), longest, design)

    def test_the_step_chamfer_limit_is_recorded_for_a_small_step(self):
        row = 'stepped section chamfer C, at most'
        for code, printed in (('SFAA20-400-F25-P16-M10-N10', True), ('SFNA20-400-F25-P16-N10', True),
                              ('SFAA20-400-F25-P15-M10-N10', False), ('SFAG20-400-F25-P16-M10', False)):
            design, got = reply(code)
            names = {r[1] for r in GENERATOR.module('check').evaluate(GENERATOR.parse(code), *build(design, got['parameters'])).rows}
            self.assertEqual(row in names, printed, code)

    def test_a_long_step_keeps_its_thread_at_the_shaft_end(self):
        for code in ('SFAG50-400-F112-P40-M10', 'SFAG50-400-F150-P40-M10', 'SFAG50-400-F188-P47-M10'):
            design, got = reply(code)
            self.assertEqual(failed(code, design, got['parameters']), set(), code)
        # The former start point, x = -100, put the thread of a long step on the flat bottom of its bore; the check says so.
        for code, wrong in (('SFAG50-400-F112-P40-M10', False), ('SFAG50-400-F150-P40-M10', True), ('SFAG50-400-F188-P47-M10', True)):
            design, got = reply(code)
            measured = build(design, got['parameters'], left_from=-100)
            found = GENERATOR.module('check').evaluate(GENERATOR.parse(code), *measured)
            names = {r[1] for r in found.rows if not r[0]}
            self.assertEqual('left M10 thread starts at the end face' in names, wrong, (code, names))

    def test_static_rules_and_budgets(self):
        for design in STEPPED + ('ring-groove',):
            folder = GEN / 'parametric' / design
            self.assertEqual(rhai_static.check((folder / 'generator.rhai').read_text()), [], design)
            self.assertEqual(recipe_static.check(folder), [], design)
        for code in ('SFAH20-1000-F25-P16-M10-T20LKC-LKC-LKC-LKC-LKC-LKC', 'SFAA201000-F25-P16-M10-N10-LKC', 'SFAR201000-NWC-NWC-NWC-NWC'):
            for name, reader in rhai_reader.readers(GEN).items():
                reader.parse(code)
                self.assertLess(reader.operations, 50_000, name)


class Features(unittest.TestCase):
    def test_every_accepted_code_passes_the_check(self):
        for code in SAMPLES + tuple(c.code for c in GENERATOR.codes() if c.valid):
            with self.subTest(code=code):
                design, got = reply(code)
                self.assertEqual(failed(code, design, got['parameters']), set())

    def test_each_letter_drives_its_own_feature(self):
        """One value of the reader's answer changed: the row of that letter fails, and no row of another letter does
        (a bore and its thread move with their end face)."""
        alone = {'step_f': ('F left', 'left ', 'overall', 'volume'), 'step_t': ('T right', 'right ', 'overall', 'volume'),
                 'step_d': ('P ', 'left end face', 'right end face', 'volume'), 'length': ('L ', 'right ', 'overall', 'volume'),
                 'end_n': ('N ', 'left end', 'overall', 'volume'), 'groove_m': ('M ', 'volume'), 'root_d': ('d ', 'groove walls', 'volume')}
        named = {'step_f': 'F left step length', 'step_t': 'T right step length', 'step_d': 'P left step diameter', 'length': 'L nominal',
                 'end_n': 'N left, end face to inner groove wall', 'groove_m': 'M left groove width', 'root_d': 'd left groove root diameter',
                 'diameter': 'D diameter (Y)'}
        for code in SAMPLES:
            design, got = reply(code)
            for name, row in named.items():
                if name not in got['parameters']:
                    continue
                with self.subTest(code=code, parameter=name):
                    change = .05 if name in ('groove_m', 'root_d') else .5
                    wrong = failed(code, design, {**got['parameters'], name: float(got['parameters'][name]) + change})
                    self.assertIn(row, wrong)
                    if name in alone:
                        self.assertEqual({w for w in wrong if not w.startswith(alone[name])}, set())

    def test_wrong_threads_and_bores_fail(self):
        for code, name, row in (('SFAG20-400-F25-P16-M10', 'tap_m', 'left M10 thread starts at the end face'),
                                ('SFAH20-400-F25-P16-M10-T20', 'tap_m', 'right M10 thread starts at the end face'),
                                ('SFAA20-400-F30-P16-M10-N12', 'tap_n', 'right N12 thread starts at the end face'),
                                ('SFNA20-400-F25-P15-N10', 'tap_n', 'right N10 thread starts at the end face')):
            design, got = reply(code)
            for value in (8, 0):
                self.assertIn(row, failed(code, design, {**got['parameters'], name: value}), (code, value))
        design, got = reply('SFAH20-400-F25-P16-M10-T20')
        for name in ('pilot_l', 'pilot_r'):
            self.assertIn('volume', failed('SFAH20-400-F25-P16-M10-T20', design, {**got['parameters'], name: 30}))

    def test_swapped_ends_fail(self):
        code = 'SFAH20-400-F25-P16-M10-T20'
        design, got = reply(code)
        self.assertIn('T right step length', failed(code, design, {**got['parameters'], 'step_f': 20, 'step_t': 25}))
        code = 'SFAA20-400-F30-P16-M10-N12'
        design, got = reply(code)
        self.assertIn('left M10 thread starts at the end face', failed(code, design, {**got['parameters'], 'tap_m': 12, 'tap_n': 10}))

    def test_l_of_a_grooved_shaft_is_not_the_overall_length(self):
        code = 'SFAR20-300'
        design, got = reply(code)
        self.assertIn('L nominal', failed(code, design, {**got['parameters'], 'length': 300 - 2 * GROOVES[20][2]}))
        part = GENERATOR.parse(code)
        self.assertEqual(part.x_max - part.x_min, 300 + 2 * GROOVES[20][2])
        self.assertEqual(GENERATOR.parse(code + '-NWC').x_max, 300)
        self.assertTrue(failed(code + '-NWC', design, {**got['parameters']}))
        self.assertTrue(failed(code, design, {**got['parameters'], 'right_groove': 0}))

    def test_configuration_rows(self):
        for design in STEPPED + ('ring-groove',):
            made = {c['params']['name']: c['params']['values'] for c in recipe(design) if c['command'] == 'config.row'}
            self.assertEqual(set(made), {str(d) for d in (GROOVES if design == 'ring-groove' else PRINTED)})
            for d, values in made.items():
                with self.subTest(design=design, row=d):
                    set_to = {k[6:]: float(v) for k, v in values.items() if k.startswith('param:')}
                    self.assertEqual(set_to['diameter'], float(d))
                    if design == 'ring-groove':
                        self.assertEqual((set_to['end_n'], set_to['groove_m'], set_to['root_d']), (GROOVES[int(d)][2], GROOVES[int(d)][3], GROOVES[int(d)][5]))
                    off = {k[9:] for k, v in values.items() if k.startswith('suppress:') and v}
                    self.assertEqual(off, suppressed(design, set_to))

    def test_thread_faces_lie_on_their_bores(self):
        for design in STEPPED:
            seed = {c['params']['name']: float(c['params']['expression']) for c in recipe(design)
                    if c['command'] == 'parameters.add' and c['params']['unit'] != 'text'}
            pilots = {c['params']['name']: c['params'] for c in recipe(design) if c['command'] == 'solid.cylinder'}
            drills = {r['key']: float(r['pilot']) for r in rows('threads.csv')}
            for c in recipe(design):
                if c['command'] != 'solid.thread':
                    continue
                p = c['params']
                size = re.search('[0-9]+', p['name'])[0]
                bore = pilots[p['name'].replace('Tap', 'Pilot')]
                base = number(bore['base'][0], seed)
                self.assertEqual((p['designation'], p['length'], float(bore['diameter'])), ('M' + size, 2.0 * int(size), drills[size]))
                point = p['faces'][0]['point']
                self.assertEqual((point[1], p['from'][1]), (drills[size] / 2,) * 2)
                self.assertTrue(base < point[0] < base + number(bore['height'], seed))
                seed_end = base + 1 if p['name'].startswith('TapL') else base + number(bore['height'], seed) - 1
                self.assertAlmostEqual(abs(point[0] - seed_end), .5)


if __name__ == '__main__':
    unittest.main()
