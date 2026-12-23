import copy
import csv
import importlib.util
import json
import sys
import unittest
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import rhai_reader  # noqa: E402

GEN = ROOT / 'vendors/misumi/sntrc/nut'
spec = importlib.util.spec_from_file_location('nut_src', GEN / 'src/__init__.py', submodule_search_locations=[str(GEN / 'src')])
package = importlib.util.module_from_spec(spec)
sys.modules['nut_src'] = package
spec.loader.exec_module(package)
from nut_src import catalogue, check  # noqa: E402

READERS = rhai_reader.readers(GEN)
GARBLED = ['FNT', 'SNTRC-5-', 'SNTRC5-3', 'NTFL6-', 'NTFL6--10', 'NTFL-6-', 'FRNT8-30', 'FRNT8-30-10-1', 'CRNT00010', 'FNT3.']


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
    def test_values_by_the_page(self):
        cases = {'SNTRC8': ('hex-nut', {'B': 10, 'T': 5}), 'SNTRCS8': ('hex-nut', {'B': 10, 'T': 4}),
                 'FNT6': ('acorn-nut', {'H': 9.5, 'h': 5, 'B': 10, 'A': 8.5, 'wall': .6}),
                 'SNT10': ('tall-nut', {'H': 15, 'B': 17, 'D1': 16.5}), 'NTFL5-13': ('tall-nut', {'H': 13, 'B': 8, 'D1': 7.8}),
                 'FRNT6-24-8': ('knurled-nut', {'D': 24, 'T': 8, 'E': 1, 'B': 12}),
                 'FRNUT4': ('flange-nut', {'D': 10, 'B': 7, 'T': 4.5, 'T1': 1.1}),
                 'FRSNUT4': ('flange-nut', {'D': 10, 'B': 7, 'T': 4.2, 'T1': .8}),
                 'RBNT5': ('cylindrical-nut', {'D': 10, 'L': 11, 'W': 1.5}),
                 'RNSB8': ('socket-nut', {'D': 16, 'L': 12, 'B': 8, 'b': 6.5}),
                 'RNLM8': ('socket-nut', {'D': 16, 'L': 22, 'B': 8, 'b': 16.5}),
                 'CRNT20': ('side-hole-nut', {'D': 45, 'T': 16, 'd': 9.2, 'b': 8, 'M1': 6, 'C': 1})}
        for code, (design, want) in cases.items():
            part = catalogue.parse(code)
            self.assertEqual((part.design, {k: part.dims[k] for k in want}), (design, want), code)

    def test_threads(self):
        for code, want in {'CRNT12': ('M12', 1.75, 10.2), 'CRNTS12': ('M12x1', 1, 11), 'SCRNTS16': ('M16x1.5', 1.5, 14.5),
                           'FRNUT6': ('M6', 1, 5)}.items():
            part = catalogue.parse(code)
            self.assertEqual((part.thread, part.pitch, part.tap), want, code)

    def test_socket_depth_is_the_same_for_the_standard_and_the_long_nut(self):
        for M in catalogue.sizes_of('RNSB'):
            short, long = catalogue.parse('RNSB' + M).dims, catalogue.parse('RNLB' + M).dims
            self.assertLessEqual(abs((short['L'] - short['b']) - (long['L'] - long['b'])), .5, M)

    def test_every_offered_code_in_both_readers(self):
        for code in offered():
            part = catalogue.parse(code)
            design, reply = read(code)
            self.assertIsNotNone(design, (code, reply))
            self.assertEqual((design, reply['configuration'], reply['properties']['part_number'], reply['properties']['thread_size']),
                             (part.design, part.row, code, part.thread), code)

    def test_every_size_row_has_a_code(self):
        want = {(t['design'], M + t['row_suffix']) for t in catalogue.TYPES.values() for M in catalogue.sizes_of(t['key'])}
        got = {(p.design, p.row) for p in map(catalogue.parse, offered())}
        self.assertEqual(want - got, set())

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


class Recipes(unittest.TestCase):
    def test_each_row_switches_on_its_own_thread_and_no_other(self):
        for code in offered():
            part = catalogue.parse(code)
            commands = json.loads((GEN / f'parametric/{part.design}/{part.design}.recipe.json').read_text())['commands']
            row = next(c['params']['values'] for c in commands if c['command'] == 'config.row' and c['params']['name'] == part.row)
            made = {c['params']['name']: c['params'] for c in commands if c['command'] in ('solid.thread', 'solid.cylinder')}
            on = [made[k[9:]] for k, off in row.items() if k.startswith('suppress:') and not off]
            threads = sorted(p['designation'] for p in on if 'designation' in p)
            side = [f"M{int(part.dims['M1'])}"] * 4 if part.design == 'side-hole-nut' else []
            self.assertEqual(threads, sorted([part.thread] + side), code)
            bores = [p['diameter'] for p in on if 'designation' not in p]
            self.assertIn(part.tap, bores, code)
            self.assertEqual(len(bores), len(threads), code)


