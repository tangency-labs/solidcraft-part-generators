"""AG catalogue transcription, grammar refusals and explicit proof gaps."""
import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'vendors/hiwin/ag/guideway/src'
spec = importlib.util.spec_from_file_location('ag_catalogue', SRC / 'catalogue.py')
ag = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = ag
spec.loader.exec_module(ag)

class AGCatalogueTests(unittest.TestCase):
    def test_all_printed_rows(self):
        self.assertEqual(set(ag.SIZES), {'AG20H','AG25C','AG25H','AG30C','AG30H'})
        self.assertEqual(ag.SIZES['AG25H']['C1'], '18')
        self.assertEqual(ag.SIZES['AG30C']['C'], '-')

    def test_standard_length_equation(self):
        for row in ag.LENGTHS.values():
            for text in row['standard_lengths'].split('|'):
                length = int(text)
                self.assertEqual((length-2*int(row['end'])) % int(row['pitch']), 0)
                self.assertLessEqual(length, int(row['maximum']))

    def test_grammar(self):
        for model in ag.SIZES:
            for preload in ('Z0','ZA','ZB'):
                code = model + '2R1000/R1000' + preload + 'PII'
                self.assertEqual(ag.parse_catalogue(code).model, model)
                self.assertEqual(ag.parse(code), ag.parse_catalogue(code))

    def test_refusals(self):
        for code in ('AG20C2R1000/R1000Z0PII', 'AG30H2R1640/R1000Z0PII',
                     'AG25H2R999/R1000Z0PII', 'AG25H2R1000/R1000ZCPII',
                     'AG25HE2R1000/R1000Z0PII', 'AGR25R1000'):
            with self.assertRaises(ValueError):
                ag.parse_catalogue(code)

    def test_proof_import_without_pypdf(self):
        with patch.dict(sys.modules, {'pypdf': None}):
            proofspec = importlib.util.spec_from_file_location('ag_proof', SRC / 'proof.py')
            proof = importlib.util.module_from_spec(proofspec)
            proofspec.loader.exec_module(proof)
            with self.assertRaisesRegex(ValueError, 'GAP'):
                proof.drawing('AG25H2R1000/R1000Z0PII')

    def test_merged_cells_and_hole_spacing(self):
        # Read from the rendered p.210 table, not its flattened text order.
        expected = {
            'AG20H': ('43', '56', '4.6'),
            'AG25C': ('46.4', '34', '12'),
            'AG25H': ('46.4', '64', '7.3'),
            'AG30C': ('58', '40', '15'),
            'AG30H': ('58', '76', '8.5'),
        }
        for model, values in expected.items():
            with self.subTest(model=model):
                row = ag.SIZES[model]
                self.assertEqual(tuple(row[k] for k in ('L2', 'B', 'B1')), values)
                # Hole centres and edge offsets span the printed body length.
                self.assertAlmostEqual(float(row['B']) + 2*float(row['B1']),
                                       float(row['L1']))

    def test_dimension_citations_match_ledger(self):
        import tomllib
        with (SRC.parent / 'sources.toml').open('rb') as stream:
            citations = tomllib.load(stream)['dimension']
        cited = {r['item']: r for r in citations}
        for model, row in ag.SIZES.items():
            for key, value in row.items():
                if key in ('model', 'source', 'page', 'status') or value == '-':
                    continue
                with self.subTest(model=model, dimension=key):
                    citation = cited[model + ' ' + key]
                    self.assertEqual(float(value), citation['value'])
                    self.assertEqual(citation['source'], [row['source']])
                    self.assertTrue(citation['page'].startswith(row['page'] + ':'))


    def test_shared_k1_cells(self):
        # The K1 column, like L2, is merged vertically in the vector table.
        for size, expected in (('25', '4.2'), ('30', '5.25')):
            for load in ('C', 'H'):
                self.assertEqual(ag.SIZES['AG' + size + load]['K1'], expected)
        self.assertEqual(ag.SIZES['AG20H']['K1'], '5')

    def test_mounting_types_and_matched_count_are_preserved(self):
        for xm in ('R', 'T'):
            for ym in ('R', 'T'):
                p = ag.parse_catalogue(f'AG25C2{xm}1000/{ym}1000ZAPIX')
                self.assertEqual((p.x_mounting, p.y_mounting, p.matched_rails),
                                 (xm, ym, 9))
                self.assertEqual((p.blocks, p.preload), (2, 'ZA'))
        # p.203 supplies no ten-rail maximum; do not invent one.
        p = ag.parse_catalogue('AG25H2R1000/R1000Z0PXI')
        self.assertEqual(p.matched_rails, 11)

    def test_roman_count_refusals(self):
        for roman in ('IIII', 'IIV', 'VX', 'XXC', 'IXIX'):
            with self.subTest(roman=roman):
                with self.assertRaisesRegex(ValueError, 'canonical Roman numeral'):
                    ag.parse_catalogue('AG25H2R1000/R1000Z0P' + roman)

    def test_length_boundaries_by_size_and_axis(self):
        for model in ag.SIZES:
            size = model[2:4]
            pitch = int(ag.LENGTHS[size]['pitch'])
            shortest = next(n for n in range(100, 200) if (n - 40) % pitch == 0)
            longest = int(ag.LENGTHS[size]['standard_lengths'].split('|')[-1])
            for length in (shortest, longest):
                for axis in (0, 1):
                    lengths = [1000, 1000]
                    lengths[axis] = length
                    parsed = ag.parse_catalogue(f'{model}1R{lengths[0]}/R{lengths[1]}ZBPI')
                    self.assertEqual((parsed.x_length, parsed.y_length)[axis], length)
            for length in (0, shortest - pitch, longest + pitch):
                with self.assertRaises(ValueError):
                    ag.parse_catalogue(f'{model}1R{length}/R1000Z0PI')


    def test_specification_gaps_are_not_failures_or_passes(self):
        package_spec = importlib.util.spec_from_file_location(
            'ag_spec_tests', SRC / '__init__.py',
            submodule_search_locations=[str(SRC)])
        package = importlib.util.module_from_spec(package_spec)
        with patch.dict(sys.modules, {'ag_spec_tests': package}):
            package_spec.loader.exec_module(package)
            check = __import__('ag_spec_tests.check', fromlist=['evaluate'])
            for model in ag.SIZES:
                expected = check.specifications(model)
                rows = check.evaluate(model, None).rows
                self.assertEqual(len(rows), len(expected) + 2)
                self.assertTrue(all(row[0] == 'GAP' for row in rows))
                self.assertTrue(all(row[3] == '-' for row in rows))
                self.assertEqual([row[2] for row in rows[-2:]], ['-', '-'])
                # A supplied wrong measurement must still fail its spec row.
                key, value, _ = expected[0]
                bad = check.evaluate(model, {key: value + 1}).rows
                self.assertIs(bad[0][0], False)

