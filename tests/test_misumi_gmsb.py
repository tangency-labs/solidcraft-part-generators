import copy
import csv
import dataclasses
import importlib.util
import json
import re
import sys
import tomllib
import unittest
from math import pi, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402
from runtime import rhai_static  # noqa: E402

GEN = ROOT / 'vendors/misumi/gmsb/shoulder-screw'
spec = importlib.util.spec_from_file_location('gmsb_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['gmsb_src'] = package
spec.loader.exec_module(package)
from gmsb_src import catalogue, check  # noqa: E402


def lines():
    return [line for line in (GEN / 'codes.txt').read_text().splitlines() if line and line[0] != '#']


OFFERED = [line for line in lines() if line[0] != '!']
REFUSED = dict(line[1:].split('  # ', 1) for line in lines() if line[0] == '!')
READERS = rhai_reader.readers(GEN)


def rows(name):
    with (GEN / 'data' / (name + '.csv')).open(newline='') as stream:
        return {row['key']: row for row in csv.DictReader(stream)}


def rhai(code):
    """(the accepting design or None, its reply or the refusal), as rhai_reader.read gives it, with the readers loaded once."""
    accepted, refused = {}, []
    for name, reader in READERS.items():
        got = reader.parse(code)
        if got is not None:
            if got[1] is None:
                accepted[name] = got[0]
            else:
                refused.append(got[1])
    if len(accepted) > 1:
        raise AssertionError(f'{code}: accepted by {list(accepted)}')
    if accepted:
        return next(iter(accepted.items()))
    own = [m for m in refused if not (m.startswith('`') and m.endswith(' ordering code'))]
    return None, (own or refused or ['no template'])[0]


def refusal(code):
    try:
        catalogue.parse(code)
    except ValueError as error:
        return str(error)
    raise AssertionError(code + ' is accepted')


class Data(unittest.TestCase):
    """Cells read off the page image, typed here again and not taken from data/."""

    def test_size_tables(self):
        sizes = rows('sizes')
        self.assertEqual(len(sizes), 5 + 8 + 8 + 8 + 3)

        def column(family, name):
            return ' '.join(r[name] for r in sizes.values() if r['family'] == family)
        self.assertEqual(column('GMSB', 'D'), '4 5 6 8 10')
        self.assertEqual(column('GMSB', 'A'), '6.5 8 9 13 16')
        self.assertEqual(column('GMSB', 'B'), '2.5 2.5 3 5 6')
        self.assertEqual(column('GMSB', 'C'), '1.6 1.6 2 3 4')
        self.assertEqual(column('GMSB', 'E'), '3 3.5 4 6 8')
        self.assertEqual(column('GMSB', 'F'), '5 6 7 9 12')
        self.assertEqual(column('GMSB', 'M'), '2.5 3 4 6 8')
        self.assertEqual(column('GDMSB', 'D'), '4 4.5 5 5.5 6 6.5 8 10')
        self.assertEqual(column('GDMSB', 'A'), '7 7 9 9 10 10 13 16')
        self.assertEqual(column('GDMSB', 'E'), '3 3 3.5 3.5 4 4 6 8')
        self.assertEqual(column('GDMSB', 'T'), '4.5 4.5 5.5 5.5 6.5 6.5 8.7 10.8')
        self.assertEqual(column('GDMSB', 'lf_max'), '46 46 47 47 59 59 70 72')
        self.assertEqual(column('GDMSB', 'f_max'), '9 9 12 12 15 15 18 24')
        self.assertEqual(column('LMSB', 'F'), '5 6 6 6 7 9 9 12')
        for family in ('LMSB', 'FMSB'):
            self.assertEqual(column(family, 'A'), '6.5 7 8 9 9 10 13 16')
            self.assertEqual(column(family, 'B'), '2.5 2.5 2.5 3 3 4 5 6')
            self.assertEqual(column(family, 'C'), '1.6 1.6 1.6 2.2 2 2.5 3 4')
            self.assertEqual(column(family, 'E'), '2 2 2 2.5 2.5 3 4 5')
            self.assertEqual(column(family, 'M'), '2.5 3 3 4 4 5 6 8')
            self.assertEqual(column(family, 'T'), '4.5 5.0 5.5 6.0 6.5 7.0 8.7 10.8')
        self.assertEqual(column('FMSB', 'lf_max'), '45 46 46 47 47 59 70 72')
        self.assertEqual([column('MSBY', c) for c in 'DAEFM'], ['6 8 10', '24 30 36', '7 8 10', '7 9 12', '4 6 8'])

    def test_limits_change_after_d6(self):
        for row in rows('sizes').values():
            small = float(row['D']) <= 6
            for name, low, high in (('g6', ('-0.004', '-0.012'), ('-0.005', '-0.014')), ('h7', ('0', '-0.012'), ('0', '-0.015')),
                                    ('e9', ('-0.020', '-0.050'), ('-0.025', '-0.061'))):
                printed = name == 'e9' and row['family'] in ('LMSB', 'FMSB', 'MSBY') or name != 'e9' and row['family'] != 'MSBY'
                want = ('', '') if not printed else low if small else high
                self.assertEqual((row[name + '_upper'], row[name + '_lower']), want, row['key'] + name)

    def test_threads_of_each_d(self):
        self.assertEqual({d: catalogue.thread_sizes(d) for d in ('4', '4.5', '5', '5.5', '6', '6.5', '8', '10')},
                         {'4': ['3', '4'], '4.5': ['3', '4'], '5': ['3', '4', '5'], '5.5': ['3', '4', '5'], '6': ['4', '5', '6'],
                          '6.5': ['4', '5', '6'], '8': ['5', '6', '8'], '10': ['6', '8', '10']})
        self.assertEqual({m: float(p) for m, p in catalogue.pitches().items()},
                         {'2.5': .45, '3': .5, '4': .7, '5': .8, '6': 1, '8': 1.25, '10': 1.5})
        self.assertEqual(set(catalogue._load('config-threads.csv')), {f"{r['size']}-{r['M']}" for r in rows('config-threads').values()})

    def test_lengths_of_each_type(self):
        def last(typ):
            return ' '.join((catalogue.lengths(typ, d) or ['-'])[-1] for d in ('4', '4.5', '5', '5.5', '6', '6.5', '8', '10'))
        self.assertEqual(last('GMSB'), '30 - 30 - 40 - 45 60')
        self.assertEqual(last('SGMSB'), '20 - 20 - 40 - 45 60')
        self.assertEqual(last('MSBH'), '- - 20 - 25 - 30 35')
        self.assertEqual(last('SHMSB'), '20 - 20 - 25 - 30 -')
        for typ in ('LMSB', 'LSMSB'):
            self.assertEqual(last(typ), '20 40 25 40 25 40 40 40')
        for typ in ('LMSBG', 'LSMSBG', 'LMSBH', 'LSMSBH'):
            self.assertEqual(last(typ), '20 20 25 25 25 25 25 25')
        self.assertEqual([catalogue.lengths('MSBY', d) for d in ('6', '8', '10')], [['15', '20'], ['25', '30', '35', '40'], ['25', '30', '35', '40']])

    def test_every_row_cites_the_page(self):
        for name in ('types', 'sizes', 'lengths', 'config-threads', 'not-available', 'drawing'):
            for row in rows(name).values():
                self.assertTrue(row['source'] == 'S1' and row['page'] and row['status'] in ('published', 'labelled'), f'{name} {row}')


class Codes(unittest.TestCase):
    def same(self, code):
        part = catalogue.parse(code)
        design, reply = rhai(code)
        self.assertEqual(design, part.design, f'{code}: {reply}')
        params, props = reply['parameters'], reply['properties']
        self.assertEqual((props['part_number'], reply['configuration']), (part.code, part.row), code)
        self.assertEqual((float(params['len_l']), float(params['f_len'])), (part.L, part.F), code)
        self.assertEqual(props['thread_size'], f'M{part.M:g} x {catalogue.pitches()[format(part.M, "g")]}', code)
        self.assertEqual(props['material'], part.material, code)
        self.assertTrue(props['shoulder_tolerance'].startswith(part.tolerance + ' ('), code)
        upper, lower = map(float, re.search(r'\((\S+)/(\S+) mm\)', props['shoulder_tolerance']).groups())
        self.assertEqual((upper, lower), (part.D_upper, part.D_lower), code)
        self.assertEqual(props.get('identification', ''), part.identification, code)

    def test_every_offered_code_in_both_readers(self):
        self.assertGreater(len(OFFERED), 60)
        for code in OFFERED:
            self.same(code)

    def test_every_type_and_every_configuration_row_has_a_code(self):
        parts = [catalogue.parse(code) for code in OFFERED]
        self.assertEqual({p.part_type for p in parts}, set(catalogue.TYPES))
        want = {k for k, r in catalogue.SIZES.items() if r['family'] != 'GDMSB'} | set(catalogue.THREADS)
        self.assertEqual({p.row for p in parts}, want)

    def test_every_refused_code_has_the_same_words_in_both_readers_and_in_the_list(self):
        for code, words in REFUSED.items():
            self.assertEqual((refusal(code), rhai(code)), (words, (None, words)), code)

    def test_a_named_near_code_is_a_real_one(self):
        named = 0
        for message in REFUSED.values():
            for code in re.findall(r'(?:did you mean|nearest offered code is) ([A-Z][A-Z0-9.\-]+)', message):
                catalogue.parse(code)
                named += 1
        self.assertGreater(named, 10)

    def test_l_is_the_shoulder_only_and_the_fields_are_not_mixed_up(self):
        part = catalogue.parse('HDSMSB6.5-30-F12-M5')
        self.assertEqual((part.D, part.L, part.F, part.M, part.E, part.A, part.B, part.C), (6.5, 30, 12, 5, 4, 10, 3, 2))
        part = catalogue.parse('FMSB4.5-30.5-4')
        self.assertEqual((part.D, part.L, part.F, part.M, part.tolerance), (4.5, 30.5, 4, 3, 'e9'))
        self.assertEqual(catalogue.parse('fmsb4.5-30.0-4').code, 'FMSB4.5-30-4')
        for code in ('GMSB-4-10', 'gmsb 4-10'):                # SolidCraft takes one separator after the type
            self.assertEqual(catalogue.parse(code).code, 'GMSB4-10')
            self.assertEqual(rhai(code)[1]['properties']['part_number'], 'GMSB4-10')
        self.assertEqual(catalogue.parse('GDMSB6-30.0-F12.0-M6').code, 'GDMSB6-30-F12-M6')

    def test_g6_and_h7_have_their_own_marks(self):
        marks = {t: catalogue.TYPES[t]['identification'] for t in catalogue.TYPES}
        self.assertEqual({marks[t] for t in ('GMSB', 'SGMSB')}, {'a line around the head'})
        self.assertEqual({marks[t] for t in ('MSBH', 'SHMSB')}, {'a ring on the end face of the head'})
        # p.2415 prints the number of the mark for each tolerance and does not say whether it is stamped or counted in dots
        self.assertEqual([marks[t] for t in ('LMSB', 'LMSBG', 'LMSBH')], [f'identification mark {n} on the head' for n in (0, 1, 2)])

    def test_the_readers_agree_at_every_edge(self):
        codes = []
        for typ, kind in catalogue.TYPES.items():
            for d in ('4', '4.5', '5.5', '6', '8', '10', '7'):
                if kind['family'] in catalogue.LISTED:
                    codes += [f'{typ}{d}-{length}' for length in ('10', '20', '25', '30', '40', '60', '5')]
                    continue
                row = catalogue.SIZES.get(f"{kind['family']}-{d}", catalogue.SIZES[kind['family'] + '-6'])
                low, high = catalogue.f_range(kind['family'], row['D'])
                most = int(row['lf_max'])
                for length in ('9.9', '10', row['l_max'], row['l_max'] + '.1', str(most - high), f'{most - high}.1'):
                    for f in (str(low), f'{low}.5', str(high), str(high + 1), str(low - 1)):
                        codes += [f'{typ}{d}-{length}-F{f}-M{m}' for m in ('4', d)] if kind['family'] == 'GDMSB' else [f'{typ}{d}-{length}-{f}']
        for code in codes:
            try:
                catalogue.parse(code)
            except ValueError as error:
                self.assertEqual(rhai(code), (None, str(error)), code)
            else:
                self.same(code)

    def test_malformed_codes_have_the_same_words(self):
        for code in ('GMSB', 'GMSB4', 'GMSB04-10', 'GMSB4-010', 'GMSB4-10-', 'GMSB4--10', 'GMSB4.55-10', 'LMSB4.510', 'GMSB6-12-F7-M4',
                     'GDMSB6-30', 'GDMSB6-30-M4-F7', 'GDMSB6-30-F7', 'GDMSB630-F7-M4', 'GDMSB6-30-F7M4', 'GDMSB6-30-F07-M4', 'GDMSB6-30-F7-M4.0',
                     'FMSB4-20', 'FMSB420-5', 'FMSB4-20-5-M3', 'FMSB4-20-M5', 'MSBY8', 'MSBY825', 'MSBY8-25.0', 'MSBYH8-25', 'LMSBX4-10', 'GMSB4-1O'):
            design, answer = rhai(code)
            self.assertIsNone(design, code)
            if answer != 'no template':
                self.assertEqual(answer, refusal(code), code)
            else:
                refusal(code)

    def test_types_the_page_does_not_have(self):
        for code in ('MSB6-20', 'GMSBH6-20', 'HMSB6-20', 'SMSBH6-20', 'LMSBE6-20', 'SMSBY6-20', 'GDMSBH6-20-F7-M4'):
            self.assertIn('ordering code', refusal(code))
            self.assertIsNone(rhai(code)[0], code)


def model(part):
    """The measurement, faces and threads of a right solid."""
    def face(normal, centroid, area):
        return {'surface_type': 'plane', 'plane_normal': normal, 'centroid': centroid, 'area': area}

    faces = [face([sign, 0, 0], [x, 0, 0], area) for sign, x, area, _ in check.planes(part)]
    faces += [face([0, y, z], [0, y * distance, z * distance], area) for (y, z), (distance, area) in check.side_faces(part).items()]
    faces += [{'surface_type': 'cylinder', 'plane_normal': [0, 1, 0], 'centroid': [0, 0, 0], 'area': 1,
               'cylinder': {'radius': d / 2, 'axis': [1, 0, 0], 'origin': [0, 0, 0]}} for d in check.diameters(part).values()]
    measurement = {'bodies': [{'closed': True, 'volume_mm3': check.volume(part),
                               'bbox': {'min': [-part.E, -part.A / 2, -part.A / 2], 'max': [part.L + part.F, part.A / 2, part.A / 2]}}]}
    threads = [{'designation': f'M{part.M:g}', 'axis': [-1, 0, 0], 'axis_point': [0, 0, 0], 'start': -(part.L + part.F), 'end': -part.L}]
    return measurement, faces, threads


def failed(part, solid):
    return [row[1] for row in check.evaluate(part, *solid).rows if row[0] is False]


SAMPLES = ('GMSB8-30', 'HDSMSB6.5-30-F12-M5', 'GDMSB6-30-F12-M6', 'LMSB5.5-20', 'FMSB4.5-30.5-4', 'MSBY8-25')


class Checker(unittest.TestCase):
    def test_the_right_solid_passes(self):
        for code in OFFERED:
            part = catalogue.parse(code)
            self.assertEqual(failed(part, model(part)), [], code)

    def test_areas_and_volume_worked_by_hand(self):
        found = {(s, x): a for s, x, a, _ in check.planes(catalogue.parse('GMSB6-20'))}       # A9 B3 C2 E4 F7 M4
        self.assertAlmostEqual(found[-1, -4], pi * 4.5 ** 2 - sqrt(3) / 2 * 9)
        self.assertAlmostEqual(found[-1, -2], sqrt(3) / 2 * 9)
        self.assertAlmostEqual(found[1, 0], pi * (4.5 ** 2 - 3 ** 2))
        self.assertAlmostEqual(found[1, 20], pi * (3 ** 2 - 2 ** 2))
        self.assertAlmostEqual(found[1, 27], pi * 2 ** 2)
        self.assertAlmostEqual(check.volume(catalogue.parse('GMSB6-20')), pi * (81 / 4 * 4 + 9 * 20 + 4 * 7) - sqrt(3) / 2 * 9 * 2)
        found = {(s, x): a for s, x, a, _ in check.planes(catalogue.parse('MSBY8-25'))}       # A30 E8 F9 M6, collar 12 x 2
        self.assertEqual([round(x, 3) for _, x in found], [-8, -2, 0, 25, 34])
        self.assertAlmostEqual(found[1, -2], pi * (15 ** 2 - 6 ** 2))
        self.assertAlmostEqual(found[1, 0], pi * (6 ** 2 - 4 ** 2))
        # M = D: no face at L
        self.assertEqual([x for _, x, _, _ in check.planes(catalogue.parse('GDMSB6-30-F12-M6'))], [-4, -2, 0, 42])

    def test_swapped_letters_fail(self):
        for code, one, other in (('GMSB8-30', 'E', 'C'), ('GMSB8-30', 'E', 'F'), ('GMSB8-30', 'L', 'F'), ('GMSB8-30', 'D', 'A'), ('GMSB8-30', 'D', 'M'),
                                 ('GMSB8-30', 'B', 'C'), ('GMSB8-30', 'B', 'M'), ('LMSB6.5-20', 'F', 'A'), ('MSBY8-25', 'E', 'F'),
                                 ('MSBY8-25', 'collar_w', 'E'), ('MSBY8-25', 'D', 'collar_d'), ('GDMSB6-30-F12-M6', 'L', 'F')):
            part = catalogue.parse(code)
            wrong = dataclasses.replace(part, **{one: getattr(part, other), other: getattr(part, one)})
            self.assertTrue(failed(part, model(wrong)), f'{code}: {one} and {other}')

    def test_every_size_is_measured(self):
        for code in SAMPLES:
            part = catalogue.parse(code)
            for field in ('L', 'E', 'F', 'A', 'B', 'C', 'collar_d', 'collar_w', 'D', 'M'):
                value = getattr(part, field)
                if value is None or part.equal and field in ('D', 'M'):
                    continue
                self.assertTrue(failed(part, model(dataclasses.replace(part, **{field: value + .1}))), f'{code}: {field}')
        part = catalogue.parse('GDMSB6-30-F12-M6')
        self.assertTrue(failed(part, model(dataclasses.replace(part, D=6.1, M=6.1))))

    def test_l_measured_from_the_wrong_end_of_the_head_fails(self):
        part = catalogue.parse('GMSB8-30')
        self.assertTrue(failed(part, model(dataclasses.replace(part, L=part.L - part.E))))
        part = catalogue.parse('MSBY8-25')
        self.assertTrue(failed(part, model(dataclasses.replace(part, L=part.L - part.collar_w))))

    def test_the_mirror_image_fails(self):
        for code in SAMPLES:
            part = catalogue.parse(code)
            measurement, faces, threads = copy.deepcopy(model(part))
            box = measurement['bodies'][0]['bbox']
            box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
            for face in faces:
                face['plane_normal'][0] *= -1
                face['centroid'][0] *= -1
            for thread in threads:
                thread['axis'][0] *= -1
            self.assertTrue(failed(part, (measurement, faces, threads)), code)

    def test_socket_on_the_wrong_side_and_a_turned_hex_fail(self):
        part = catalogue.parse('GMSB8-30')
        measurement, faces, threads = model(part)
        for face in faces:
            normal = face['plane_normal']
            normal[1], normal[2] = normal[2], normal[1]
        self.assertTrue(failed(part, (measurement, faces, threads)))
        measurement, faces, threads = model(part)
        for face in faces:                                     # the floor looks at the thread: a socket cut from the wrong side
            if face['centroid'][0] == -part.E + part.C and face['plane_normal'][0]:
                face['plane_normal'][0] = 1
        self.assertTrue(failed(part, (measurement, faces, threads)))

    def test_threads(self):
        part = catalogue.parse('GDMSB6-30-F12-M6')
        measurement, faces, threads = model(part)
        self.assertTrue(failed(part, (measurement, faces, [])))
        self.assertTrue(failed(part, (measurement, faces, threads * 2)))
        self.assertTrue(failed(part, (measurement, faces, [dict(threads[0], end=0)])), 'thread over the whole shank')
        self.assertTrue(failed(part, (measurement, faces, [dict(threads[0], start=-12, end=0)])), 'thread at the head end')
        self.assertTrue(failed(part, (measurement, faces, [dict(threads[0], designation='M5')])))
        part = catalogue.parse('GMSB8-30')
        measurement, faces, threads = model(part)
        self.assertTrue(failed(part, (measurement, faces, [dict(threads[0], end=-part.L + 2)])), 'thread on the shoulder')

    def test_a_thread_shorter_than_f_fails(self):
        """M not equal to D: the start of the thread is our simplification, a GAP row; M = D: F is the printed effective thread, a PASS row."""
        for code in SAMPLES:
            part = catalogue.parse(code)
            measurement, faces, threads = model(part)
            name = f'M{part.M:g}: ' + ('starts at L' if part.equal else 'runs from the shoulder, over all of F')
            verdict = {row[1]: row[0] for row in check.evaluate(part, measurement, faces, threads).rows}
            self.assertEqual(verdict[name], True if part.equal else 'GAP', code)
            for end in (-(part.L + part.F - .1), -(part.L + 1), -(part.L - 1)):           # the last 0.1 mm at the tip, 1 mm short, on the shoulder
                self.assertEqual(failed(part, (measurement, faces, [dict(threads[0], end=end)])), [name], (code, end))
            self.assertIn(f'M{part.M:g}: ends at the tip, L + F', failed(part, (measurement, faces, [dict(threads[0], start=-(part.L + .1))])), code)

    def test_a_neck_or_a_missing_step_fails(self):
        part = catalogue.parse('GMSB8-30')
        measurement, faces, threads = model(part)
        neck = {'surface_type': 'plane', 'plane_normal': [-1, 0, 0], 'centroid': [32, 0, 0], 'area': 5}
        self.assertTrue(failed(part, (measurement, faces + [neck], threads)))
        equal = catalogue.parse('GDMSB6-30-F12-M6')
        self.assertTrue(failed(equal, model(dataclasses.replace(equal, equal=False))))

    def test_what_is_left_out_is_a_gap_and_never_a_pass(self):
        for code in SAMPLES:
            part = catalogue.parse(code)
            table = check.evaluate(part, *model(part)).rows
            gaps = ' '.join(row[1] for row in table if row[0] == 'GAP')
            for word in ('D limits', 'chamfers', 'knurl' if part.collar_d else 'undercut under the head'):
                self.assertIn(word, gaps, code)
            self.assertEqual('undercut between' in gaps, not part.equal, code)


class Recipes(unittest.TestCase):
    def recipes(self):
        for path in sorted(GEN.glob('parametric/*/*.recipe.json')):
            yield path, json.loads(path.read_text())['commands']

    def test_threads_are_picked_at_their_own_size_row_and_every_change_is_undone(self):
        for path, commands in self.recipes():
            table = {c['params']['name']: {k[6:]: v for k, v in c['params']['values'].items()} for c in commands if c['command'] == 'config.row'}
            values, default, stud, picked = {}, {}, True, []
            for command in commands:
                p = command['params']
                if command['command'] in ('parameters.add', 'parameters.change'):
                    default.setdefault(p['name'], p['expression'])
                    values[p['name']] = p['expression']
                if command['command'] == 'timeline.suppress' and p['feature'] == 'Stud':
                    stud = not p['suppressed']
                if command['command'] != 'solid.thread':
                    continue
                with self.subTest(design=path.parent.name, thread=p['name']):
                    (x, r, z), start = p['faces'][0]['point'], p['from']
                    self.assertTrue(all(isinstance(v, (int, float)) for v in (x, r, z, *start)))
                    self.assertEqual((r, z, start[1:]), (float(values['m_d']) / 2, 0, [r, z]))
                    self.assertGreater(start[0], 60 + 24)                     # beyond the longest part, on the tip side
                    self.assertEqual((p['designation'], p['length']), ('M' + values['m_d'], 'f_len'))
                    self.assertTrue(any(all(values[k] == v for k, v in row.items()) for row in table.values()))
                    whole = values.get('full') == '1'
                    self.assertEqual(stud, not whole)
                    low = 0 if whole else float(values['len_l'])
                    high = float(values['len_l']) + float(values['f_len'])
                    self.assertTrue(low < x < high)
                    self.assertEqual(whole, values['shaft_d'] == values['m_d'])
                picked.append((values.get('shank_thread', '0'), values['stud_thread']))
            self.assertEqual(values, default, path.name)
            self.assertTrue(stud)
            self.assertEqual(len(set(picked)), len(picked))
            self.assertEqual({(r.get('shank_thread', '0'), r['stud_thread']) for r in table.values()}, set(picked), 'each row has its thread')
            self.assertEqual(commands[-1]['command'], 'config.activate')

    def test_rules_turn_on_exactly_one_thread_per_row(self):
        for path, commands in self.recipes():
            rules = next(c['params']['rules'] for c in commands if c['command'] == 'config.rule')
            on = {r['effect']['feature']: r['condition'] for r in rules if r['effect']['value'] is False}
            features = {c['params']['name'] for c in commands if c['command'] == 'solid.thread'}
            for command in commands:
                if command['command'] == 'config.row':
                    row = {k[6:]: v for k, v in command['params']['values'].items()}
                    active = {f for f, c in on.items() if float(row[c['parameter']]) == float(c['expression'])}
                    self.assertEqual(len(active & features), 1, command['params']['name'])
                    if 'full' in row:
                        self.assertEqual('Stud' in active, row['full'] == '0')

    def test_the_collar_is_the_printed_one(self):
        text = (GEN / 'parametric/gmsb-knurled-head/gmsb-knurled-head.recipe.json').read_text()
        self.assertIn('{"name": "collar_w", "expression": "' + catalogue.DRAWING['collar_w'] + '"', text)
        self.assertEqual(catalogue.DRAWING['collar_add'], '4')

    def test_static_budgets_and_names(self):
        for path in GEN.glob('parametric/*/generator.rhai'):
            self.assertEqual(rhai_static.check(path.read_text()), [], path)
        for path in [GEN / 'generator.toml', *GEN.glob('parametric/*/generator.toml')]:
            manifest = tomllib.loads(path.read_text())
            self.assertLessEqual(len(manifest['name']), 128)
            if path.parent != GEN:
                self.assertTrue(manifest['id'].startswith('gmsb-'))


if __name__ == '__main__':
    unittest.main()
