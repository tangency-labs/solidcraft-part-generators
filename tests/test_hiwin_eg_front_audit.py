"""Offline front-wall selection and uncertainty regression; no PDF dependency."""
import unittest
from vendors.hiwin.eg.guideway.src import front_audit


class FrontWallAudit(unittest.TestCase):
    def test_endpoints_not_corner_controls_or_internal_walls(self):
        slopes = [('l', [(-19, -8), (-22, 2)]),
                  ('l', [(22, 2), (19, -8)])]
        noise = [('c', [(-22, 2), (-23, 4), (-24, 5), (-25, 5)]),
                 ('l', [(2, -8), (3, 5)]),
                 ('l', [(26, 5), (26, 10)])]
        result = front_audit.slope_widths(slopes+noise, 52, 19.5)
        self.assertEqual(result, dict(lower_width=38, upper_width=44))
        moved = [('l', [(x+1 if x > 0 else x, y) for x, y in pts])
                 for kind, pts in slopes]
        self.assertEqual(front_audit.slope_widths(moved, 52, 19.5),
                         dict(lower_width=39, upper_width=45))
        for invalid in (slopes[:1], slopes+slopes[:1], noise):
            with self.assertRaises(ValueError):
                front_audit.slope_widths(invalid, 52, 19.5)

    def test_every_size_has_two_endpoint_uncertainty_and_printed_scales(self):
        calls = []
        def measure(code, path, spec):
            calls.append((code, path.name, spec))
            w, h = spec['size_mm']
            return dict(segments=[('l', [(-w*.4, -h*.4), (-w*.45, h*.2)]),
                                  ('l', [(w*.4, -h*.4), (w*.45, h*.2)])],
                        scale_x_vs_y=1.1, stroke_axes_mm=[.3, .4])
        rows = list(front_audit.audit('unused', measure))
        self.assertEqual({r['size'] for r in rows}, {'15','20','25','30','35'})
        self.assertTrue(all(r['uncertainty'] == .3 for r in rows))
        self.assertTrue(all(r['ratio'] == 1.1 for r in rows))
        for code, name, spec in calls:
            raw = front_audit._EGW[code[3:5]]
            self.assertEqual(spec['size_mm'],
                             (float(raw['W']), float(raw['H'])-float(raw['H1'])))
            self.assertEqual((name, spec['page']), ('hiwin2024_p058.pdf', 0))

    def test_bottom_mount_uses_its_own_artwork(self):
        calls = []
        def measure(code, path, spec):
            calls.append((code, path.name, spec))
            w, h = spec['size_mm']
            return dict(segments=[('l', [(-w*.4, -h*.4), (-w*.45, h*.2)]),
                                  ('l', [(w*.4, -h*.4), (w*.45, h*.2)])],
                        scale_x_vs_y=.95, stroke_axes_mm=[.5, .2])
        rows = list(front_audit.audit('unused', measure, mount='B'))
        self.assertEqual(len(rows), 5)
        self.assertEqual({r['size'] for r in rows}, {'15', '20', '25', '30', '35'})
        for row, (code, name, spec) in zip(rows, calls):
            self.assertTrue(code.endswith('SB'))
            self.assertEqual(name, 'hiwin2024_p059.pdf')
            self.assertEqual(spec['page'], 0)
            self.assertEqual(spec['clip'], [89, 349, 185, 384])
            self.assertNotEqual(spec['clip'], front_audit.CLIP)
            self.assertEqual(row['uncertainty'], .5)
            self.assertEqual(row['ratio'], .95)
