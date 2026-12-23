import copy
import csv
import importlib.util
import json
import re
import sys
import unittest
from math import sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402
import thread_picks  # noqa: E402

GEN = ROOT / 'vendors/misumi/fxca/cantilever-shaft'
spec = importlib.util.spec_from_file_location('fxca_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['fxca_src'] = package
spec.loader.exec_module(package)
from fxca_src import catalogue, check  # noqa: E402

READERS = rhai_reader.readers(GEN)


def offered():
    return [line.split()[0] for line in (GEN / 'codes.txt').read_text().splitlines() if line and line[0] not in '#!']


def rejected():
    return [line.split()[0][1:] for line in (GEN / 'codes.txt').read_text().splitlines() if line.startswith('!')]


def read(code):
    """(design, reply) or (None, message) from the rhai readers."""
    for design, reader in READERS.items():
        found = reader.parse(code)
        if found is not None:
            return (design, found[0]) if found[0] is not None else (None, found[1])
    return None, None


def rows(name):
    with (GEN / 'data' / (name + '.csv')).open(newline='') as stream:
        return {row['key']: row for row in csv.DictReader(stream)}


class Data(unittest.TestCase):
    def test_rows_by_the_page(self):
        standard, stepped, hexed = rows('standard'), rows('stepped'), rows('hex')
        self.assertEqual((len(standard), len(stepped), len(hexed)), (26, 26, 20))
        columns = ('P', 'M', 'H', 'W', 'd', 'm', 'n')
        self.assertEqual([standard['12'][c] for c in columns], ['12', '12', '17', '14', '11.5', '1.15', '4'])
        self.assertEqual([standard['17'][c] for c in ('m', 'd')], ['1.15', '16.2'])
        self.assertEqual(standard['18']['m'], '1.35')
        self.assertEqual([stepped['22'][c] for c in ('V', 'H', 'W')], ['26', '28', '25'])
        self.assertEqual((hexed['18']['B'], hexed['16']['B'], hexed['25A']['B']), ('24', '19', '27'))
        self.assertNotIn('n_min', stepped['12'])          # the stepped table prints no N
        # The tolerance cell of d ends above No. 18 on p.921 and below it on p.920.
        self.assertEqual([(t['17']['d_lower'], t['18']['d_lower']) for t in (standard, stepped, hexed)],
                         [('-0.11', '-0.11'), ('-0.11', '-0.11'), ('-0.11', '-0.21')])
        # as printed: No. 20 has n 5 in the standard table, 4 in the other two
        self.assertEqual((standard['20']['n'], stepped['20']['n'], hexed['20']['n']), ('5', '4', '4'))
        self.assertEqual((standard['20']['y_max'], stepped['20']['y_max'], hexed['20']['y_max']), ('75', '60', '60'))
        self.assertEqual((standard['20']['f_max'], stepped['20']['f_max'], hexed['20']['f_max']), ('150', '100', '100'))


class Codes(unittest.TestCase):
    def test_every_offered_code_in_both_readers(self):
        codes = offered()
        self.assertGreater(len(codes), 80)
        for code in codes:
            part = catalogue.parse(code)
            design, reply = read(code)
            self.assertEqual(design, part.design, code)
            self.assertEqual(reply['properties']['part_number'], part.code, code)
            self.assertEqual(reply['configuration'], part.no, code)
            params = reply['parameters']
            self.assertEqual(float(params['thread_len']), part.N, code)
            if part.shape != 'hex':
                self.assertEqual(float(params['flat_len']), part.flats, code)
                self.assertEqual(params['wsc'], int(part.four), code)

    def test_every_size_row_has_a_code(self):
        seen = {(catalogue.parse(code).shape, catalogue.parse(code).no) for code in offered()}
        for shape, sizes in catalogue.SIZES.items():
            self.assertEqual({no for s, no in seen if s == shape}, set(sizes))

    def test_refusals_are_the_same_words(self):
        for code in rejected():
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertEqual(read(code), (None, str(caught.exception)), code)

    def test_flats(self):
        flats = lambda code: catalogue.parse(code).flats
        self.assertEqual((flats('FXCA12-16-F20-G5'), flats('FXCA12-17-F20-G5'), flats('FXCA12-40-F20-G5')), (16, 15, 15))
        self.assertEqual((flats('FXDA12-16-F20-G5'), flats('FXDA12-40-F20-G5')), (16, 15))   # W 14 < V 15
        self.assertEqual(flats('FXDA10-30-F20-G5'), 5)                                      # W = V = 13


def model(part):
    """Faces, box and thread of the solid the recipe builds, from the parsed part."""
    tip, end = -(part.G + part.N), part.Y + part.F + part.n
    disk, seg = check.disk, check.segment
    faces = []

    def face(normal, centroid, area):
        faces.append({'plane_normal': list(normal), 'centroid': list(centroid), 'area': area})

    face((-1, 0, 0), (tip, 0, 0), disk(part.P))
    if part.shape == 'hex':
        hexagon = sqrt(3) / 2 * part.B ** 2
        face((-1, 0, 0), (0, 0, 0), hexagon - disk(part.P))
        face((1, 0, 0), (part.Y, 0, 0), hexagon - disk(part.D))
        half = sqrt(3) / 2
        for y, z in ((0, 1), (0, -1), (half, .5), (half, -.5), (-half, .5), (-half, -.5)):
            face((0, y, z), (part.Y / 2, y * part.B / 2, z * part.B / 2), part.Y * part.B / sqrt(3))
        size = (part.C, part.B)
    else:
        boss = part.H if part.shape == 'standard' else part.V
        sides = 4 if part.four else 2
        face((-1, 0, 0), (0, 0, 0), check.collar_section(part, part.H) - disk(part.P))
        face((1, 0, 0), (part.Y, 0, 0), (check.collar_section(part, boss) if part.flats >= part.Y else disk(boss)) - disk(part.D))
        if part.shape == 'stepped':
            face((1, 0, 0), (5, 0, 0), check.collar_section(part, part.H) - (check.collar_section(part, part.V) if part.flats > 5
                                                                             else disk(part.V)))
        if part.flats < part.Y and seg(boss, part.W) > 1e-6:
            face((-1, 0, 0), (part.flats, 0, 0), sides * seg(boss, part.W))
        area = check.chord(part.H, part.W) * (part.flats if part.shape == 'standard' else 5)
        if part.shape == 'stepped':
            area += check.chord(part.V, part.W) * (part.flats - 5)
        for y, z in ((0, 1), (0, -1)) + (((1, 0), (-1, 0)) if part.four else ()):
            face((0, y, z), (part.flats / 2, y * part.W / 2, z * part.W / 2), area)
        size = (part.W if part.four else boss, boss)
    groove = disk(part.D) - disk(part.d)
    face((1, 0, 0), (part.Y + part.F, 0, 0), groove)
    face((-1, 0, 0), (part.Y + part.F + part.m, 0, 0), groove)
    face((1, 0, 0), (end, 0, 0), disk(part.D))
    measurement = {'bodies': [{'closed': True, 'volume_mm3': check.volume(part),
                               'bbox': {'min': [tip, -size[0] / 2, -size[1] / 2], 'max': [end, size[0] / 2, size[1] / 2]}}]}
    threads = [{'designation': f'M{part.M}', 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': tip, 'end': tip + part.N}]
    return measurement, faces, threads


def failed(part, measurement, faces, threads):
    return [row[1] for row in check.evaluate(part, measurement, faces, threads).rows if row[0] is False or row[0] == 'FAIL']


def mirrored(measurement, faces, threads):
    measurement, faces, threads = copy.deepcopy((measurement, faces, threads))
    box = measurement['bodies'][0]['bbox']
    box['min'][0], box['max'][0] = -box['max'][0], -box['min'][0]
    for face in faces:
        face['plane_normal'][0] *= -1
        face['centroid'][0] *= -1
    threads[0]['start'], threads[0]['end'] = -threads[0]['end'], -threads[0]['start']
    return measurement, faces, threads


CASES = ['FXCA12-12-F15-G6', 'FXCA12-30-F20-G5-WSC', 'FXNCA20A-25-F30-G10-N40', 'FXDA12-40-F20-G5', 'FXDA10-30-F20-G5-WSC',
         'FXDA8-12-F20-G6', 'LXCA12-12-F15-G6', 'LXNCA20-25-F30-G10-N40']


class Checker(unittest.TestCase):
    def test_the_right_solid_passes(self):
        for code in CASES:
            part = catalogue.parse(code)
            self.assertEqual(failed(part, *model(part)), [], code)

    def test_a_cylinder_left_between_two_flats_is_no_flat(self):
        for code in ('FXCA12-12-F15-G6', 'FXCA12-30-F20-G5-WSC'):
            part = catalogue.parse(code)
            measurement, faces, threads = model(part)
            left = {'surface_type': 'cylinder', 'plane_normal': [0, .707, .707], 'centroid': [2, 6, 6], 'area': 9.0}
            self.assertEqual(failed(part, measurement, faces + [left], threads), [], code)
            extra = dict(left, surface_type='plane')
            self.assertIn('wrench flats: sides', failed(part, measurement, faces + [extra], threads), code)
            missing = [f for f in faces if f['plane_normal'] != [0, 0, 1]]
            self.assertIn('wrench flats: sides', failed(part, measurement, missing + [left], threads), code)
            turned = dict(next(f for f in faces if f['plane_normal'] == [0, 0, 1]), plane_normal=[0, .174, .985])
            self.assertIn('wrench flats: sides', failed(part, measurement, missing + [turned, left], threads), code)

    def test_the_mirror_image_fails(self):
        for code in CASES:
            part = catalogue.parse(code)
            self.assertIn('thread end face', failed(part, *mirrored(*model(part))), code)

    def test_swapped_letters_fail(self):
        swaps = {'Y': 'F', 'F': 'G', 'G': 'N', 'D': 'P', 'H': 'W', 'm': 'n'}
        for code in CASES:
            part = catalogue.parse(code)
            for one, other in swaps.items():
                a, b = getattr(part, one), getattr(part, other)
                if a is None or a == b:
                    continue
                wrong = copy.copy(part)
                setattr(wrong, one, b)
                setattr(wrong, other, a)
                self.assertTrue(failed(part, *model(wrong)), f'{code}: {one} and {other}')

    def test_flats_over_the_whole_long_collar_fail(self):
        for code in ('FXCA12-30-F20-G5', 'FXDA12-40-F20-G5'):
            part = catalogue.parse(code)
            wrong = copy.copy(part)
            wrong.flats = part.Y
            self.assertTrue(failed(part, *model(wrong)), code)


class Recipes(unittest.TestCase):
    def test_every_thread_is_picked_on_the_pilot_at_its_own_size(self):
        # A stem of the pilot's diameter merges with the pilot, and the face a thread was picked on is gone.
        for path in sorted(GEN.glob('parametric/*/*.recipe.json')):
            commands = json.loads(path.read_text())['commands']
            self.assertGreaterEqual(thread_picks.check_picks(self, commands, path.name), 9)
            for thread, _, live in thread_picks.picks(commands):
                on = thread_picks.walls(thread_picks.pick_of(thread), live)
                self.assertEqual([(c['name'], 2 * c['radius']) for c in on], [('Pilot', int(thread['designation'][1:]))], path.name)
            rows = [c['params']['values'] for c in commands if c['command'] == 'config.row']
            self.assertTrue(all(r['param:pilot'] == r['param:thread_m'] for r in rows), path.name)

if __name__ == '__main__':
    unittest.main()