class AGRegistrationTests(unittest.TestCase):
    def test_registered_codes_have_recipe_rows(self):
        import json
        from runtime.registry import Generator
        base = SRC.parent
        generator = Generator(base)
        recipe = json.loads((base / 'parametric/ag-guideway/ag-guideway.recipe.json').read_text())
        rows = {c['params']['name']: c['params']['values'] for c in recipe['commands']
                if c['command'] == 'config.row'}
        for code in generator.codes():
            if code.valid:
                part = generator.parse(code.code)
                self.assertEqual(float(rows[part.model]['param:rail_width']),
                                 float(ag.SIZES[part.model]['WR']))
            else:
                with self.assertRaises(ValueError):
                    generator.parse(code.code)

    def test_inserted_missing_measurements_fail(self):
        from vendors.hiwin.ag.guideway.src.check import check
        from runtime.check import GAP
        rows = check(ag.parse('AG25H2R1000/R1000Z0PII'), None, None).rows
        dimensions = [r for r in rows if 'mass' not in r[1]]
        self.assertTrue(dimensions)
        self.assertTrue(all(r[0] is False for r in dimensions))
        self.assertEqual(sum(r[0] == GAP for r in rows), 2)

    def test_entrypoint_checks_every_requested_block_and_both_rails(self):
        from vendors.hiwin.ag.guideway.src.check import check, specifications
        from vendors.hiwin.ag.guideway.src.rail import requirements
        rail_labels = {'WR', 'HR', 'D', 'h', 'd', 'P'}
        for model in ag.SIZES:
            for count in (1, 3):
                with self.subTest(model=model, count=count):
                    part = ag.parse(f'{model}{count}R520/R1000Z0PII')
                    rows = check(part, None, None).rows
                    by_name = {row[1]: row for row in rows}
                    self.assertEqual(len(by_name), len(rows))
                    self.assertIs(by_name['assembly block count'][0], False)
                    for index in range(2 * count):
                        for label, value, source in specifications(model):
                            if label not in rail_labels:
                                row = by_name[f'block {index+1} {label}']
                                self.assertIs(row[0], False)
                                self.assertEqual(row[5], source)
                    for axis in ('x', 'y'):
                        spec = requirements(part, axis)
                        for label in ('length', 'width', 'height', 'bore',
                                      'counterbore', 'counterbore_depth',
                                      'hole count', 'first end', 'last end'):
                            self.assertIs(by_name[f'{axis} rail {label}'][0], False)
                        for index in range(len(spec['centres'])):
                            self.assertIs(by_name[f'{axis} rail hole centre {index+1}'][0], False)
                        for index in range(len(spec['centres']) - 1):
                            self.assertIs(by_name[f'{axis} rail pitch {index+1}'][0], False)
