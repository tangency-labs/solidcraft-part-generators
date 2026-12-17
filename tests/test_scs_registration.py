"""Registration and measurement dispatch without running SolidCraft."""
from pathlib import Path
import unittest
from unittest.mock import patch
from vendors.misumi.scs.collar.src.collar import parse
from vendors.misumi.scs.collar.src.check import check
from runtime.check import GAP

ROOT = Path(__file__).resolve().parents[1] / 'vendors/misumi/scs/collar'


class Registration(unittest.TestCase):
    def test_every_listed_code_has_independent_selection(self):
        for code in ROOT.joinpath('codes.txt').read_text().splitlines():
            code = code.split('#', 1)[0].strip()
            if not code:
                continue
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(ValueError):
                        parse(code[1:])
                else:
                    self.assertTrue(parse(code).spec['source'].startswith('US'))

    def test_probe_mismatch_fails_and_absent_probes_are_gaps(self):
        part = parse('SCS10-10')
        measurement = {'bodies': [{'name': 'Collar', 'closed': True,
                        'bbox': {'min': [-15, -15, 0], 'max': [15, 15, 99]}}]}
        with patch('vendors.misumi.scs.collar.src.check.run_measure',
                   side_effect=[[measurement], [{'faces': []}, {'edges': []}]]):
            rows = check(part, 'unused', 'unused').rows
        width = next(r for r in rows if r[1] == 'B')
        self.assertIs(width[0], False)
        self.assertEqual(next(r for r in rows if r[1] == 'D')[0], False)
        self.assertTrue(next(r for r in rows if r[1] == 'inserted closed bodies')[0])


