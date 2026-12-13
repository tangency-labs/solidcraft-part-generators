"""Rail pitch, end-distance and nominal-hole requirements independently of CAD."""
import csv
import importlib.util
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/ag/guideway'
SPEC = importlib.util.spec_from_file_location('ag_rail_tests', ROOT / 'src/__init__.py',
                                           submodule_search_locations=[str(ROOT / 'src')])
PACKAGE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PACKAGE
SPEC.loader.exec_module(PACKAGE)
from ag_rail_tests.catalogue import SIZES, LENGTHS, parse_catalogue
from ag_rail_tests.rail import requirements, evaluate
from ag_rail_tests.tables import tables


class RailRequirements(unittest.TestCase):
    def test_every_size_and_listed_length_both_axes(self):
        for model in SIZES:
            for length in LENGTHS[model[2:4]]['standard_lengths'].split('|'):
                part = parse_catalogue(f'{model}2R{length}/R{length}Z0PII')
                for axis in ('x', 'y'):
                    with self.subTest(model=model, length=length, axis=axis):
                        r = requirements(part, axis)
                        self.assertEqual(r['centres'][0], 20)
                        self.assertEqual(r['centres'][-1], int(length)-20)
                        self.assertEqual(len(r['centres']), (int(length)-40)//r['pitch']+1)
                        self.assertTrue(all(b-a == r['pitch'] for a,b in zip(r['centres'], r['centres'][1:])))
                        self.assertGreater(r['counterbore'], r['bore'])
                        self.assertLess(r['counterbore_depth'], r['height'])
                        probes = dict(r, hole_count=len(r['centres']))
                        self.assertTrue(all(row[0] is True for row in evaluate(part, axis, probes).rows))
                        self.assertTrue(all(row[0] == 'GAP' for row in evaluate(part, axis, None).rows))

    def test_wrong_hole_probes_fail(self):
        part = parse_catalogue('AG25H2R1000/R1000Z0PII')
        spec = requirements(part, 'x')
        for key in ('length', 'width', 'height', 'bore', 'counterbore', 'counterbore_depth'):
            probes = dict(spec, hole_count=len(spec['centres']))
            probes[key] += 1
            self.assertTrue(any(row[0] is False for row in evaluate(part, 'x', probes).rows))
        for centres in (spec['centres'][:-1], tuple(c+1 for c in spec['centres'])):
            probes = dict(spec, centres=centres, hole_count=len(centres))
            self.assertTrue(any(row[0] is False for row in evaluate(part, 'x', probes).rows))

    def test_bottom_mounting_never_reuses_top_holes(self):
        part = parse_catalogue('AG25H2T1000/R1000Z0PII')
        with self.assertRaisesRegex(ValueError, 'HG dimensions'):
            requirements(part, 'x')
        self.assertEqual(requirements(part, 'y')['bore'], 7)
        with self.assertRaisesRegex(ValueError, 'axis'):
            requirements(part, 'z')

    def test_generated_tables_match_cited_data(self):
        for name, rows in tables('ag-guideway').items():
            out = io.StringIO()
            csv.writer(out, lineterminator='\n').writerows(rows)
            self.assertEqual((ROOT / 'parametric/ag-guideway/tables' / name).read_text(), out.getvalue())
        with self.assertRaises(ValueError):
            tables('other')

    def test_incomplete_supplied_inspection_fails_every_required_probe(self):
        for model in SIZES:
            part = parse_catalogue(f'{model}2R1000/R1000Z0PII')
            for axis in ('x', 'y'):
                spec = requirements(part, axis)
                full = dict(spec, hole_count=len(spec['centres']))
                for key in ('length', 'width', 'height', 'bore', 'counterbore',
                            'counterbore_depth', 'hole_count', 'centres'):
                    with self.subTest(model=model, axis=axis, missing=key):
                        incomplete = dict(full)
                        del incomplete[key]
                        rows = evaluate(part, axis, incomplete).rows
                        self.assertTrue(any(row[0] is False for row in rows))
                        self.assertFalse(any(row[0] == 'GAP' for row in rows))
                rows = evaluate(part, axis, {}).rows
                self.assertTrue(all(row[0] is False for row in rows))
