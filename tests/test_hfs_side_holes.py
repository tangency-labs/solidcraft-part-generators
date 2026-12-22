"""The wrench hole and end tap rows on a changed reply: each wrong part here passed the 0.20.2 checker (S3 p.759, S2 p.757)."""
import copy
import importlib
import unittest
from unittest.mock import patch

hfs = importlib.import_module('vendors.misumi.hfs.extrusion.src.check')
ext = importlib.import_module('vendors.misumi.hfs.extrusion.src.ext')

H, V = [0, 1, 0], [0, 0, 1]


def reply(part):
    """The faces and threads of a correctly built part, as far as these rows read them."""
    faces = []
    for side, w in part.wrench.items():
        for x in ext.wrench_positions(part, side):
            for name, axis in (('H', H), ('V', V)):
                if w['orient'] in (name, 'P'):
                    faces += [dict(cylinder=dict(radius=part.wrench_d / 2, axis=axis, origin=[x, 0, 0]),
                                   centroid=[x, s * 9 * axis[1], s * 9 * axis[2]]) for s in (-1, 1)]
    name, depth = part.spec.tap
    bores = hfs.pr.tap_bores(part.spec) if part.spec.free else list(part.spec.bores)
    threads = [dict(designation=name, axis=[1, 0, 0] if side == 'L' else [-1, 0, 0], axis_point=[0 if side == 'L' else part.length, bx, by],
                    start=0, end=depth)
               for side in part.end_tap for bx, by, d in bores for _ in range(hfs.pr.tap_arcs(part.spec, (bx, by, d)))]
    return faces, threads


def failed(part, faces, threads):
    """The names of the failing side hole, wrench and thread rows."""
    width, height = part.spec.extent
    area = hfs.pr.expected_area(part.spec)

    def measure(_sc, commands, _out, _slug):
        return [dict(body_count=1, bodies=[dict(closed=True, bbox=dict(min=[0, -width / 2, -height / 2], max=[part.length, width / 2, height / 2]),
                     volume_mm3=area * part.length, mass_g=1)], total=dict(mass_g=1)),
                dict(faces=faces), dict(threads=threads), dict(items=[dict(area_mm2=area)]), dict(part_number=part.code), {},
                *[dict(distance_mm=spec) for _, spec, _, _ in hfs.probes(part, hfs.clear_x(part))],
                dict(inertia_g_mm2=[[0, 0, 0], [0, 0, 0], [0, 0, 0]])]
    with patch.object(hfs, 'run_measure', measure):
        rows = hfs.check(part, None, None).rows
    return {r[1] for r in rows if not r[0] and r[1].startswith(('side holes', 'wrench ', 'tap ', 'threads'))}


class SideHoles(unittest.TestCase):
    def setUp(self):
        self.part = ext.parse('HFS5-2020-300-LCH')
        self.faces, _ = reply(self.part)
        self.extra = 'side holes: none besides the requested wrench holes'

    def moved(self, **change):
        faces = copy.deepcopy(self.faces)
        for f in faces:
            f['cylinder'].update(change)
        return faces

    def test_correct_replies_pass(self):
        for code in ('HFS5-2020-300-LCH', 'HFS5-2020-300-LEP-RCV-FR', 'HFS5-2020-300-TPW', 'HFS5-4040-300-LTP', 'HFS5-2525-300-RTP', 'HFS5-2020-300'):
            part = ext.parse(code)
            self.assertEqual(failed(part, *reply(part)), set(), code)

    def test_an_extra_hole_on_the_other_end_fails(self):
        other, _ = reply(ext.parse('HFS5-2020-300-RCH'))
        self.assertIn(self.extra, failed(self.part, self.faces + other, []))

    def test_an_extra_hole_in_the_other_direction_fails(self):
        other, _ = reply(ext.parse('HFS5-2020-300-LCV'))
        self.assertEqual(failed(self.part, self.faces + other, []), {self.extra})

    def test_a_side_hole_on_a_plain_part_fails(self):
        self.assertEqual(failed(ext.parse('HFS5-2020-300'), self.faces, []), {self.extra})

    def test_a_hole_through_one_wall_fails(self):
        for one in ([f for f in self.faces if f['centroid'][1] > 0], [f for f in self.faces if f['centroid'][1] < 0]):
            self.assertEqual(failed(self.part, one, []), {'wrench L: holes through both walls'})

    def test_a_hole_offset_sideways_fails(self):
        self.assertEqual(failed(self.part, self.moved(origin=[10, 0, 0.5]), []), {'wrench L: distance off the center line'})


class DashedCells(unittest.TestCase):
    def test_reader_and_checker_say_not_offered(self):
        from runtime import registry
        from tests import rhai_reader
        generator = next(g for g in registry.generators() if g.id == 'misumi.hfs.extrusion')
        for code, page in (('HFSR5-404020-500-LCH', 'p.759'), ('HFS6-50100-500-LCV-X5', 'p.760'), ('EFS6-30300-500-RWP-X8', 'p.760'),
                           ('HFS8-80160-500-RCP', 'p.760'), ('HFSB8-80160-500-LCP', 'p.760')):
            with self.assertRaises(ValueError) as caught:
                generator.parse(code)
            self.assertIn('not offered', str(caught.exception), code)
            self.assertIn(page, str(caught.exception), code)
            self.assertEqual(rhai_reader.read(generator.dir, code), (None, str(caught.exception)), code)
        for code in ('HFS6-50100-500-LCH-X5', 'HFSB6-50100-500-LCV-X5', 'HFSB8-80160-500-RCP'):
            with self.assertRaisesRegex(ValueError, 'not modeled yet'):
                generator.parse(code)


class EndTaps(unittest.TestCase):
    def test_a_tap_beside_its_bore_fails(self):
        for code in ('HFS5-2020-300-LTP', 'HFS5-4040-300-RTP'):
            part = ext.parse(code)
            faces, threads = reply(part)
            threads[0]['axis_point'][1] += 1
            got = failed(part, faces, threads)
            self.assertEqual([name.split(' on ')[0] for name in got], [f'tap {part.end_tap}: {part.spec.tap[0]}'], code)

    def test_two_taps_in_one_bore_fail(self):
        part = ext.parse('HFS5-4040-300-LTP')
        faces, threads = reply(part)
        threads[1] = copy.deepcopy(threads[0])
        self.assertEqual(len(failed(part, faces, threads)), 2)

    def test_a_thread_on_the_end_not_ordered_fails(self):
        for code, ordered in (('HFS5-2020-300-LTP', 'HFS5-2020-300-TPW'), ('HFS5-2020-300-RTP', 'HFS5-2020-300-TPW'), ('HFS5-2020-300', 'HFS5-2020-300-LTP')):
            part = ext.parse(code)
            faces, threads = reply(ext.parse(ordered))
            self.assertIn('threads: none besides the requested end taps', failed(part, faces, threads), code)


if __name__ == '__main__':
    unittest.main()
