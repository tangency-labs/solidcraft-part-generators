"""Proof routing and two-axis contracts without importing PDF dependencies."""
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'vendors/hiwin/cg/guideway/src'
PACKAGE = 'cg_proof_test_package'


def load_hooks():
    package = types.ModuleType(PACKAGE)
    package.__path__ = [str(SRC)]
    sys.modules[PACKAGE] = package
    name = PACKAGE + '.proof'
    spec = importlib.util.spec_from_file_location(name, SRC / 'proof.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class CGProof(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(sys.modules, {'pypdf': None}):
            cls.hooks = load_hooks()

    def test_every_bottom_rail_size_has_end_view(self):
        self.assertEqual(set(self.hooks.DRAWINGS), {'15', '20', '25', '30', '35', '45'})
        for size in self.hooks.DRAWINGS:
            length = 570 if size == '45' else 280
            spec = self.hooks.drawing(f'CGR{size}T{length}C')
            self.assertEqual((spec['page'], spec['plane'], spec['at']), (151, 'y', 0))
            self.assertEqual(spec['stroke_pt'], .5)
            self.assertEqual(spec['origin_mm'], (0, spec['size_mm'][1]/2))

    def test_every_top_rail_size_has_calibrated_end_view(self):
        self.assertEqual(set(self.hooks.TOP_DRAWINGS), set(self.hooks.DRAWINGS))
        for size in self.hooks.TOP_DRAWINGS:
            length = 570 if size == '45' else 280
            code = f'CGR{size}R{length}C'
            spec = self.hooks.drawing(code)
            row = self.hooks.BLOCKS[f'CGH{size}CA']
            self.assertEqual((spec['page'], spec['plane'], spec['at']), (151, 'y', 0))
            self.assertEqual(spec['size_mm'], (float(row['WR']), float(row['HR'])))
            self.assertIn('p.149', spec['source_html'])
            width, height = spec['size_mm']
            rows = self.hooks.dimensions(code, {'bbox': [0, height, -width/2, width/2]}, {})
            self.assertTrue(all(r['ours'] == r['printed'] for r in rows))
            self.assertTrue(all('p.145' in r['note'] for r in rows))
            notes = ' '.join(self.hooks.notes(code, {}, {'scale_x_vs_y': 1, 'stroke_mm': .2}))
            self.assertIn('p.149', notes)

    def test_unestablished_views_are_explicitly_refused(self):
        for code in ('CGH25CA1T280Z0C', 'CGR25T280C+CS'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, 'overlay currently covers'):
                self.hooks.drawing(code)

    def test_every_block_model_has_an_end_view_on_its_own_page(self):
        pages = {'145': 147, '146': 148, '147': 149, '148': 150}
        self.assertEqual(len(self.hooks.BLOCK_DRAWINGS), 42)
        for model in self.hooks.BLOCK_DRAWINGS:
            row = self.hooks.BLOCKS[model]
            with self.subTest(model=model):
                spec = self.hooks.drawing(model + 'Z0C')
                self.assertEqual(spec['page'], pages[row['page']])
                self.assertEqual(spec['size_mm'], (float(row['W']), float(row['H'])))
                self.assertEqual(spec['at'], float(row['L']))
                left, top, right, bottom = spec['clip']
                # The drawn aspect stays near the printed one (schematic views).
                self.assertAlmostEqual((right-left-2)/(bottom-top-2)/(spec['size_mm'][0]/spec['size_mm'][1]),
                                       1, delta=.2)

    def test_schematic_flag_uses_each_sizes_printed_values(self):
        from runtime.proof.compare import overlay_note
        for model in self.hooks.BLOCK_DRAWINGS:
            code = model + 'Z0C'
            with self.subTest(model=model):
                spec = self.hooks.drawing(code)
                result = dict(segments=[], all_paths_mm=[], clip_mm=[],
                              pt_per_mm=2, scale_x_vs_y=1.09, stroke_mm=.25)
                with patch('runtime.proof.drawing.outline', return_value=result):
                    with patch.object(self.hooks, 'block_outline', return_value=[]):
                        self.hooks.outline(code, None, spec)
                self.assertTrue(spec['schematic'])
                self.assertIn('schematic', overlay_note(spec))
                text = ' '.join(self.hooks.notes(code, {}, result))
                self.assertIn('not to scale for this size', text)
                row = self.hooks.BLOCKS[model]
                for label in ('W', 'H'):
                    self.assertIn(f"printed {label}={float(row[label]):g} mm", text)
                self.assertNotIn('borrowed_drawing', spec)

    def test_audited_size_25_block_views_are_not_to_scale(self):
        for model, ratio, stroke in (('CGH25CA', 1.060596182, .269286),
                                    ('CGL25CA', 1.093744049, .272860),
                                    ('CGW25CA', 1.071412849, .282109)):
            with self.subTest(model=model):
                disagreements = self.hooks.proportion_disagreements(
                    model + 'Z0C', dict(scale_x_vs_y=ratio, stroke_mm=stroke))
                self.assertEqual([r[0] for r in disagreements], ['W', 'H'])

    def test_scale_threshold_and_rail_are_not_blanket_exemptions(self):
        for ratio, expected in ((1, False), (1.001, False), (1.09, True)):
            spec = self.hooks.drawing('CGH25CAZ0C')
            result = dict(segments=[], all_paths_mm=[], clip_mm=[],
                          pt_per_mm=2, scale_x_vs_y=ratio, stroke_mm=.25)
            with patch('runtime.proof.drawing.outline', return_value=result):
                with patch.object(self.hooks, 'block_outline', return_value=[]):
                    self.hooks.outline('CGH25CAZ0C', None, spec)
            self.assertEqual(spec['schematic'], expected)
        rail = self.hooks.drawing('CGR25R280P')
        self.assertNotIn('schematic', rail)
        self.assertEqual(self.hooks.proportion_disagreements(
            'CGR25R280P', dict(scale_x_vs_y=1.026151257, stroke_mm=.253204)), [])

    def test_block_filter_keeps_bottom_and_drops_disconnected_details(self):
        contour = [['l', [(-5, 2), (-5, 10)]],
                   ['l', [(-5, 10), (5, 10)]],
                   ['l', [(5, 10), (5, 2)]],
                   ['l', [(-5, 2), (-2, 2)]],
                   ['l', [(2, 2), (5, 2)]]]
        details = [['l', [(-2, 0), (2, 0)]],
                   ['l', [(-1, 5), (1, 5)]]]
        self.assertEqual(self.hooks.block_outline(contour + details, .001), contour)

    def test_filter_retains_opening_at_base_but_not_rail_below_it(self):
        outer = [['l', [(-5, 2), (-5, 10)]], ['l', [(-5, 10), (5, 10)]],
                 ['l', [(5, 10), (5, 2)]]]
        opening = [['l', [(-2, 2.1), (-2, 5)]], ['l', [(-2, 5), (2, 5)]],
                   ['l', [(2, 5), (2, 2.1)]]]
        rail = [['l', [(-2, 0), (2, 0)]]]
        self.assertEqual(self.hooks.block_outline(outer + opening + rail, .001, .2),
                         outer + opening)

    def test_filter_keeps_disconnected_base_stroke(self):
        outer = [['l', [(-5, 2), (-5, 10)]], ['l', [(-5, 10), (5, 10)]],
                 ['l', [(5, 10), (5, 2)]]]
        base = [['l', [(-4, 2), (4, 2)]]]
        self.assertEqual(self.hooks.block_outline(outer + base, .001), outer + base)

    def test_longest_outer_flank_is_kept_in_both_orders(self):
        # CGL has a long left flank whose interior meets the top contour.
        top = [['l', [(-5.1, 8), (5, 8)]], ['l', [(5, 8), (5, 2)]],
               ['l', [(5, 2), (2, 2)]],
               ['l', [(-5.1, 8), (-5.1, 10)]]]
        flank = [['l', [(-5, 2), (-5, 9)]],
                 ['l', [(-5, 2), (-2, 2)]]]
        detail = [['l', [(-1, 4), (1, 4)]]]
        for segments in (top + flank + detail, flank + top + detail):
            self.assertEqual(self.hooks.block_outline(segments, .001, .2),
                             [s for s in segments if s not in detail])

    def test_nearby_seal_stays_disconnected(self):
        outer = [['l', [(-5, 2), (-5, 10)]],
                 ['l', [(-5, 10), (5, 10)]],
                 ['l', [(5, 10), (5, 2)]]]
        seal = [['l', [(-4.9, 3), (-4.9, 9)]]]
        self.assertEqual(self.hooks.block_outline(outer + seal, .001), outer)

    def test_real_rear_cap_faces_have_closed_sections(self):
        import json
        from runtime.proof.section import properties
        # Real model.edges replies contain start/mid/end, not invented face boxes.
        fixture = json.loads((ROOT / 'tests/fixtures/cg_real_replies.json').read_text())
        for code in ('CGH25CAZ0C', 'CGL25CAZ0C', 'CGW25CAZ0C'):
            recording = fixture[code]
            edges = next(reply for session in recording for reply in session['replies']
                         if isinstance(reply, dict) and 'edges' in reply)
            spec = self.hooks.drawing(code)
            self.assertEqual(spec['at'], 84)
            edges = {'edges': [dict(edge, index=i) for i, edge in enumerate(edges['edges'])]}
            props = properties(edges, spec['plane'], spec['at'])
            self.assertGreater(props['area'], 0)

    def test_block_dimensions_and_notes_name_their_page(self):
        rows = self.hooks.dimensions('CGH25CAZ0C', {'bbox': [6.1, 40, -24, 24]}, {})
        self.assertEqual([r['item'] for r in rows], ['W', 'H-H1'])
        text = ' '.join(self.hooks.notes('CGH25CAZ0C', {}, {'scale_x_vs_y': 1.05, 'stroke_mm': .2}))
        self.assertIn('p.145', text)
        self.assertIn('printed W and H', text)

    def test_printed_dimensions_use_measured_section_bounds(self):
        rows = self.hooks.dimensions('CGR25T280C', {'bbox': [0, 24, -11, 11]}, {})
        self.assertEqual([(r['item'], r['printed'], r['ours']) for r in rows],
                         [('WR', 23, 22), ('HR', 24.25, 24)])
        self.assertTrue(all(r['drawing'] is None for r in rows))

    def test_notes_report_scale_and_half_stroke_without_match_claim(self):
        notes = ' '.join(self.hooks.notes('CGR25T280C', {},
                                        {'scale_x_vs_y': 1.023, 'stroke_mm': .26}))
        self.assertIn('1.023000', notes)
        self.assertIn('0.130000 mm', notes)
        self.assertIn('declared GAP', notes)
        self.assertIn('no drawing match is claimed', notes)

    def test_cited_scale_audit_matches_two_printed_axes(self):
        import csv
        with (SRC.parent / 'data/end-view-scales.csv').open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual({r['size'] for r in rows}, set(self.hooks.DRAWINGS))
        for row in rows:
            width, height = self.hooks.DRAWINGS[row['size']]['size_mm']
            sx = float(row['width_pt'])/width
            sy = float(row['height_pt'])/height
            self.assertAlmostEqual(float(row['scale_x_pt_mm']), sx, places=8)
            self.assertAlmostEqual(float(row['scale_y_pt_mm']), sy, places=8)
            self.assertAlmostEqual(float(row['scale_ratio']), sx/sy, places=8)
            self.assertAlmostEqual(float(row['half_stroke_mm']), .5*float(row['stroke_pt'])/((sx+sy)/2), places=8)
            self.assertEqual((row['source'], row['page']), ('S149', '149'))

    def test_outline_swaps_pdf_xz_into_section_zx(self):
        drawing = types.ModuleType('runtime.proof.drawing')
        drawing.outline = lambda *args: dict(
            segments=[['l', [(1, 2), (3, 4)]]],
            all_paths_mm=[['stroke', .2, [['l', [(1, 2), (3, 4)]]]]],
            clip_mm=[(-5, 0), (5, 10)])
        with patch.dict(sys.modules, {'runtime.proof.drawing': drawing, 'pypdf': None}):
            import runtime.proof
            with patch.object(runtime.proof, 'drawing', drawing, create=True):
                result = self.hooks.outline('CGR25T280C', None, self.hooks.drawing('CGR25T280C'))
        self.assertEqual(result['segments'], [['l', [(2, 1), (4, 3)]]])
        self.assertEqual(result['all_paths_mm'][0][2], result['segments'])
        self.assertEqual(result['raster_clip_mm'], [(-5, 0), (5, 10)])
        self.assertEqual(result['clip_mm'], [(0, -5), (10, 5)])
        self.assertEqual(result['raster_transform'], [0, -1, -1, 0, 0, 0])


class CGShots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_hooks()
        import importlib
        cls.shots = importlib.import_module(PACKAGE + '.shots')
        cls.guideway = importlib.import_module(PACKAGE + '.guideway')

    def test_bottom_rail_camera_uses_bottom_rail_height(self):
        for size, row in self.shots.BOTTOM.items():
            length = 570 if size == '45' else 280
            part = self.guideway.parse(f'CGR{size}T{length}C')
            camera = self.shots.views(part)[0][1]
            self.assertEqual(camera['target'], [0, length/2, float(row['HR'])/2])

    def test_block_camera_includes_seals_and_nipple(self):
        for model, row in self.guideway.BLOCKS.items():
            for suffix in ('', '+DD'):
                with self.subTest(model=model, suffix=suffix):
                    part = self.guideway.parse(model + 'Z0C' + suffix)
                    length = self.guideway.sealed_length(model, part.options)
                    nipple = float(row['G'])
                    camera = self.shots.views(part)[0][1]
                    self.assertEqual(camera['target'][1], (length-nipple)/2)
                    self.assertGreaterEqual(camera['distance'], 2.5*(length+nipple))

    def test_assembly_camera_uses_full_rail_length(self):
        part = self.guideway.parse('CGH25CA2R460ZAC')
        camera = self.shots.views(part)[0][1]
        self.assertEqual(camera['target'][1], 230)
        self.assertGreaterEqual(camera['distance'], 1150)
