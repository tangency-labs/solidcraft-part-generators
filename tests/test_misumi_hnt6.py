"""6 series leaf spring, short and lock nuts: offered codes, refusals in both readers, tables and the signed checker."""
import csv
import json
import unittest
from pathlib import Path

from runtime.check import GAP
from tests import rhai_reader
from vendors.misumi.hnt.nut.src import hnt6, hnt6_check, nut, tables

GEN = Path(__file__).resolve().parents[1] / 'vendors/misumi/hnt/nut'
NOT_SOLD = 'not sold on MISUMI US (2019 US catalog)'
# Written out from the M tables of 2019 US p.2760-2761.
OFFERED = {'HNTAP6': '3456', 'SHNTAP6': '3456', 'HNTAJ6': '3456', 'PACK-HNTAJ6': '3456',
           'HNTR6': '3456', 'HNTRSN6': '3456', 'HNTRZ6': '6', 'HNTRP6': '6'}
DESIGNS = ('hnt6-post-nut', 'hnt6-lock-nut')


class Codes(unittest.TestCase):
    def test_every_printed_code_and_no_other(self):
        for typ, threads in OFFERED.items():
            design_name = DESIGNS['HNTR' in typ]
            for m in '234567890':
                code = f'{typ}-{m}'
                design, refusal = rhai_reader.read(GEN, code)
                if m in threads:
                    part = nut.parse(code)
                    self.assertEqual((part.m, part.part_type, part.design_name), (int(m), typ, design_name))
                    self.assertEqual((design, refusal), (design_name, None), code)
                else:
                    self.assertIsNone(design, code)
                    self.assertEqual(refusal, NOT_SOLD, code)
                    with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                        nut.parse(code)
        self.assertEqual(sum(map(len, OFFERED.values())), 26)

    def test_refusals_say_the_same_in_both_readers(self):
        cases = {'HNTAP6': NOT_SOLD, 'HNTR6': NOT_SOLD, 'HNTAP66': 'HNTAP66: did you mean HNTAP6-6?',
                 'HNTR64': 'HNTR64: did you mean HNTR6-4?', 'HNTRZ65': NOT_SOLD,
                 'PACKHNTAJ6-6': 'PACKHNTAJ6-6: did you mean PACK-HNTAJ6-6?'}
        for code, message in cases.items():
            self.assertEqual(rhai_reader.read(GEN, code), (None, message), code)
            with self.assertRaises(ValueError) as caught:
                nut.parse(code)
            self.assertEqual(str(caught.exception), message, code)

    def test_siblings_keep_their_reader(self):
        for code, kind in (('HNTA6-6', None), ('HNTP6-6', 'hntp')):
            self.assertEqual(getattr(nut.parse(code), 'kind', None) if kind else None, kind)
        for code in ('HNTAP5-5', 'HNTAJ5-5', 'HNTRP5-5', 'HNTR5-5'):
            with self.assertRaises(ValueError):
                nut.parse(code)


class Geometry(unittest.TestCase):
    def test_tables_and_recipes(self):
        for design in DESIGNS:
            for name, rows in tables.tables(design).items():
                with (GEN / 'parametric' / design / 'tables' / name).open(newline='') as stream:
                    self.assertEqual(list(csv.reader(stream)), [[str(c) for c in r] for r in rows], name)
            commands = json.loads((GEN / 'parametric' / design / f'{design}.recipe.json').read_text())['commands']
            configs = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
            for key, values in configs.items():
                v = {k.split(':')[1]: float(x) for k, x in values.items()}
                row = hnt6.SIZES[key]
                for col in hnt6_check.PRINTED:
                    self.assertEqual(v[col], float(row[col]), (key, col))
                slot = hnt6.series_values(key)
                self.assertLess(v['neck'], slot['mouth'])
                self.assertLess(v['width'], slot['cavity'])
                self.assertLess(v['crest_z'], v['shoulder'])
                self.assertGreater(v['bottom_half'], 6 / 2)        # M6 stays inside the flat tip face
                if key in hnt6.LOCK:
                    thread = v['length'] - v['hole_far']
                    self.assertEqual((v['screw_x'], thread), (3.5, 10.5))
                    self.assertGreater(thread - 3 - (v['screw_x'] + 2), 0)


