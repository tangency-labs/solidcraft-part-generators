"""Proof metadata must be usable without the optional PDF dependencies."""
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT/'vendors/misumi/shf/shaft-holder/src'
PACKAGE = '_shf_proof_tests'


def load():
    if PACKAGE not in sys.modules:
        package = types.ModuleType(PACKAGE)
        package.__path__ = [str(SRC)]
        sys.modules[PACKAGE] = package
    return __import__(PACKAGE+'.proof', fromlist=['proof'])


class ProofTests(unittest.TestCase):
    def test_every_size_and_height(self):
        proof = load()
        self.assertEqual(set(proof.DRAWINGS), set(proof.SIZES))
        for size, row in proof.SIZES.items():
            for height in row['heights'].split('|'):
                code = 'SHSTM'+size+'-'+height
                spec = proof.drawing(code)
                self.assertEqual((spec['plane'], spec['at']), ('x', 0))
                expected = float(height)+float(row['top_extra'])
                self.assertEqual(spec['size_mm'], (float(row['L']), expected))
                rows = proof.dimensions(code, {'bbox': [-float(row['L'])/2,
                    float(row['L'])/2, 0, expected]}, {})
                self.assertTrue(all(r['printed'] == r['ours'] for r in rows))
                notes = ' '.join(proof.notes(code, {},
                    {'scale_x_vs_y': 1.25, 'stroke_mm': .5}))
                self.assertIn('1.250000', notes)
                self.assertIn('0.250000', notes)

    def test_outline_delegation_without_pypdf(self):
        proof = load()
        stub = types.ModuleType('runtime.proof.drawing')
        calls = []
        stub.outline = lambda *args: calls.append(args) or {'segments': []}
        # Keep the stub installed for the entire invocation, including imports.
        import runtime.proof as package
        with patch.object(package, 'drawing', stub, create=True), patch.dict(sys.modules, {'pypdf': None,
                                      'runtime.proof.drawing': stub}):
            spec = proof.drawing('SHSTM8-25')
            self.assertEqual(proof.outline('SHSTM8-25', 'local.pdf', spec),
                             {'segments': []})
        self.assertEqual(calls[0][1:], (0, spec['clip'], .539, (42., 41.), (0, 20.5)))
