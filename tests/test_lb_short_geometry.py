"""Offline short recipe constraints and checker honesty; native validation is CI-only."""
import json
import math
import unittest
from unittest.mock import patch
from runtime import registry


class ShortGeometry(unittest.TestCase):
    def setUp(self):
        self.gen = next(g for g in registry.generators() if g.id == 'misumi.lb.linear-bushing')
        self.reader = self.gen.module('bushing')

    def test_rounds_and_center_groove_do_not_overlap(self):
        commands = json.loads((self.gen.dir/'parametric/short/short.recipe.json').read_text())['commands']
        configs = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
        for key, spec in self.reader.SHORT_SIZES.items():
            d, bore, length, radius, depth, end = [float(spec[n]) for n in
                ('outer_d', 'shaft_d', 'length', 'printed_r', 'printed_f', 'end_r')]
            # A radius-R circular cut whose center is R-f above the rim
            # reaches depth f and has this half chord at the original rim.
            half_width = math.sqrt(2*radius*depth-depth**2)
            self.assertLess(half_width+end, length/2)
            self.assertLess(end, (d-bore)/2)
            self.assertLess(2*end, length)
            self.assertGreater(d/2-depth, bore/2)
            for name in ('shaft_d', 'outer_d', 'length', 'printed_r', 'printed_f', 'end_r'):
                self.assertEqual(float(configs[key]['param:'+name]), float(spec[name])-float(spec.get(name+'_minus') or 0)/2 if name in ('outer_d', 'length') else float(spec[name]))
        circles = [c for c in commands if c['command'] == 'sketch.circle.center']
        self.assertEqual(circles[0]['params']['center'], ['length/2', 'outer_d/2+printed_r-printed_f'])

    def test_absent_native_measurements_fail_dimensions_but_keep_declared_gaps(self):
        checker = self.gen.module('short_check')
        part = self.reader.parse('LMUT12')
        with patch.object(checker, 'run_measure', return_value=[{}, {'faces': []}, {'edges': []}]):
            rows = checker.check(part, None, None).rows
        states = {r[1]: r[0] for r in rows}
        self.assertIs(states['shaft bore'], False)
        self.assertEqual(states['printed_r'], 'GAP')
        self.assertEqual(states['printed_f'], 'GAP')
        self.assertEqual(states['mass_g'], 'GAP')

    def test_short_overlay_avoids_groove_and_ends(self):
        proof = self.gen.module('proof')
        for key, spec in self.reader.SHORT_SIZES.items():
            part = self.reader.parse('LMUT'+spec['shaft_d'])
            drawing = proof.drawing(part.code)
            self.assertEqual(drawing['at'], float(spec['length'])/4)
            self.assertEqual(drawing['plane'], 'x')
            self.assertIn('374', drawing['source_html'])

    def test_groove_measurement_all_sizes_and_wrong_geometry(self):
        measure = self.gen.module('short_check').groove_dimensions
        for spec in self.reader.SHORT_SIZES.values():
            outside, radius, depth, length = [float(spec[k]) for k in
                ('outer_d', 'printed_r', 'printed_f', 'length')]
            # Independent analytic fixture for a circular concave seam.
            for turn in (0, .7, 2.1):
                half = math.sqrt(2*radius*depth-depth*depth)
                def point(x, r):
                    return [x, r*math.cos(turn), r*math.sin(turn)]
                edge = dict(start=point(length/2-half, outside/2),
                            mid=point(length/2, outside/2-depth),
                            end=point(length/2+half, outside/2),
                            length=2*radius*math.acos(1-depth/radius))
                found = measure({'edges': [edge]}, outside/2)
                for actual, expected in zip(found, (radius, depth, length/2)):
                    self.assertAlmostEqual(actual, expected)
                edge['length'] *= 1.1
                self.assertIsNone(measure({'edges': [edge]}, outside/2))
        self.assertIsNone(measure({'edges': []}, 10))
        self.assertIsNone(measure({'edges': [{}]}, 10))

    def test_groove_ambiguity_does_not_choose_expected_seam(self):
        measure = self.gen.module('short_check').groove_dimensions
        edge = dict(start=[-1, 10, 0], mid=[0, 9.5, 0], end=[1, 10, 0],
                    length=4*1.25*math.atan2(.5, 1))
        shifted = dict(edge, start=[0, 10, 0], mid=[1, 9.5, 0], end=[2, 10, 0])
        self.assertIsNone(measure({'edges': [edge, shifted]}, 10))
        rotated = dict(edge, mid=[0, 0, 9.5])
        self.assertIsNone(measure({'edges': [rotated]}, 10))

    def test_short_material_inventory_and_certification_gaps(self):
        import tomllib
        checker = self.gen.module('short_check')
        citations = {row['item']: row for row in
                     tomllib.loads((self.gen.dir/'sources.toml').read_text())['dimension']}
        for typ, material, hardness in (
                ('LMUT', '52100 bearing steel', '58'),
                ('SLMUT', '440C stainless steel equivalent', '56')):
            inventory = checker.SHORT_MATERIALS[typ]
            self.assertEqual(inventory['outer_material'], material)
            self.assertEqual(inventory['balls_material'], material)
            self.assertEqual(inventory['hardness_min_hrc'], hardness)
            self.assertEqual(inventory['ambient_min_c'], '-20')
            self.assertEqual(inventory['ambient_max_c'], '80')
            self.assertEqual(inventory['seal_max_c'], '120')
            for size in self.reader.SHORT_SIZES.values():
                for grease in ('', 'L', 'G', 'H'):
                    part = self.reader.parse(typ+size['shaft_d']+grease)
                    with patch.object(checker, 'run_measure', return_value=[
                            {}, {'faces': []}, {'edges': []}]):
                        rows = checker.check(part, None, None).rows
                    by_name = {row[1]: row for row in rows}
                    for key, value in inventory.items():
                        if key in ('key', 'source', 'page', 'status'):
                            continue
                        with self.subTest(code=part.code, field=key):
                            citation = citations[typ+' '+key]
                            self.assertEqual(citation['source'], ['S2'])
                            self.assertEqual(citation['page'], '374')
                            self.assertEqual(str(citation['value']), value)
                            self.assertEqual(by_name[key][0], 'GAP')
                            self.assertEqual(by_name[key][2], value)
                            self.assertEqual(by_name[key][5], 'S2 p.374')