def measured(part, **change):
    """The reply of a correct part, or with one feature moved."""
    s = {k: float(v) for k, v in part.spec.items() if k in hnt6_check.PRINTED + ('hole_far', 'screw_x', 'screw_d')}
    s.update(change)
    reply = {'bodies': [{'closed': True, 'volume_mm3': 1.0,
                         'bbox': {'min': [0, -s['width'] / 2, 0], 'max': [s['length'], s['width'] / 2, s['thickness']]}}]}
    lock = part.size in hnt6.LOCK
    x = s['length'] - s['hole_far'] if lock else s.get('hole_x', s['length'] / 2)
    faces = [{'kind': 'cylinder', 'axis': [0, 0, 1], 'origin': [x, 0, -1], 'radius': part.m / 2}]
    if lock:
        faces.append({'kind': 'cylinder', 'axis': [0, 0, 1], 'origin': [s['screw_x'], 0, -1], 'radius': s['screw_d'] / 2})
    side = (s['neck'] + s['width']) / 4
    faces += [{'plane_normal': [0, 0, up], 'centroid': [s['length'] / 2, y, z]} for y, z, up in
              ((0, 0, -1), (-side, s['shoulder'], 1), (side, s['shoulder'], 1), (0, s['thickness'], 1))]
    return reply, faces, [s['neck'], s['shoulder']]


class Checker(unittest.TestCase):
    def setUp(self):
        self.hole_cylinders = hnt6_check.hole_cylinders
        hnt6_check.hole_cylinders = lambda faces: [f for f in faces if 'axis' in f]
        self.addCleanup(setattr, hnt6_check, 'hole_cylinders', self.hole_cylinders)

    def failed(self, part, **change):
        return [r[1] for r in hnt6_check.evaluate(part, *measured(part, **change)).rows if r[0] is False]

    def test_correct_part_passes_and_the_outline_is_a_gap(self):
        for code in ('HNTAP6-6', 'PACK-HNTAJ6-3', 'HNTR6-4', 'HNTRP6-6'):
            part = nut.parse(code)
            rows = hnt6_check.evaluate(part, *measured(part)).rows
            self.assertEqual([r[1] for r in rows if r[0] is False], [], code)
            gap = [r for r in rows if r[0] == GAP]
            self.assertEqual(len(gap), 1, code)
            self.assertIn('never checked', gap[0][1])
            self.assertEqual('set screw hole depth is not printed' in gap[0][-1], part.size in hnt6.LOCK, code)
            # the drawings of the short and lock nuts are on the right-hand page of the spread
            self.assertEqual(part.spec['page'], '2760' if part.size == 'tap' else '2761', code)
            self.assertEqual(hnt6.TYPES[part.part_type]['page'], part.spec['page'], code)

    def test_mirror_image_fails(self):
        for code in ('HNTR6-4', 'HNTRP6-6'):          # M4 thread and M4 screw: told apart by place only
            part = nut.parse(code)
            mirrored = self.failed(part, hole_far=17 - 6.5, screw_x=17 - 3.5)
            self.assertIn('thread axis to the far end', mirrored, code)
            self.assertIn('X = 0 end to the set screw axis', mirrored, code)

    def test_swapped_letters_fail(self):
        part = nut.parse('HNTR6-6')
        self.assertTrue(self.failed(part, hole_far=3.5, screw_x=6.5))
        self.assertTrue(self.failed(part, neck=5.5, shoulder=7.8))
        self.assertTrue(self.failed(part, thickness=5.5, shoulder=6.3))
        self.assertTrue(self.failed(part, length=11.5, width=17.0))
        self.assertTrue(self.failed(nut.parse('HNTAJ6-6'), length=17.0))


if __name__ == '__main__':
    unittest.main()
