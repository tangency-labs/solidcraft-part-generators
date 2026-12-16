"""Compact catalog inventory stays separate from the standard sleeve."""
import tomllib
import unittest
from runtime import registry


class CompactInventory(unittest.TestCase):
    def test_citations_and_refusals(self):
        gen = next(g for g in registry.generators()
                   if g.id == 'misumi.lb.linear-bushing')
        reader = gen.module('bushing')
        rows = reader.read('compact_sizes')
        citations = {r['item']: r for r in
                     tomllib.loads((gen.dir / 'sources.toml').read_text())['dimension']}
        self.assertEqual(len(rows), 10)
        for shape, typ in (('single', 'LMK'), ('double', 'LMKW')):
            selected = [r for r in rows if r['key'].startswith('compact_' + shape)]
            self.assertEqual([int(r['shaft_d']) for r in selected], [6, 8, 10, 12, 16])
            for row in selected:
                self.assertEqual(row['source'], 'S3')
                self.assertEqual(row['page'], '376')
                self.assertEqual(row['status'], 'needs_review')
                self.assertEqual(bool(row['static_moment_nm']), shape == 'double')
                for key, value in row.items():
                    if key in ('key', 'source', 'page', 'status'):
                        continue
                    with self.subTest(size=row['key'], field=key):
                        if not value:
                            self.assertNotIn(row['key'] + ' ' + key, citations)
                            continue
                        citation = citations[row['key'] + ' ' + key]
                        self.assertEqual(citation['value'], float(value))
                        self.assertEqual(citation['source'], ['S3'])
                        self.assertEqual(citation['page'], '376')
                        self.assertEqual(citation['status'], 'labelled')
                for grease in ('', 'L', 'G', 'H'):
                    part = reader.parse(typ + row['shaft_d'] + grease)
                    self.assertEqual(part.design_name, 'compact')
                    self.assertEqual(part.spec, row)

    def test_recipe_chamfers_fit_every_size(self):
        import json
        gen = next(g for g in registry.generators()
                   if g.id == 'misumi.lb.linear-bushing')
        commands = json.loads((gen.dir / 'parametric/compact/compact.recipe.json').read_text())['commands']
        self.assertFalse(any(c['command'] == 'sketch.fillet' for c in commands))
        configurations = {c['params']['name']: c['params']['values'] for c in commands
                          if c['command'] == 'config.row'}
        checker = gen.module('compact_check')
        for row in gen.module('bushing').read('compact_sizes'):
            with self.subTest(size=row['key']):
                values = configurations[row['key']]
                for key in ('shaft_d', 'outer_d', 'length', 'groove_span', 'groove_w', 'groove_d', 'end_c'):
                    self.assertEqual(float(values['param:'+key]), float(row[key])-float(row.get(key+'_minus') or 0)/2 if key in ('outer_d', 'length') else float(row[key]))
                radius = float(row['outer_d'])/2
                bore = float(row['shaft_d'])/2
                chamfer = float(row['end_c'])
                end_land = (float(row['length'])-float(row['groove_span']))/2-float(row['groove_w'])
                self.assertLess(chamfer, end_land)
                self.assertLess(chamfer, radius-bore)
                self.assertGreater(checker.sleeve_volume(row), 0)
                self.assertLess(checker.sleeve_volume(row), 3.141593*(radius**2-bore**2)*float(row['length']))


class CompactChamferMeasurement(unittest.TestCase):
    def setUp(self):
        gen = next(g for g in registry.generators()
                   if g.id == 'misumi.lb.linear-bushing')
        self.measure = gen.module('compact_check').end_chamfers

    @staticmethod
    def seam(a, b):
        import math
        return {'start': a, 'mid': [(x+y)/2 for x, y in zip(a, b)],
                'end': b, 'length': math.dist(a, b)}

    def test_both_ends_and_wrong_angle_remain_measurable(self):
        edges = [self.seam([0, 4.8, 0], [.2, 5, 0]),
                 self.seam([19.8, 5, 0], [20, 4.7, 0])]
        values = self.measure({'edges': edges}, 20, 5)
        for actual, expected in zip(values, ((.2, .2), (.2, .3))):
            for value, target in zip(actual, expected):
                self.assertAlmostEqual(value, target)

    def test_curves_interior_edges_and_ambiguous_seams_do_not_certify(self):
        good = self.seam([0, 4.8, 0], [.2, 5, 0])
        curved = dict(good, mid=[.1, 4.95, 0])
        interior = self.seam([3, 4.8, 0], [3.2, 5, 0])
        circumferential = self.seam([0, 0, 4.8], [.2, 5, 0])
        self.assertEqual(self.measure({'edges': [curved, interior, circumferential]}, 20, 5),
                         [None, None])
        other = self.seam([0, 4.7, 0], [.3, 5, 0])
        self.assertEqual(self.measure({'edges': [good, other]}, 20, 5), [None, None])
        self.assertEqual(self.measure({}, 20, None), [None, None])

    def test_every_catalog_size_at_rotated_seam(self):
        import math
        gen = next(g for g in registry.generators()
                   if g.id == 'misumi.lb.linear-bushing')
        for row in gen.module('bushing').read('compact_sizes'):
            length, radius, chamfer = (float(row['length']),
                                       float(row['outer_d'])/2, float(row['end_c']))
            for turn in (0, .7, 2.1):
                def point(x, r):
                    return [x, r*math.cos(turn), r*math.sin(turn)]
                edges = [self.seam(point(0, radius-chamfer), point(chamfer, radius)),
                         self.seam(point(length-chamfer, radius), point(length, radius-chamfer))]
                with self.subTest(size=row['key'], turn=turn):
                    for legs in self.measure({'edges': edges}, length, radius):
                        self.assertIsNotNone(legs)
                        for value in legs:
                            self.assertAlmostEqual(value, chamfer)

    def test_checker_fails_both_legs_for_missing_seams(self):
        from unittest.mock import patch
        gen = next(g for g in registry.generators()
                   if g.id == 'misumi.lb.linear-bushing')
        checker = gen.module('compact_check')
        part = gen.module('bushing').parse('LMK6')
        # All other measurements are deliberately absent; this test isolates
        # chamfer reporting without substituting expected geometry for them.
        reply = [{}, {'faces': []}, {'edges': []}]
        with patch.object(checker, 'run_measure', return_value=reply):
            states = {r[1]: r[0] for r in checker.check(part, None, None).rows}
        for end in ('first', 'last'):
            for leg in ('axial', 'radial'):
                self.assertIs(states['end_c '+end+' '+leg], False)
        self.assertIs(states['shaft bore'], False)