def turn(angle):
    return [cos(radians(angle)), sin(radians(angle)), 0]


def flat(normal, centroid, area):
    return {'plane_normal': list(normal), 'centroid': list(centroid), 'area': area}


def round_face(radius, origin, axis):
    return {'cylinder': {'radius': radius, 'origin': list(origin), 'axis': list(axis)}}


def side_flats(across, inward=1):
    return [flat([inward * v for v in turn(a)], [across / 2 * v for v in turn(a)], 1) for a in (30, 90, 150, 210, 270, 330)]


def thread(designation, low, high, point=(0, 0, 0), axis=(0, 0, 1)):
    return {'designation': designation, 'axis': list(axis), 'axis_point': list(point), 'start': low, 'end': high}


def model(part):
    """Faces, box and threads of the solid the recipe builds, written from the parsed part."""
    d, tap, faces = part.dims, part.tap, []
    up, down = [0, 0, 1], [0, 0, -1]
    threads = []
    bore = round_face(tap / 2, (0, 0, 0), up)
    hexa = lambda across: sqrt(3) / 2 * across ** 2
    disc = lambda diameter: pi * diameter ** 2 / 4
    if part.design in ('hex-nut', 'tall-nut', 'acorn-nut'):
        B = d['B']
        H = d['T'] if part.design == 'hex-nut' else d['H']
        low, high = (-B / sqrt(3), -B / 2, 0), (B / sqrt(3), B / 2, H)
        faces += side_flats(B) + [bore]
    if part.design == 'hex-nut':
        faces += [flat(down, (0, 0, 0), hexa(B) - disc(tap)), flat(up, (0, 0, H), hexa(B) - disc(tap))]
        threads.append(thread(part.thread, 0, H))
    elif part.design == 'tall-nut':
        faces += [flat(down, (0, 0, 0), disc(d['D1']) - disc(tap)), flat(up, (0, 0, H), disc(d['D1']) - disc(tap)),
                  {'surface_type': 'cone'}, {'surface_type': 'cone'}]
        threads.append(thread(part.thread, 0, H))
    elif part.design == 'acorn-nut':
        h, R = d['h'], d['A'] / 2
        below = max(0, h - (H - R))
        outer, inner = R ** 2 - below ** 2, (R - d['wall']) ** 2 - below ** 2
        faces += [flat(down, (0, 0, 0), hexa(B) - disc(tap)), flat(up, (0, 0, h), hexa(B) - pi * outer),
                  flat(up, (0, 0, h), pi * inner - disc(tap)), {'surface_type': 'sphere'}, {'surface_type': 'sphere'}]
        threads.append(thread(part.thread, 0, h))
    elif part.design == 'knurled-nut':
        D, T, E, B = d['D'], d['T'], d['E'], d['B']
        low, high = (-D / 2, -D / 2, 0), (D / 2, D / 2, T + 2 * E)
        faces += [bore, flat(down, (0, 0, 0), disc(B) - disc(tap)), flat(down, (0, 0, E), disc(D) - disc(B)),
                  flat(up, (0, 0, E + T), disc(D) - disc(B)), flat(up, (0, 0, T + 2 * E), disc(B) - disc(tap))]
        threads.append(thread(part.thread, 0, T + 2 * E))
    elif part.design == 'flange-nut':
        D, B, T, T1 = d['D'], d['B'], d['T'], d['T1']
        low, high = (-D / 2, -D / 2, 0), (D / 2, D / 2, T)
        faces += side_flats(B) + [bore, flat(down, (0, 0, 0), disc(D) - disc(tap)), flat(up, (0, 0, T1), disc(D) - hexa(B)),
                                  flat(up, (0, 0, T), hexa(B) - disc(tap))]
        threads.append(thread(part.thread, 0, T))
    elif part.design == 'cylindrical-nut':
        D, L, W, C = d['D'], d['L'], d['W'], d['C']
        low, high = (0, -D / 2, -D / 2), (L, D / 2, D / 2)
        r, a = D / 2 - C, W / 2
        slot = 2 * (a * sqrt(max(0, r * r - a * a)) + r * r * check.atan2(a, sqrt(max(0, r * r - a * a))))
        faces += [flat((1, 0, 0), (L, 0, 0), pi * r * r), flat((-1, 0, 0), (0, 0, 0), pi * r * r - slot),
                  flat((-1, 0, 0), (W, 0, 0), 1), flat(up, (W / 2, 0, -W / 2), 1), flat(down, (W / 2, 0, W / 2), 1),
                  round_face(tap / 2, (L / 2, 0, 0), (0, 1, 0))]
        threads.append(thread(part.thread, -1, 1, (L / 2, 0, 0), (0, 1, 0)))
    elif part.design == 'socket-nut':
        D, L, B, b, C = d['D'], d['L'], d['B'], d['b'], d['C']
        low, high = (-D / 2, -D / 2, 0), (D / 2, D / 2, L)
        end = disc(D - 2 * C)
        faces += side_flats(B, -1) + [bore, flat(down, (0, 0, 0), end - hexa(B)), flat(up, (0, 0, L), end - disc(tap)),
                                      flat(down, (0, 0, L - b), hexa(B) - disc(tap))]
        threads.append(thread(part.thread, L - b, L))
    else:
        D, T, hole, depth, C = d['D'], d['T'], d['d'], d['b'], d['C']
        M1 = f"M{int(d['M1'])}"
        low, high = (-D / 2, -D / 2, 0), (D / 2, D / 2, T)
        end = disc(D - 2 * C) - disc(tap)
        faces += [bore, flat(down, (0, 0, 0), end), flat(up, (0, 0, T), end)]
        for angle in (0, 90, 180, 270):
            u = [round(v) for v in turn(angle)]
            at = [(D / 2 - depth) * u[0], (D / 2 - depth) * u[1], T / 2]
            faces += [flat(u, at, disc(hole)), round_face(hole / 2, at, u)]
        for angle in (45, 135, 225, 315):
            u = turn(angle)
            faces.append(round_face(check.THREADS[M1] / 2, (0, 0, T / 2), u))
            threads.append(thread(M1, 0, D / 2, (0, 0, T / 2), u))
        threads.append(thread(part.thread, 0, T))
    measurement = {'bodies': [{'closed': True, 'bbox': {'min': list(low), 'max': list(high)}}]}
    return measurement, faces, threads