class CylinderProbes(unittest.TestCase):
    @staticmethod
    def cylinder(radius, origin, axis):
        return {'cylinder': dict(radius=radius, origin=origin, axis=axis)}

    def test_clamp_does_not_filter_out_wrong_dimensions(self):
        from vendors.misumi.scs.collar.src.check import cylinder_observations, evaluate
        faces = [self.cylinder(99, [0, -8, 5], [1, 0, 0]),
                 self.cylinder(100, [4, -8, 5], [-1, 0, 0])]
        observed = cylinder_observations(faces, 'slit')
        self.assertEqual(observed['d'], 198)
        rows = evaluate('SCS10-10', observed).rows
        self.assertIs(next(r[0] for r in rows if r[1] == 'd'), False)
        self.assertNotIn('Y', observed)

    def test_duplicate_clamp_surfaces_remain_gaps(self):
        from vendors.misumi.scs.collar.src.check import cylinder_observations, evaluate
        faces = [self.cylinder(2, [x, -8, 5], [1, 0, 0]) for x in (0, 99)]
        observed = cylinder_observations(faces, 'slit')
        for label in ('d', 'R', 'counterbore diameter', 'X', 'screw axial position'):
            self.assertNotIn(label, observed)
        rows = evaluate('SCS10-10', observed).rows
        self.assertEqual(next(r[0] for r in rows if r[1] == 'd'), False)

    def test_tilted_axes_cannot_supply_frame_measurements(self):
        from math import sqrt
        from vendors.misumi.scs.collar.src.check import cylinder_observations
        tilt = .001
        along = sqrt(1 - tilt * tilt)
        for family in ('slit', 'split-standard', 'shoulder', 'counterbored', 'through-holes'):
            with self.subTest(family=family):
                faces = [self.cylinder(r, [0, -8, 5], [along, tilt, 0])
                         for r in (2, 4)]
                faces += [self.cylinder(r, [0, 0, 0], [tilt, 0, along])
                          for r in (5, 8, 15)]
                faces += [self.cylinder(r, [x, 0, 0], [0, tilt, -along])
                          for x in (-10, 10) for r in (2, 4)]
                faces += [self.cylinder(r, [0, 10, 0], [tilt, 0, along])
                          for r in (2, 4)]
                self.assertEqual(cylinder_observations(faces, family), {})

    def test_ambiguous_clamp_stays_gap(self):
        from vendors.misumi.scs.collar.src.check import cylinder_observations
        faces = [self.cylinder(2, [0, -8, 5], [1, 0, 0]),
                 self.cylinder(4, [0, -9, 5], [1, 0, 0])]
        self.assertNotIn('d', cylinder_observations(faces, 'slit'))

    def test_mounting_sides_are_never_averaged(self):
        from vendors.misumi.scs.collar.src.check import cylinder_observations, evaluate_mounting
        faces = [self.cylinder(radius, [x, 0, 0], [0, 0, 1])
                 for x, radii in [(-10, (2, 4)), (10, (3, 5))] for radius in radii]
        observed = cylinder_observations(faces, 'counterbored')
        self.assertEqual(observed['d1 left'], 4)
        self.assertEqual(observed['d1 right'], 6)
        self.assertEqual(observed['P'], 20)
        rows = evaluate_mounting('SCSG10-10', 'counterbored', observed).rows
        self.assertIs(next(r[0] for r in rows if r[1] == 'd1 right'), False)
        self.assertNotIn('t', observed)

    def test_offset_counterbores_cannot_identify_mounting_pair(self):
        from vendors.misumi.scs.collar.src.check import cylinder_observations
        faces = [self.cylinder(radius, [x, 0, z], [0, 0, 1])
                 for radius, x, z in [(2, -10, 0), (4, -11, 5),
                                      (2, 10, 0), (4, 10, 5)]]
        observed = cylinder_observations(faces, 'counterbored')
        self.assertNotIn('P', observed)
        self.assertNotIn('d2 left', observed)

    def test_axis_origin_shift_does_not_hide_valid_counterbores(self):
        from vendors.misumi.scs.collar.src.check import cylinder_observations
        faces = [self.cylinder(radius, [x, 0, z], [0, 0, -1])
                 for x in (-10, 10) for radius, z in ((2, -99), (4, 99))]
        observed = cylinder_observations(faces, 'counterbored')
        self.assertEqual(observed['P'], 20)
        self.assertEqual(observed['d2 right'], 8)

    def test_duplicate_radius_is_not_an_identified_bore(self):
        from vendors.misumi.scs.collar.src.check import cylinder_observations
        faces = [self.cylinder(5, [0, 0, z], [0, 0, 1]) for z in (0, 10)]
        self.assertNotIn('D', cylinder_observations(faces, 'slit'))

    def test_bore_is_inner_wall_without_nominal_filtering(self):
        from vendors.misumi.scs.collar.src.check import cylinder_observations
        faces = [self.cylinder(30, [0, 0, 2], [0, 0, 1]),
                 self.cylinder(20, [0, 0, -1], [0, 0, -1])]
        self.assertEqual(cylinder_observations(faces, 'slit')['D'], 40)
        self.assertNotIn('D', cylinder_observations(faces[:1], 'slit'))

    def test_split_outer_diameter_uses_walls_and_detects_wrong_radius(self):
        from vendors.misumi.scs.collar.src.check import cylinder_observations, evaluate_mounting
        from vendors.misumi.scs.collar.src.catalog import split_samples
        from vendors.misumi.scs.collar.src.check import mounting_requirements
        seen = set()
        for code in split_samples():
            _, bounds, _ = mounting_requirements(code, 'split-standard')
            key = (bounds['D'], bounds['D1'])
            if key in seen:
                continue
            seen.add(key)
            bore = sum(bounds['D']) / 4
            outer = sum(bounds['D1']) / 4
            for radius, valid in ((outer, True), (bounds['D1'][1] / 2 + .01, False)):
                # Opposite halves have arbitrary axial origins and directions.
                faces = [self.cylinder(r, [0, 0, z], [0, 0, direction])
                         for r in (bore, radius)
                         for z, direction in ((-17, 1), (39, -1))]
                observed = cylinder_observations(faces, 'split-standard')
                self.assertEqual(observed['D1'], 2 * radius)
                rows = evaluate_mounting(code, 'split-standard', observed).rows
                self.assertIs(next(r[0] for r in rows if r[1] == 'D1'), valid)

    def test_ambiguous_outer_walls_remain_a_gap(self):
        from vendors.misumi.scs.collar.src.check import cylinder_observations
        for radii in ((5,), (5, 10, 11)):
            faces = [self.cylinder(r, [0, 0, 0], [0, 0, 1]) for r in radii]
            self.assertNotIn('D1', cylinder_observations(faces, 'split-standard'))



