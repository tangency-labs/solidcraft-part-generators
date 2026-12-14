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
                    self.assertEqual(float(values['param:'+key]), float(row[key]))
                radius = float(row['outer_d'])/2
                bore = float(row['shaft_d'])/2
                chamfer = float(row['end_c'])
                end_land = (float(row['length'])-float(row['groove_span']))/2-float(row['groove_w'])
                self.assertLess(chamfer, end_land)
                self.assertLess(chamfer, radius-bore)
                self.assertGreater(checker.sleeve_volume(row), 0)
                self.assertLess(checker.sleeve_volume(row), 3.141593*(radius**2-bore**2)*float(row['length']))
