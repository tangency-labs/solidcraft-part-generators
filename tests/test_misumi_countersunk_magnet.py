import copy
import csv
import importlib.util
import sys
import unittest
from math import pi
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402

GEN = ROOT / 'vendors/misumi/nhxc/countersunk-magnet'
spec = importlib.util.spec_from_file_location('magnet_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['magnet_src'] = package
spec.loader.exec_module(package)
from magnet_src import catalogue, check  # noqa: E402

READERS = rhai_reader.readers(GEN)
GARBLED = ['NHXCC', 'NHXCC--8-3', 'NHXCC8-3-', 'NHXCC8--3', 'NHXCC8.-3', 'NHXCC1000-3', 'NHXCC10000-3', 'NHXCS8-30',
           'NHXCSH0-0', 'NHXCC124.5', 'NHXCC12-45', 'NHXCCH2555']


def lines():
    return [line for line in (GEN / 'codes.txt').read_text().splitlines() if line and not line.startswith('#')]


def offered():
    return [line for line in lines() if not line.startswith('!')]


def read(code):
    """(design, reply) or (None, message) from the rhai readers."""
    for design, reader in READERS.items():
        found = reader.parse(code)
        if found is not None:
            return (design, found[0]) if found[0] is not None else (None, found[1])
    return None, None


class Codes(unittest.TestCase):
    def test_the_table_by_the_page(self):
        with (GEN / 'data/sizes.csv').open(newline='') as stream:
            got = [(r['key'], r['d1'], r['d2'], r['screw']) for r in csv.DictReader(stream)]
        self.assertEqual(got, [
            ('8-2', '5.5', '3.0', 'M2.5-6'), ('8-3', '5.5', '3.0', 'M2.5-6'), ('10-3', '6.5', '3.5', 'M3-8'),
            ('10-4', '6.5', '3.5', 'M3-8'), ('12-3', '6.5', '3.5', 'M3-8'), ('12-4.5', '6.5', '3.5', 'M3-8'),
            ('15-3', '9', '4.8', 'M4-10'), ('15-5', '9', '4.8', 'M4-10'), ('20-4', '11', '5.8', 'M5-12'),
            ('20-5.5', '11', '5.8', 'M5-12'), ('25-4', '13', '7.0', 'M6-15'), ('25-6', '13', '7.0', 'M6-15')])

    def test_a_cylinder_remains_under_every_countersink(self):
        for code in offered():
            part = catalogue.parse(code)
            self.assertGreaterEqual(part.T - part.depth, .7, code)
            self.assertLess(part.d1, part.A, code)

    def test_every_offered_code_in_both_readers(self):
        self.assertEqual(len(offered()), 48)
        for code in offered():
            part = catalogue.parse(code)
            design, reply = read(code)
            self.assertEqual((design, reply['configuration']), (part.design, part.key), code)
            self.assertEqual(reply['properties']['part_number'], code, code)

    def test_one_separator_after_the_type_is_read(self):
        for code in ('NHXCC-8-3', 'NHXCC 8-3', 'NHXCC.8-3'):
            self.assertEqual(catalogue.parse(code).code, 'NHXCC8-3', code)
            self.assertEqual(read(code)[1]['properties']['part_number'], 'NHXCC8-3', code)

    def test_refusals_are_the_same_words(self):
        rejected = dict(line[1:].split('  # ', 1) for line in lines() if line.startswith('!'))
        for code, words in rejected.items():
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            self.assertEqual(str(caught.exception), words, code)
        for code in list(rejected) + GARBLED:
            with self.assertRaises(ValueError, msg=code) as caught:
                catalogue.parse(code)
            found = read(code)
            if found != (None, None):                       # None: no template takes the code
                self.assertEqual(found, (None, str(caught.exception)), code)


def model(part):
    """Faces, box and edges of the solid the recipe builds, from the parsed part."""
    a, T = part.A / 2, part.T
    faces = [{'plane_normal': [0, 0, -1], 'centroid': [0, 0, 0], 'area': check.outline_area(part) - pi * part.d2 ** 2 / 4},
             {'plane_normal': [0, 0, 1], 'centroid': [0, 0, T], 'area': check.outline_area(part) - pi * part.d1 ** 2 / 4},
             {'surface_type': 'cone'}]
    circles = [(0, part.d2), (T - part.depth, part.d2), (T, part.d1)]
    if part.design == 'square-magnet':
        for axis in (0, 1):
            for sign in (-1, 1):
                normal, centre = [0, 0, 0], [0, 0, T / 2]
                normal[axis], centre[axis] = sign, sign * a
                faces.append({'plane_normal': normal, 'centroid': centre})
    else:
        circles += [(0, part.A), (T, part.A)]
    edges = [{'start': [d / 2, 0, z], 'mid': [-d / 2, 0, z], 'end': [d / 2, 0, z]} for z, d in circles]
    measurement = {'bodies': [{'closed': True, 'bbox': {'min': [-a, -a, 0], 'max': [a, a, T]}, 'volume_mm3': check.volume(part)}]}
    return measurement, faces, edges


def failed(part, solid):
    return [row[1] for row in check.evaluate(part, *solid).rows if row[0] is False or row[0] == 'FAIL']


CASES = ['NHXCC8-2', 'NHXCCH12-4.5', 'NHXCS15-3', 'NHXCSH25-6']


class Checker(unittest.TestCase):
    def test_the_right_solid_passes(self):
        for code in offered():
            part = catalogue.parse(code)
            self.assertEqual(failed(part, model(part)), [], code)

    def test_the_countersink_on_the_other_face_fails(self):
        for code in CASES:
            part = catalogue.parse(code)
            measurement, faces, edges = copy.deepcopy(model(part))
            for face in faces:
                if 'centroid' in face:
                    face['centroid'][2] = part.T - face['centroid'][2]
                    face['plane_normal'][2] *= -1
            for edge in edges:
                for point in edge.values():
                    point[2] = part.T - point[2]
            names = failed(part, (measurement, faces, edges))
            self.assertIn('S face: outline less the d2 hole', names, code)
            self.assertIn('circle edges: d2 on the S face, 90 degree countersink d1 on the N face', names, code)

    def test_swapped_or_wrong_values_fail(self):
        for code in CASES:
            part = catalogue.parse(code)
            for one, other in (('A', 'T'), ('d1', 'd2'), ('A', 'd1'), ('T', 'd2')):
                wrong = copy.copy(part)
                setattr(wrong, one, getattr(part, other))
                setattr(wrong, other, getattr(part, one))
                self.assertTrue(failed(part, model(wrong)), f'{code}: {one} and {other}')
            for name in ('A', 'T', 'd1', 'd2'):
                wrong = copy.copy(part)
                setattr(wrong, name, getattr(part, name) + .1)
                self.assertTrue(failed(part, model(wrong)), f'{code}: {name}')

    def test_the_wrong_shape_fails(self):
        for code in CASES:
            part = catalogue.parse(code)
            wrong = copy.copy(part)
            wrong.design = 'square-magnet' if part.design == 'round-magnet' else 'round-magnet'
            self.assertTrue(failed(part, model(wrong)), code)


if __name__ == '__main__':
    unittest.main()
