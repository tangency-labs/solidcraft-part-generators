"""Diagnostic proof routing and independent mass declarations, without PDF imports."""
import importlib
import unittest

proof = importlib.import_module('vendors.hiwin.hg.guideway.src.proof')
parse = importlib.import_module('vendors.hiwin.hg.guideway.src.catalogue').parse


class HGProofTests(unittest.TestCase):
    def test_every_family_size_and_mount_has_its_own_front_view(self):
        pages = {'HGH': {'A': 40}, 'HGL': {'A': 41}, 'HGW': {'A': 42, 'B': 43, 'C': 44}}
        self.assertEqual(len(proof.BLOCK_DRAWINGS), 8+6+8*3)
        for key in proof.BLOCK_DRAWINGS:
            code = key[:5]+'C'+key[5]
            with self.subTest(code=code):
                p = parse(code)
                d = proof.drawing(code)
                self.assertAlmostEqual(d['at'], -p.block['L1']/2)
                self.assertEqual(d['page'], pages[p.series][p.mount])
                self.assertEqual(d['size_mm'], (p.block['W'], p.block['H']-p.block['H1']))
        self.assertEqual(proof.drawing('HGW20CA2R1000')['at'], 0)

    def test_borrowed_views_name_the_actual_size(self):
        for code in ('HGH20CA2R1000ZAH', 'HGR20R1000', 'HGW20CA'):
            view = proof.drawing(code)['borrowed_drawing']
            self.assertEqual(view['vendor'], 'HIWIN')
            self.assertTrue(view['drawn'].endswith('25'))
            self.assertTrue(view['requested'].endswith('20'))
        for code in ('HGH25CA', 'HGR25R1000', 'HGW25CA'):
            spec = proof.drawing(code)
            self.assertIsNone(spec['borrowed_drawing'])
            self.assertFalse(spec.get('schematic', False))

    def test_actual_size_chamfer_gap_still_fails(self):
        from runtime.proof.compare import outline_failure, distance_text
        cmp = dict(reverse_max=1.061, stroke_mm=.363, max_kept=8.882,
                   samples=100, fill=False)
        self.assertTrue(outline_failure(cmp, proof.drawing('HGH25CA')))
        self.assertIn('Catalog lines not modeled', distance_text(cmp))
        self.assertEqual(outline_failure(cmp, proof.drawing('HGW20CA')), '')

    def test_rail_plane_matches_real_end_face(self):
        from runtime.proof.section import properties
        # model.edges reply fields for the measured 20 x 17.5 rail end.
        points = [(0, -10, 0), (0, 10, 0), (0, 10, 17.5), (0, -10, 17.5)]
        edges = [dict(index=i, start=a, end=b,
                      mid=[(x+y)/2 for x, y in zip(a, b)],
                      length=sum((x-y)**2 for x, y in zip(a, b))**.5)
                 for i, (a, b) in enumerate(zip(points, points[1:]+points[:1]))]
        spec = proof.drawing('HGH20CA2R1000ZAH')
        self.assertEqual(properties({'edges': edges}, spec['plane'], spec['at'])['bbox'],
                         [-10, 10, 0, 17.5])

    def test_line_filter_keeps_all_sides_including_base(self):
        def path(a, b, width=.5, op='stroke'):
            return dict(op=op, width=width, items=[('l', a, b)])
        sides = [path((1, 1), (9, 1)), path((9, 1), (9, 9)),
                 path((9, 9), (1, 9)), path((1, 9), (1, 1))]
        noise = [path((2, 2), (8, 2), .2), path((2, 2), (8, 2), .25),
                 path((11, 1), (12, 9)), path((2, 2), (8, 2), op='fill')]
        self.assertEqual(proof.rail_paths(sides+noise, [0, 0, 10, 10], .5), sides)

    def test_mass_rows_follow_component_kind(self):
        for code, labels in [('HGR20R1000', ['Rail mass kg/m']),
                             ('HGW20CA', ['Block mass kg']),
                             ('HGW20CA2R1000', ['Block mass kg', 'Rail mass kg/m'])]:
            with self.subTest(code=code):
                rows = proof.independent(code, {}, None)
                self.assertEqual([r['item'] for r in rows], labels)
                for row in rows:
                    self.assertIsNone(row['ours'])
                    self.assertGreater(row['published'], 0)
                    self.assertTrue(row['gap'])
                    self.assertIn('S7', row['how'])

    def test_block_dimensions_use_block_envelope(self):
        rows = proof.dimensions('HGW20CA', {'bbox': [-31.5, 31.5, 4.6, 30]}, {})
        self.assertEqual([r['item'] for r in rows], ['W', 'H-H1'])
        for r in rows:
            self.assertAlmostEqual(r['ours'], r['printed'])


class CalibrationTests(unittest.TestCase):
    def test_distorted_view_reports_both_axis_uncertainties(self):
        note = proof.calibration_note(dict(pt_per_mm=3, scale_x_vs_y=2, stroke_mm=0.2))
        self.assertIn('4.000000/2.000000 pt/mm', note)
        self.assertIn('0.075000/0.150000 mm', note)
        self.assertIn('distortion is not corrected', note)

    def test_missing_or_invalid_calibration_is_a_gap(self):
        valid = dict(pt_per_mm=3, scale_x_vs_y=2, stroke_mm=0.2)
        for key in valid:
            for value in (None, 0, -1, float('nan'), float('inf'), True, '1'):
                with self.subTest(key=key, value=value):
                    self.assertTrue(proof.calibration_note(dict(valid, **{key: value})).startswith('GAP:'))
        self.assertTrue(proof.calibration_note({}).startswith('GAP:'))

    def test_notes_never_claim_default_perfect_scale(self):
        for code in ('HGR20R1000', 'HGW20CA'):
            notes = ' '.join(proof.notes(code, {}, {}))
            self.assertIn('no drawing calibration is claimed', notes)
            self.assertNotIn('1.000000', notes)
