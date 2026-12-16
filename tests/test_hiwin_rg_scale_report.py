"""Offline evidence coverage without requiring a PDF installation."""
import sys
import types
import unittest
from unittest.mock import patch

from vendors.hiwin.rg.guideway.src import vector_measurements as vm


class ScaleReport(unittest.TestCase):
    def test_all_sizes_use_their_printed_frame_and_share_only_pdf_reads(self):
        def paths(pdf, page):
            self.assertEqual(page, 0)
            if '166' in pdf:
                a, b = (100, 340), (160, 390)
            else:
                a, b = (110, 345), (195, 385)
            return [dict(op='stroke', width=.5, items=[('l', a, b)])]

        stub = types.ModuleType('runtime.proof.pdfvec')
        from unittest.mock import Mock
        stub.page_paths = Mock(side_effect=paths)
        with patch.dict(sys.modules, {'runtime.proof.pdfvec': stub}):
            rows = vm.report('excerpts')
        self.assertEqual(stub.page_paths.call_count, 2)
        self.assertEqual(len(rows), 16)
        self.assertEqual(len({(r['series'], r['size']) for r in rows}), 16)
        for row in rows:
            self.assertEqual(row['status'], 'diagnostic')
            self.assertEqual(row['source'], 'S17')
            self.assertEqual(row['page'], 166 if row['series'] == 'RGH' else 168)
            self.assertAlmostEqual(row['scale_x_vs_y'], row['scale_x']/row['scale_y'])
            self.assertAlmostEqual(row['uncertainty_x']*row['scale_x'], .25)
            self.assertAlmostEqual(row['uncertainty_y']*row['scale_y'], .25)
        self.assertNotEqual(rows[0]['scale_x'], rows[1]['scale_x'])