def failed(part, solid):
    return [row[1] for row in check.evaluate(part, *solid).rows if row[0] is False or row[0] == 'FAIL']


def mirrored(part, solid):
    """The solid mirrored along the axis that carries its one-sided feature."""
    measurement, faces, threads = copy.deepcopy(solid)
    k = 0 if part.design == 'cylindrical-nut' else 2
    box = measurement['bodies'][0]['bbox']
    total = box['max'][k] + box['min'][k]
    for face in faces:
        if 'centroid' in face:
            face['centroid'][k] = total - face['centroid'][k]
            face['plane_normal'][k] *= -1
    for item in threads:
        if item['axis'][k]:
            ends = [total - item['axis_point'][k] - item['axis'][k] * item[n] for n in ('start', 'end')]
            item['axis_point'][k], item['axis'][k], item['start'], item['end'] = 0, 1, min(ends), max(ends)
    return measurement, faces, threads


CASES = {'SNTRC8': ('B', 'T'), 'SNT10': ('B', 'H', 'D1'), 'FNT8': ('H', 'h', 'B', 'A'), 'FRNT6-24-8': ('D', 'T', 'E', 'B'),
         'FRNUT6': ('D', 'B', 'T', 'T1'), 'RBNT5': ('D', 'L', 'W'), 'RNLB8': ('D', 'L', 'B', 'b'), 'CRNT20': ('D', 'T', 'd', 'b')}


class Checker(unittest.TestCase):
    def test_the_right_solid_passes(self):
        for code in offered():
            part = catalogue.parse(code)
            self.assertEqual(failed(part, model(part)), [], code)

    def test_swapped_letters_fail(self):
        for code, names in CASES.items():
            part = catalogue.parse(code)
            for i, one in enumerate(names):
                for other in names[i + 1:]:
                    wrong = copy.deepcopy(part)
                    wrong.dims[one], wrong.dims[other] = part.dims[other], part.dims[one]
                    if wrong.dims != part.dims:
                        self.assertTrue(failed(part, model(wrong)), f'{code}: {one} and {other}')

    def test_each_value_is_measured(self):
        for code, names in CASES.items():
            part = catalogue.parse(code)
            for name in names:
                wrong = copy.deepcopy(part)
                wrong.dims[name] += .1
                self.assertTrue(failed(part, model(wrong)), f'{code}: {name}')

    def test_the_mirror_image_fails(self):
        for code in ('FNT8', 'FRNUT6', 'FRSNUT4', 'RBNT5', 'RNSB6', 'RNLB8'):
            part = catalogue.parse(code)
            self.assertTrue(failed(part, mirrored(part, model(part))), code)

    def test_a_wrong_thread_or_bore_fails(self):
        for code in ('CRNTS12', 'SNTRC8'):
            part = catalogue.parse(code)
            wrong = copy.deepcopy(part)
            wrong.thread, wrong.tap = 'M12', 10.2
            self.assertTrue(failed(part, model(wrong)), code)


if __name__ == '__main__':
    unittest.main()
