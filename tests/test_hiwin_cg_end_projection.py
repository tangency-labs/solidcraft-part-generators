"""Measured multi-body end projections without PDF dependencies."""
import math
import sys
import unittest
from unittest.mock import patch
from test_hiwin_cg_proof import load_hooks, PACKAGE
import importlib


class CGEndProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(sys.modules, {'pypdf': None}):
            load_hooks()
            cls.module = importlib.import_module(PACKAGE + '.end_projection')

    def test_every_body_is_required_and_longitudinal_position_is_discarded(self):
        measurement = {'bodies': [{'name': 'rail'}, {'name': 'block'}]}
        line = lambda y: {'edges': [dict(start=[-2, y, 1], end=[2, y, 1],
                                        mid=[0, y, 1], length=4)]}
        result = self.module.project(measurement, {'rail': line(0), 'block': line(200)})
        self.assertEqual(set(result), {'rail', 'block'})
        self.assertEqual(result['rail'], [[(-2, 1), (2, 1)]])
        self.assertEqual(result['rail'], result['block'])
        with self.assertRaisesRegex(ValueError, 'Missing measured edges for body block'):
            self.module.project(measurement, {'rail': line(0)})
        with self.assertRaisesRegex(ValueError, 'measured bodies'):
            self.module.project({}, {})

    def test_body_identity_errors_stop_before_querying_geometry(self):
        for names in (['rail', 'rail'], [''], [None], ['   ']):
            with self.subTest(names=names):
                measurement = {'bodies': [{'name': name} for name in names]}
                with self.assertRaisesRegex(ValueError, 'unique, nonempty'):
                    self.module.project(measurement, {})
                with patch('runtime.check.run_measure') as measure:
                    with self.assertRaisesRegex(ValueError, 'unique, nonempty'):
                        self.module.write_from_build({'measure': measurement}, None, 'local')
                    measure.assert_not_called()

    def test_wrapped_edge_replies_and_missing_geometry(self):
        measurement = {'bodies': [{'name': 'rail'}]}
        reply = {'edges': [dict(start=[0, 0, 0], mid=[1, 0, 0],
                                end=[2, 0, 0], length=2)]}
        expected = {'rail': [[(0, 0), (2, 0)]]}
        self.assertEqual(self.module.project(measurement, {'rail': [reply]}), expected)
        for invalid in (None, [], [reply, reply], [None], {}):
            with self.subTest(reply=invalid):
                with self.assertRaisesRegex(ValueError, 'Missing measured edges'):
                    self.module.project(measurement, {'rail': invalid})

    def test_arc_in_oblique_plane_preserves_measured_points(self):
        edge = dict(start=[1, 0, 0], mid=[0, .6, .8], end=[-1, 0, 0], length=math.pi)
        points = self.module.sample(edge)
        for got, expected in ((points[0], edge['start']), (points[64], edge['mid']),
                              (points[-1], edge['end'])):
            self.assertLess(math.dist(got, expected), 1e-12)
        with self.assertRaisesRegex(ValueError, 'not a circular arc'):
            self.module.sample(dict(edge, length=4))

    def test_full_circle_requires_measured_axis(self):
        edge = dict(start=[1, 0, 0], mid=[-1, 0, 0], end=[1, 0, 0], length=2*math.pi)
        with self.assertRaisesRegex(ValueError, 'measured axis'):
            self.module.sample(edge)
        points = self.module.sample(dict(edge, axis=[0, 1, 0]))
        self.assertEqual(len(points), 129)
        self.assertTrue(all(abs(math.hypot(p[0], p[2])-1) < 1e-12 for p in points))

    def test_overlay_routes_assembly_to_block_page_and_keeps_both_bodies(self):
        import types
        from unittest.mock import MagicMock
        drawing = types.ModuleType('runtime.proof.drawing')
        drawing.outline = MagicMock(return_value=dict(
            segments=[['l', [(-3, 0), (3, 0)]]], scale_x_vs_y=1.05, stroke_mm=.2))
        drawing.bezier = MagicMock()
        measurement = {'bodies': [{'name': 'rail'}, {'name': 'block'}]}
        reply = {'edges': [dict(start=[-2, 0, 1], mid=[0, 0, 1], end=[2, 0, 1], length=4)]}
        output = MagicMock()
        with patch.dict(sys.modules, {'runtime.proof.drawing': drawing, 'pypdf': None}):
            import runtime.proof
            with patch.object(runtime.proof, 'drawing', drawing, create=True), \
                    patch.object(self.module, 'Path', return_value=output):
                self.module.write_overlay('CGH25CA1R280Z0C', measurement,
                                          {'rail': reply, 'block': reply}, None, 'local')
        self.assertEqual(drawing.outline.call_args.args[1], 147)
        text = output.__truediv__.return_value.write_text.call_args.args[0]
        self.assertEqual(text.count('stroke="#d23"'), 2)
        self.assertIn('Scale x/y 1.050000', text)
        self.assertIn('half-stroke uncertainty 0.100000 mm', text)

    def test_build_adapter_queries_each_measured_body(self):
        build = dict(code='CGH25CA1R280Z0C', host='inserted.sc',
                     measure={'bodies': [{'name': 'rail'}, {'name': 'block'}]})
        replies = [{'edges': ['rail edge']}, {'edges': ['block edge']}]
        with patch('runtime.check.run_measure', return_value=replies) as measure, \
                patch.object(self.module, 'write_overlay') as overlay:
            self.module.write_from_build(build, None, 'local')
            commands = measure.call_args.args[1]
            self.assertEqual([c['params']['body'] for c in commands], ['rail', 'block'])
            self.assertEqual(overlay.call_args.args[2], dict(zip(['rail', 'block'], replies)))
        with patch('runtime.check.run_measure', return_value=[]):
            with self.assertRaisesRegex(ValueError, 'Missing body edge replies'):
                self.module.write_from_build(build, None, 'local')
