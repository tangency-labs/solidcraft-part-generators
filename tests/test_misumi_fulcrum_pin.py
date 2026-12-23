import copy
import csv
import dataclasses
import importlib.util
import json
import re
import sys
import unittest
from math import pi, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402

GEN = ROOT / 'vendors/misumi/cbd/fulcrum-pin'
spec = importlib.util.spec_from_file_location('cbd_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['cbd_src'] = package
spec.loader.exec_module(package)
from cbd_src import catalogue, check  # noqa: E402


def lines():
    return [line.split()[0] for line in (GEN / 'codes.txt').read_text().splitlines() if line and line[0] != '#']


OFFERED = [c for c in lines() if c[0] != '!']
REFUSED = [c[1:] for c in lines() if c[0] == '!']


def rows(name):
    with (GEN / 'data' / (name + '.csv')).open(newline='') as stream:
        return {row['key']: row for row in csv.DictReader(stream)}


def refusal(code):
    try:
        catalogue.parse(code)
    except ValueError as error:
        return str(error)
    raise AssertionError(code + ' is accepted')


class Data(unittest.TestCase):
    def test_cells_read_off_the_page(self):
        sizes, standard, types = rows('sizes'), rows('standard'), rows('types')
        self.assertEqual((len(sizes), len(standard), len(types)), (8, 18, 27))
        self.assertEqual([sizes['8'][c] for c in ('dia', 'run_l', 'C', 'slot_w', 'slot_h', 'sock_b', 'sock_h1', 'flat_w', 'hex_af')],
                         ['5', '1.4', '1', '1.2', '1.5', '4', '3.5', '10', '13'])
        self.assertEqual([sizes[d]['hex_af'] for d in ('10', '12', '13', '15')], ['17', '19', '19', '19'])
        self.assertEqual([sizes[d]['flat_w'] for d in ('10', '12', '13', '15')], ['13', '14', '15', '17'])
        self.assertEqual([standard[s + '-8']['E'] for s in ('slot', 'socket', 'open')], ['3', '4.5', '4.5'])
        self.assertEqual(standard['slot-6']['lengths'], '2|3|4|5|6|7|8|10')
        self.assertEqual(standard['socket-4']['lengths'], '5|6|7|8')
        self.assertEqual(standard['open-12']['lengths'], '6|7|8|9|10|12|13|15|20')


class Codes(unittest.TestCase):
    def same(self, code):
        part = catalogue.parse(code)
        readers = {name: reader.parse(code) for name, reader in rhai_reader.readers(GEN).items()}
        accepted = {name: got[0] for name, got in readers.items() if got is not None and got[0] is not None}
        self.assertEqual(list(accepted), [part.design], code)
        reply = accepted[part.design]
        params = reply['parameters']
        self.assertEqual(reply['properties']['part_number'], part.code, code)
        self.assertEqual(reply['configuration'], str(part.D), code)
        self.assertEqual((float(params['len_l']), float(params['e_len']), float(params['f_len'])), (part.L, part.E, part.F), code)
        self.assertEqual(params['relief_on'], int(part.relief), code)
        self.assertEqual(None if part.A is None else float(params['head_a']), part.A, code)

    def test_every_offered_code_in_both_readers(self):
        self.assertGreater(len(OFFERED), 80)
        for code in OFFERED:
            self.same(code)

    def test_every_type_and_size_row_has_a_code(self):
        parts = [catalogue.parse(code) for code in OFFERED]
        self.assertEqual({p.part_type for p in parts}, set(catalogue.TYPES))
        self.assertEqual({(p.configurable, p.D) for p in parts if p.configurable}, {(True, int(d)) for d in catalogue.SIZES})
        seen = {(('open' if p.style in ('flats', 'hex') else p.style), p.D) for p in parts if not p.configurable}
        self.assertEqual(seen, {(r['style'], int(r['D'])) for r in catalogue.STANDARD.values()})

    def test_every_refused_code_has_the_same_words_in_both_readers(self):
        for code in REFUSED:
            self.assertEqual(rhai_reader.read(GEN, code), (None, refusal(code)), code)

    def test_each_refusal_gives_its_reason(self):
        for code, words in (('CBD8-11', 'not a listed L of CBD8'), ('CBD5-9', 'not a listed L'), ('CBD6-10-PC', 'PC is an alteration'),
                            ('CBDR13-10', 'lists no D13'), ('FCBDGR13-10.0-A18-E3.0-F8', 'lists no D13'),
                            ('FCBDG6-10.0-A10-E2.5-F6', 'no precision slot type'), ('FCBDBL6-10.0-A10-E2.5-F6', 'takes no A'),
                            ('FCBD6-10.0-A11-E3.0-F6', 'A must be 10 or 12'), ('FCBD6-10.0-A10-E4.1-F6', 'E must be 2.5 to 4.0'),
                            ('FCBDW4-10.0-A6-E2.0-F5', 'F must be 3 to 4'), ('FCBDW6-20.1-A10-E3.0-F6', 'L must be 1.0 to 20.0'),
                            ('FCBDR4-4.9-A6-E4.0-F4', 'L must be 5.0 to 20.0'), ('FCBDR12-5.0-A18-E4.9-F8', 'E + L must be 2 x h1 + 2'),
                            ('FCBD6-10.05-A10-E3.0-F6', 'is ordered as'),
                            ('CBDBLH6-10', 'not a MISUMI fulcrum pin')):
            self.assertIn(words, refusal(code), code)

    def test_the_socket_rule_is_only_for_the_three_types_the_page_names(self):
        # p.955: "For FCBDBR / FCBDBRH / FCBDR, E+L>=2xh1+2". The precision types are not named; h1 = 3.5 at D8.
        for typ in ('FCBDBR', 'FCBDBRH', 'FCBDR'):
            self.assertIn('E + L must be 2 x h1 + 2', refusal(f'{typ}8-5.0-A12-E2.5-F5'), typ)
        for typ in ('FCBDGBR', 'FCBDGR'):
            code = f'{typ}8-5.0-A12-E2.5-F5'
            self.same(code)
            part = catalogue.parse(code)
            # the socket ends 1 mm past the seat, inside the 5 mm shoulder
            self.assertLess(part.h1 - part.E, part.L)
            self.assertEqual(failed(part, model(part)), [], code)

    def test_a_near_code_is_suggested_only_when_it_is_one(self):
        for code, near in (('CBD8-11', 'FCBD8-11.0-A12-E3.0-F10'), ('CBD6-10-PC', 'FCBD6-10.0-A10-E2.5-F8-PC'),
                           ('FCBDBL6-10-A10-E4-F6', 'FCBDBL6-10-E4-F6'), ('CBD610', 'CBD6-10')):
            self.assertIn(f'did you mean {near}?', refusal(code))
            self.assertEqual(rhai_reader.read(GEN, code), (None, refusal(code)))
            catalogue.parse(near)
        # the standard D8 socket head is 4.5 thick, above the configurable 2.5 to 4.0: nothing is suggested
        self.assertNotIn('did you mean', refusal('CBDR8-11'))
        self.assertEqual(rhai_reader.read(GEN, 'CBDR8-11'), (None, refusal('CBDR8-11')))

    def test_the_readers_agree_at_every_edge(self):
        codes = []
        for typ, kind in catalogue.TYPES.items():
            for d, s in catalogue.SIZES.items():
                if kind['form'] == 'standard':
                    codes += [f'{typ}{d}-{length}' for length in (1, 2, 5, 9, 11, 13, 20)]
                    continue
                head = '' if kind['style'] == 'hex' else '-A' + s['a_list'].split('|')[0]
                for length in ('0.9', '1', '4.9', '5.0', '20', '20.1'):
                    for e in (s['e_min'], s['e_max']):
                        codes.append(f'{typ}{d}-{length}{head}-E{e}-F{s["f_min"]}')
        for code in codes:
            try:
                catalogue.parse(code)
            except ValueError as error:
                self.assertEqual(rhai_reader.read(GEN, code), (None, str(error)), code)
            else:
                self.same(code)


def model(part):
    """The measurement, faces and threads of a right solid."""
    def face(normal, centroid, area):
        return {'surface_type': 'plane', 'plane_normal': normal, 'centroid': centroid, 'area': area}

    faces = [face([sign, 0, 0], [x, 0, 0], area) for (sign, x), area in check.planes(part).items()]
    faces += [face([0, y, z], [0, y * distance, z * distance], area) for (y, z), (distance, area) in check.side_faces(part).items()]
    wide, tall = check.extents(part)
    measurement = {'bodies': [{'closed': True, 'volume_mm3': check.volume(part),
                               'bbox': {'min': [-part.E, -wide / 2, -tall / 2], 'max': [part.L + part.F, wide / 2, tall / 2]}}]}
    threads = []
    if part.thread:
        start = part.L + (part.g if part.relief else part.run_l)
        threads = [{'designation': f'M{part.thread}', 'axis': [-1, 0, 0], 'axis_point': [0, 0, 0],
                    'start': -(part.L + part.F), 'end': -start}]
    return measurement, faces, threads


def failed(part, solid):
    return [row[1] for row in check.evaluate(part, *solid).rows if row[0] is False or row[0] == 'FAIL']


SAMPLES = ('CBD8-10', 'FCBD4-5.0-A6-E2.0-F4', 'FCBDR6-10.0-A10-E2.5-F6-PC', 'FCBDR4-5.0-A6-E2.0-F4', 'CBDW8-10', 'CBDL8-10',
           'FCBDW15-12.6-A20-E3.5-F12-PC')


class Checker(unittest.TestCase):
    def test_the_right_solid_passes(self):
        for code in OFFERED + list(SAMPLES):
            part = catalogue.parse(code)
            self.assertEqual(failed(part, model(part)), [], code)

    def test_areas_worked_by_hand(self):
        socket = check.planes(catalogue.parse('FCBDR6-10.0-A10-E2.5-F6'))
        self.assertAlmostEqual(socket[-1, -2.5], pi * 4.5 ** 2 - sqrt(3) / 2 * 9)
        self.assertAlmostEqual(socket[-1, 0.5], sqrt(3) / 2 * 9)          # h1 = 3 ends 0.5 past the seat
        self.assertAlmostEqual(socket[1, 0], pi * (5 ** 2 - 3 ** 2))
        self.assertAlmostEqual(socket[1, 10], pi * (3 ** 2 - 2 ** 2))
        # a floor level with the seat is one face each way, never one counted for both
        level = check.planes(catalogue.parse('FCBDR4-5.0-A6-E2.0-F4'))
        self.assertAlmostEqual(level[-1, 0], sqrt(3) / 2 * 4)
        self.assertAlmostEqual(level[1, 0], pi * (3 ** 2 - 2 ** 2))
        hexhead = check.planes(catalogue.parse('CBDL8-10'))
        self.assertAlmostEqual(hexhead[-1, -4.5], sqrt(3) / 2 * 13 ** 2)
        relieved = check.planes(catalogue.parse('FCBD8-10.0-A12-E3.0-F8-PC'))
        self.assertAlmostEqual(relieved[1, 10], pi / 4 * (64 - 16))
        self.assertAlmostEqual(relieved[-1, 11.4], pi / 4 * (25 - 16))

    def test_swapped_letters_fail(self):
        for code, one, other in (('CBD8-10', 'E', 'h'), ('CBD8-10', 'W', 'h'), ('CBD8-12', 'L', 'F'), ('CBD8-10', 'D', 'A'),
                                 ('CBDR8-10', 'B', 'h1'), ('CBDR8-10', 'E', 'h1'), ('CBDW8-10', 'W1', 'A'), ('CBDL8-10', 'G', 'E')):
            part = catalogue.parse(code)
            wrong = dataclasses.replace(part, **{one: getattr(part, other), other: getattr(part, one)})
            self.assertTrue(failed(part, model(wrong)), f'{code}: {one} and {other}')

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

    def test_a_turned_hex_and_a_missing_chamfer_or_relief_fail(self):
        part = catalogue.parse('CBDL8-10')
        measurement, faces, threads = model(part)
        for face in faces:
            face['plane_normal'][1], face['plane_normal'][2] = face['plane_normal'][2], face['plane_normal'][1]
        self.assertTrue(failed(part, (measurement, faces, threads)))
        for code, field, value in (('CBD8-10', 'C', 0.0), ('CBDW8-10', 'C', 0.0), ('FCBD8-10.0-A12-E3.0-F8-PC', 'relief', False)):
            part = catalogue.parse(code)
            self.assertTrue(failed(part, model(dataclasses.replace(part, **{field: value}))), code)


class Recipes(unittest.TestCase):
    def test_threads_are_picked_on_the_stud_and_every_change_is_undone(self):
        for path in GEN.glob('parametric/*/*.recipe.json'):
            values, picked = {}, 0
            for command in json.loads(path.read_text())['commands']:
                p = command['params']
                if command['command'] in ('parameters.add', 'parameters.change'):
                    default = values.setdefault('default ' + p['name'], p['expression'])
                    values[p['name']] = p['expression']
                    self.assertIsNotNone(default)
                if command['command'] == 'solid.thread':
                    x, r, z = p['faces'][0]['point']
                    self.assertEqual((r, z), (float(values['m_d']) / 2, 0), p['name'])
                    low = float(values['len_l'])
                    self.assertTrue(low < x < low + float(values['f_len']), p['name'])
                    self.assertEqual(p['designation'], f"M{catalogue.SIZES[next(d for d, s in catalogue.SIZES.items() if s['dia'] == values['m_d'])]['thread']}")
                    picked += 1
            self.assertEqual(values['m_d'], values['default m_d'], path.name)
            self.assertEqual(picked, 5 if 'slot' in path.name else 6, path.name)     # M3 to M8, and M10 at D15


class ThreadSteps(unittest.TestCase):
    def test_each_thread_is_added_at_its_own_size_row(self):
        """With m_d alone set, the M6 end was as thick as the default 6 mm shoulder: one face, and SolidCraft 0.57 threaded the shoulder."""
        for path in sorted(GEN.dir.glob('parametric/*/*.recipe.json')):
            now, rows, threads = {}, [], []
            for step in json.loads(path.read_text())['commands']:
                name, values = step['command'], step['params']
                if name in ('parameters.add', 'parameters.change'):
                    now[values['name']] = values['expression']
                elif name == 'config.row':
                    rows.append({k.removeprefix('param:'): v for k, v in values['values'].items()})
                elif name == 'solid.thread':
                    threads.append((values['name'], dict(now)))
            self.assertTrue(threads)
            for thread, at in threads:
                with self.subTest(design=path.parent.name, thread=thread):
                    self.assertLess(float(at['m_d']), float(at['shaft_d']))
                    self.assertTrue(any(all(at[k] == v for k, v in row.items() if k != 'thread_sel') for row in rows if row['thread_sel'] == at['m_d']))


if __name__ == '__main__':
    unittest.main()
