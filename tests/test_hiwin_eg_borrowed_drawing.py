"""Name the size represented by each EG proof section's catalog artwork."""
import unittest

from vendors.hiwin.eg.guideway.src import proof


class BorrowedDrawing(unittest.TestCase):
    def test_each_view_load_mount_and_size(self):
        for size in ('15', '20', '25', '30', '35'):
            cases = [(f'EGR{size}R1000', 58),
                     (f'EGH{size}CA2R460ZBP', 58)]
            cases += [(f'{series}{size}{load}{mount}', page)
                      for series, mount, page in
                      [('EGH', 'A', 57), ('EGW', 'A', 58), ('EGW', 'B', 59)]
                      for load in ('C', 'S')]
            for code, page in cases:
                with self.subTest(code=code):
                    spec = proof.drawing(code)
                    self.assertEqual(spec['page'], page+2)
                    if size == '25':
                        self.assertIsNone(spec.get('borrowed_drawing'))
                    else:
                        self.assertEqual(spec['borrowed_drawing'], dict(
                            vendor='HIWIN', drawn='EG25', requested=f'EG{size}',
                            page=page))
