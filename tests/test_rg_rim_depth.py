"""Rim listings use only real model.edges point fields."""
import importlib
import unittest
from runtime import registry


class RGRimDepth(unittest.TestCase):
    def setUp(self):
        g = registry.find('RGW25CC')
        self.checker = importlib.import_module(g.entry('check').__module__)
        self.part = g.parse('RGW25CC')
        self.hole = dict(origin=[0, 0, 0], axis=[0, 0, 1], radius=4)

    def circle(self, z):
        return dict(start=[4, 0, z], mid=[-4, 0, z], end=[4, 0, z])

    def test_flat_full_circle(self):
        self.assertEqual(self.checker.rim_depth(
            [self.circle(40), self.circle(20)], self.hole, 40), 20)

    def test_split_sloped_rim(self):
        edges = [self.circle(40),
                 dict(start=[4, 0, 20], mid=[0, 4, 24], end=[-4, 0, 20]),
                 dict(start=[-4, 0, 20], mid=[0, -4, 16], end=[4, 0, 20])]
        self.assertEqual(self.checker.rim_depth(edges, self.hole, 40), 16)
        # A different bore's rim and a cylinder seam are not depth evidence.
        edges[1]['mid'][0] += 1
        self.assertEqual(self.checker.rim_depth(edges, self.hole, 40), 20)

    def test_missing_rim_fails_rows_without_aborting(self):
        self.assertIsNone(self.checker.rim_depth([self.circle(40)], self.hole, 40))
        from unittest.mock import patch
        def replies(design, commands, out, prefix):
            self.assertFalse(any(v.get('type') == 'edge' for c in commands
                                 for v in c['params'].get('items', [])))
            return [dict(bodies=[])] + [dict(faces=[]) for _ in range(4)] + [dict(edges=[])]
        with patch.object(self.checker, 'run_measure', side_effect=replies):
            rows = self.checker.check(self.part, None, None).rows
        rows = {r[1]: r for r in rows}
        depths = [f'Block 1 hole {j} nominal bore depth' for j in range(1, 5)]
        depths += [f'Block 1 hole {j} center thread depth, not printed, scaled' for j in (5, 6)]
        for name in depths:
            self.assertIs(rows[name][0], False, name)
            self.assertIn('Missing matched bore rims', rows[name][-1], name)
        for j in (1, 2):
            for what in ('wider diameter', 'wider bore starts at the thread end', 'wider bore ends in the rail channel'):
                self.assertIs(rows[f'Block 1 center bore {j} {what}'][0], False, (j, what))

    def test_one_missing_rim_of_a_center_bore_fails_its_row(self):
        from unittest.mock import patch
        station, top = (self.part.block['C1']/2, 0), self.part.block['H']
        start, end = self.checker.CENTER_DEPTH[self.part.size], top-self.part.rail['HR']-.3
        bore = dict(origin=[*station, 0], axis=[0, 0, 1], radius=.7*float(self.part.block['M'][1:]))

        def rows(*depths):
            edges = [dict(start=[station[0]+bore['radius'], 0, top-z], mid=[station[0]-bore['radius'], 0, top-z],
                          end=[station[0]+bore['radius'], 0, top-z]) for z in depths]
            out = self.checker.Rows()
            with patch.object(self.checker, 'hole_cylinders', lambda faces: faces):
                self.checker.center_bore_rows(out, self.part, 'Block 1', dict(max=[0, 0, top]), [bore], edges, [station], 'S17')
            return [r[0] for r in out.rows]

        self.assertEqual(rows(start, end), [True, True, True])
        self.assertEqual(rows(start), [True, True, False])
        self.assertEqual(rows(end), [True, False, False])
        self.assertEqual(rows(), [True, False, False])


class RGBoreDepthNoise(unittest.TestCase):
    """Kernel float noise on a full-depth bore passes; a real shortfall fails."""
    def rows(self, depth):
        from unittest.mock import patch
        g = registry.find('RGW25CC')
        checker = importlib.import_module(g.entry('check').__module__)
        part = g.parse('RGW25CC')
        real = checker.evaluate

        def evaluate(part, measurement, faces, counterbore_depth=None,
                     mounting_depths=(), channel_margins=(), edges=None):
            return real(part, measurement, faces, counterbore_depth,
                        [depth]*6, channel_margins, edges)
        replies = [dict(bodies=[])] + [dict(faces=[]) for _ in range(4)] + [dict(edges=[])]
        with patch.object(checker, 'run_measure', return_value=replies), \
                patch.object(checker, 'evaluate', side_effect=evaluate):
            rows = checker.check(part, None, None).rows
        return [r for r in rows if r[1].endswith('nominal bore depth')]

    def test_float_noise_passes_and_shortfall_fails(self):
        t1 = registry.find('RGW25CC').parse('RGW25CC').block['M_depth']
        noisy = self.rows(t1 - 4e-15)
        self.assertEqual(len(noisy), 4)
        self.assertTrue(all(r[0] is True for r in noisy))
        short = self.rows(t1 - 0.01)
        self.assertTrue(all(r[0] is False for r in short))
