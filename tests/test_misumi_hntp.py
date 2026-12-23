"""HNTP post-assembly spring nuts: offered codes, refusals in both readers, scaled outline and the signed checker."""
import csv
import json
import tomllib
import types
import unittest
from pathlib import Path

from runtime.check import GAP
from tests import rhai_reader
from vendors.misumi.hnt.nut.src import hntp, hntp_check, nut, tables

GEN = Path(__file__).resolve().parents[1] / 'vendors/misumi/hnt/nut'
NOT_SOLD = 'not sold on MISUMI US (2019 US catalog)'
# Written out from the printed tables of 2019 US pp.2716, 2720, 2760 and 2800.
OFFERED = {'HNTP5': '345', 'HNTPV5': '5', 'HNTPZ5': '5', 'SHNTP5': '345', 'PACK-HNTP5': '345', 'PACK-SHNTP5': '345',
           'HNTP6': '3456', 'HNTPV6': '6', 'HNTPZ6': '6', 'SHNTP6': '3456', 'PACK-HNTP6': '3456', 'PACK-SHNTP6': '3456',
           'HNTP8': '34568', 'HNTPV8': '8', 'HNTPZ8': '8', 'SHNTP8': '4568', 'PACK-HNTP8': '4568', 'PACK-SHNTP8': '4568'}
L1 = {'5': 6, '6': 6, '8': 8, 's5': 6.5, 's6': 6.5, 's8': 8.5}


class Codes(unittest.TestCase):
    def test_every_printed_code_and_no_other(self):
        for typ, threads in OFFERED.items():
            size = ('s' if 'SHNTP' in typ else '') + typ[-1]
            for m in '234567890':
                code = f'{typ}-{m}'
                design, refusal = rhai_reader.read(GEN, code)
                if m in threads:
                    part = nut.parse(code)
                    self.assertEqual((part.m, part.design_name, part.size), (int(m), 'hntp-nut', size))
                    self.assertEqual(float(part.spec['hole_x']), L1[size])
                    self.assertEqual((design, refusal), ('hntp-nut', None), code)
                else:
                    self.assertIsNone(design, code)
                    self.assertEqual(refusal, NOT_SOLD, code)
                    with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                        nut.parse(code)
        self.assertEqual(sum(map(len, OFFERED.values())), 51)

    def test_refusals_say_the_same_in_both_readers(self):
        cases = {'HNTP6': NOT_SOLD, 'HNTP66': 'HNTP66: did you mean HNTP6-6?',
                 'PACKHNTP6-6': 'PACKHNTP6-6: did you mean PACK-HNTP6-6?',
                 'PACKSHNTP8-4': 'PACKSHNTP8-4: did you mean PACK-SHNTP8-4?'}
        for code, message in cases.items():
            self.assertEqual(rhai_reader.read(GEN, code), (None, message), code)
            with self.assertRaises(ValueError) as caught:
                nut.parse(code)
            self.assertEqual(str(caught.exception), message, code)


class Sources(unittest.TestCase):
    def test_the_pack_page_address_is_the_file_that_was_read(self):
        # p.2720 exists twice; the hash on file is the newer 2021 file, whose name ends in _001.
        with (GEN / 'sources.toml').open('rb') as stream:
            pack = next(s for s in tomllib.load(stream)['source'] if s['id'] == 'S12')
        self.assertTrue(pack['sha256'].startswith('45e1d2db'))
        self.assertTrue(pack['url'].endswith('/2019_US_2720_001.pdf'), pack['url'])


class Geometry(unittest.TestCase):
    def test_tables_and_recipe(self):
        made = tables.tables('hntp-nut')
        for name, rows in made.items():
            with (GEN / 'parametric/hntp-nut/tables' / name).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), [[str(c) for c in r] for r in rows], name)
        commands = json.loads((GEN / 'parametric/hntp-nut/hntp-nut.recipe.json').read_text())['commands']
        configs = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
        self.assertEqual(set(configs), set(L1))
        for key, values in configs.items():
            v = {k.split(':')[1]: float(x) for k, x in values.items()}
            row = hntp.SIZES[key]
            for col in hntp_check.PRINTED:
                self.assertEqual(v[col], float(row[col]), (key, col))
            slot = hntp.series_values(key)
            self.assertLess(v['neck'], slot['mouth'])
            self.assertLess(v['width'], slot['cavity'])
            self.assertLess(v['crest_z'], v['shoulder'])
            # The largest thread of the series stays inside the flat tip face, not touching its edges.
            largest = max(int(m) for r in hntp.TYPES.values() if r['size'] == key for m in r['threads'].split('|'))
            self.assertGreater(v['bottom_half'] - largest / 2, 0.01, key)


