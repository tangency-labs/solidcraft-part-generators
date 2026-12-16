"""Scale audit remains usable offline without importing optional PDF tools."""
import unittest
from vendors.hiwin.eg.guideway.src import drawing_audit


class DrawingAudit(unittest.TestCase):
    def test_all_sizes_and_views_use_single_page_sources(self):
        calls = []

        def measure(code, path, spec):
            calls.append((code, path.name, spec))
            return {'scale_x_vs_y': 1.25, 'stroke_axes_mm': [.2, .4]}

        rows = list(drawing_audit.audit('unused', measure))
        self.assertEqual(len(rows), 35)
        self.assertEqual(len({r['code'] for r in rows}), 35)
        for row, (code, filename, spec) in zip(rows, calls):
            with self.subTest(code=code):
                self.assertEqual(filename, f"hiwin2024_p{row['page']:03}.pdf")
                self.assertEqual(spec['page'], 0)
                self.assertEqual(row['uncertainty'], .2)
                self.assertEqual(row['ratio'], 1.25)
                self.assertGreater(row['width'], 0)
                self.assertGreater(row['height'], 0)
        self.assertEqual({r['page'] for r in rows}, {57, 58, 59})