class ThroughMounting(unittest.TestCase):
    def test_both_mounting_diameters_fail_independently(self):
        from vendors.misumi.scs.collar.src.check import cylinder_observations, evaluate_remaining
        faces = [CylinderProbes.cylinder(2, [-10, 0, 0], [0, 0, 1]),
                 CylinderProbes.cylinder(99, [10, 0, 0], [0, 0, -1])]
        observed = cylinder_observations(faces, 'through-holes')
        rows = evaluate_remaining('SCSM10-8', 'through-holes', observed).rows
        self.assertEqual(observed['P'], 20)
        self.assertIs(next(r[0] for r in rows if r[1] == 'S right'), False)
        self.assertNotIn('D', observed)

    def test_every_registered_size_has_one_recipe_row(self):
        import json
        from vendors.misumi.scs.collar.src.catalog import through_samples
        recipe = json.loads((ROOT / 'parametric/scs-through/scs-through.recipe.json').read_text())
        rows = {c['params']['name'] for c in recipe['commands'] if c['command'] == 'config.row'}
        for code in through_samples():
            if not code.startswith(('SCSM', 'PSCSM', 'SSCSM')):
                continue
            part = parse(code)
            self.assertEqual(part.family, 'through-holes')
            self.assertIn(part.spec['D'] + '-' + part.spec['B'], rows)
        with self.assertRaisesRegex(ValueError, 'CONFLICT'):
            parse('SCSM18-12')
        with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
            parse('SCSW10-10')


class SplitClampProbes(unittest.TestCase):
    def test_opposite_stations_fail_independently(self):
        from vendors.misumi.scs.collar.src.check import (
            cylinder_observations, evaluate_mounting, mounting_requirements)
        _, bounds, _ = mounting_requirements('SCSP10-10', 'split-standard')
        def midpoint(label):
            lo, hi = bounds[label + ' negative']
            return (lo + hi) / 2
        faces = []
        for sign in (-1, 1):
            for radius in (midpoint('d') / 2, midpoint('R')):
                faces.append(CylinderProbes.cylinder(
                    radius, [99 * radius, sign * midpoint('X'),
                             midpoint('screw axial position')], [1, 0, 0]))
        good = cylinder_observations(faces, 'split-standard')
        for label in ('d', 'R', 'X', 'screw axial position', 'counterbore diameter'):
            for station in ('negative', 'positive'):
                self.assertIn(label + ' ' + station, good)
        faces[-1]['cylinder']['radius'] += 1
        bad = cylinder_observations(faces, 'split-standard')
        rows = evaluate_mounting('SCSP10-10', 'split-standard', bad).rows
        self.assertTrue(next(r[0] for r in rows if r[1] == 'R negative'))
        self.assertIs(next(r[0] for r in rows if r[1] == 'R positive'), False)

    def test_missing_or_ambiguous_station_stays_gap(self):
        from vendors.misumi.scs.collar.src.check import cylinder_observations
        for faces in (
            [CylinderProbes.cylinder(2, [0, 8, 5], [1, 0, 0])],
            [CylinderProbes.cylinder(r, [0, y, 5], [1, 0, 0])
             for r, y in ((2, 8), (4, 9))],
            [CylinderProbes.cylinder(r, [0, 8, 5], [1, 0, 0])
             for r in (2, 4, 6, 8)],
        ):
            observed = cylinder_observations(faces, 'split-standard')
            self.assertNotIn('d positive', observed)
            self.assertNotIn('d negative', observed)
