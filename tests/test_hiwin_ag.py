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
                with self.assertRaisesRegex(ValueError, 'geometry not modelled'):
                    ag.parse(code)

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
                if key in ('model', 'source', 'page') or value == '-':
                    continue
                with self.subTest(model=model, dimension=key):
                    citation = cited[model + ' ' + key]
                    self.assertEqual(float(value), citation['value'])
                    self.assertEqual(citation['source'], [row['source']])
                    self.assertTrue(citation['page'].startswith(row['page'] + ':'))