def planes(s):
    """The four faces normal to Z: tip face, two shoulders, neck face."""
    side = (s['neck'] + s['width']) / 4
    return [{'plane_normal': [0, 0, up], 'centroid': [s['length'] / 2, y, z]} for y, z, up in
            ((0, 0, -1), (-side, s['shoulder'], 1), (side, s['shoulder'], 1), (0, s['thickness'], 1))]


def turned_over(faces, thickness):
    out = []
    for f in faces:
        if 'plane_normal' in f:
            x, y, z = f['centroid']
            f = {'plane_normal': [0, 0, -f['plane_normal'][2]], 'centroid': [x, -y, thickness - z]}
        out.append(f)
    return out


def measured(part, **change):
    """The reply of a correct part, or with one feature moved."""
    s = {k: float(part.spec[k]) for k in hntp_check.PRINTED}
    s.update(change)
    reply = {'bodies': [{'closed': True, 'volume_mm3': 1.0,
                         'bbox': {'min': [0, -s['width'] / 2, 0], 'max': [s['length'], s['width'] / 2, s['thickness']]}}]}
    faces = [{'kind': 'cylinder', 'axis': [0, 0, 1], 'origin': [s['hole_x'], 0, -1], 'radius': part.m / 2}]
    faces += planes(s)
    return reply, faces, [s['neck'], s['shoulder']]


class Checker(unittest.TestCase):
    def setUp(self):
        self.hole_cylinders = hntp_check.hole_cylinders
        hntp_check.hole_cylinders = lambda faces: [f for f in faces if 'axis' in f]
        self.addCleanup(setattr, hntp_check, 'hole_cylinders', self.hole_cylinders)

    def failed(self, part, **change):
        return [r[1] for r in hntp_check.evaluate(part, *measured(part, **change)).rows if r[0] is False]

    def test_correct_part_passes_and_the_outline_is_a_gap(self):
        for code in ('HNTP5-5', 'SHNTP6-6', 'PACK-HNTP8-8'):
            part = nut.parse(code)
            rows = hntp_check.evaluate(part, *measured(part)).rows
            self.assertEqual([r[1] for r in rows if r[0] is False], [], code)
            gap = [r for r in rows if r[0] == GAP]
            self.assertEqual(len(gap), 1)
            self.assertIn('never checked', gap[0][1])

    def test_a_part_turned_over_fails_although_its_box_and_distances_match(self):
        for code in ('HNTP5-5', 'HNTP8-8'):
            part = nut.parse(code)
            reply, faces, distances = measured(part)
            flipped = turned_over(faces, float(part.spec['thickness']))
            rows = hntp_check.evaluate(part, reply, flipped, distances).rows
            self.assertTrue([r for r in rows if r[0] is False], code)

    def test_mirror_image_and_swapped_letters_fail(self):
        part = nut.parse('HNTP8-8')
        s = {k: float(part.spec[k]) for k in hntp_check.PRINTED}
        mirrored = self.failed(part, hole_x=s['length'] - s['hole_x'])
        self.assertIn('L1 from the X = 0 end to the thread axis', mirrored)
        self.assertIn('thread axis to the far end (L - L1)', mirrored)
        swapped = self.failed(part, neck=s['shoulder'], shoulder=s['neck'])
        for letter in ('neck A', 'shoulder E'):
            self.assertTrue([r for r in swapped if r.startswith(letter)], letter)
        self.assertTrue(self.failed(part, thickness=s['shoulder'], shoulder=s['thickness']))
        self.assertTrue(self.failed(part, length=s['width'], width=s['length']))
        # The stainless part (L1 8.5) is not the carbon steel part (L1 8).
        self.assertTrue(self.failed(nut.parse('SHNTP8-8'), hole_x=8.0))


if __name__ == '__main__':
    unittest.main()
