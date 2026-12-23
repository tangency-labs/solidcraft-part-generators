"""Crisscross (P) wrench access holes on the HFS 5 series (S3 p.759).

The p.759 drawings of LCP / RCP (and the two and three row forms) show one hole in a horizontal and one in a vertical slot at each
H / J / K position, so P is horizontal and vertical drilling at the same positions. These tests pin that reading and show that a
part drilled one way only, or at the wrong position, fails the check.
"""
import importlib
import unittest
from unittest.mock import patch

hfs = importlib.import_module('vendors.misumi.hfs.extrusion.src.check')
ext = importlib.import_module('vendors.misumi.hfs.extrusion.src.ext')

H, V = [0, 1, 0], [0, 0, 1]


def rows(part, holes):
    """Check rows for a fake inspection whose only cylinders are the given (x, axis) wrench holes."""
    width, height = part.spec.extent
    area = hfs.pr.expected_area(part.spec)
    polar = sum(hfs.pr.expected_moments(part.spec))
    # each drilled hole leaves wall faces in both slot lips
    faces = [dict(cylinder=dict(radius=part.wrench_d / 2, axis=a, origin=[x, 0, 0]), centroid=[x, side * 9 * a[1], side * 9 * a[2]])
             for x, a in holes for side in (-1, 1)]

    def measure(_sc, commands, _out, _slug):
        return [
            dict(body_count=1, bodies=[dict(closed=True, bbox=dict(min=[0, -width / 2, -height / 2], max=[part.length, width / 2, height / 2]),
                 volume_mm3=area * part.length, mass_g=1)], total=dict(mass_g=1)),
            dict(faces=faces), dict(threads=[]), dict(items=[dict(area_mm2=area)]),
            dict(part_number=part.code), {},
            *[dict(distance_mm=spec) for _, spec, _, _ in hfs.probes(part, hfs.clear_x(part))],
            dict(inertia_g_mm2=[[polar / area, 0, 0], [0, 0, 0], [0, 0, 0]])]
    with patch.object(hfs, 'run_measure', measure):
        return {r[1]: r for r in hfs.check(part, None, None).rows}


def wrench_rows(r):
    return {k: v for k, v in r.items() if k.startswith('wrench ')}


class Crisscross(unittest.TestCase):
    def test_the_voron_z_extrusion_code_parses(self):
        part = ext.parse('HFSB5-2020-470-LCP-RCP')
        self.assertEqual({s: (w['rows'], w['orient']) for s, w in part.wrench.items()}, {'L': (1, 'P'), 'R': (1, 'P')})
        self.assertEqual(ext.wrench_positions(part, 'L'), [10.0])
        self.assertEqual(ext.wrench_positions(part, 'R'), [460.0])
        self.assertIn('crisscross', part.description)

    def test_both_directions_at_the_same_positions_pass(self):
        part = ext.parse('HFS5-2020-300-LEP-RCV')
        xs = ext.wrench_positions(part, 'L')
        self.assertEqual(xs, [10.0, 30.0, 50.0])
        holes = [(x, a) for x in xs for a in (H, V)] + [(x, V) for x in ext.wrench_positions(part, 'R')]
        got = wrench_rows(rows(part, holes))
        self.assertIn('wrench L horizontal: hole count', got)
        self.assertIn('wrench L vertical: hole count', got)
        self.assertIn('wrench R: hole count', got)              # a plain V end keeps its row names
        self.assertTrue(all(v[0] for v in got.values()), [k for k, v in got.items() if not v[0]])

    def test_wrong_layout_one_direction_only_fails(self):
        part = ext.parse('HFSB5-2020-470-LCP-RCP')
        for missing in (H, V):
            keep = V if missing is H else H
            holes = [(x, keep) for s in 'LR' for x in ext.wrench_positions(part, s)]
            got = wrench_rows(rows(part, holes))
            name = 'horizontal' if missing is H else 'vertical'
            with self.subTest(missing=name):
                self.assertFalse(got[f'wrench L {name}: hole count'][0])
                self.assertFalse(got[f'wrench R {name}: hole count'][0])

    def test_wrong_layout_directions_at_different_positions_fails(self):
        part = ext.parse('HFSB5-2020-470-LCP-RCP')
        holes = [(10.0, H), (30.0, V), (460.0, H), (460.0, V)]      # the left vertical hole one J too far in
        got = wrench_rows(rows(part, holes))
        self.assertTrue(got['wrench L horizontal: hole 1 position'][0])
        self.assertFalse(got['wrench L vertical: hole 1 position'][0])
        self.assertTrue(got['wrench R vertical: hole 1 position'][0])

    def test_h_and_v_codes_keep_their_row_names(self):
        part = ext.parse('HFS5-2020-100-LCH')
        got = wrench_rows(rows(part, [(10.0, H)]))
        self.assertEqual(sorted(got), ['wrench L: diameter', 'wrench L: distance off the center line', 'wrench L: hole 1 position', 'wrench L: hole count',
                                        'wrench L: holes through both walls'])
        self.assertTrue(all(v[0] for v in got.values()))


if __name__ == '__main__':
    unittest.main()
