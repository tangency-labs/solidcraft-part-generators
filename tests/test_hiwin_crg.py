"""Catalogue transcription and incomplete-envelope regression checks."""
import importlib.util
import json
import unittest
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/crg/guideway'
spec = importlib.util.spec_from_file_location('crg_catalogue', ROOT / 'src/guideway.py')
reader = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = reader
spec.loader.exec_module(reader)

class CRGTests(unittest.TestCase):
    def test_printed_sizes(self):
        self.assertEqual({r['size'] for r in reader.BLOCKS.values()}, {'15','20','25','30','35','45','55','65'})
        self.assertEqual(len(reader.BLOCKS), 15)
    def test_reader(self):
        for model in reader.BLOCKS:
            self.assertEqual(reader.parse(model+'ZAP+CS').model, model)
    def test_refusals(self):
        for code in ('CRGH15HAZAP+CS','CRGH20CAZBP+CS','CRGH20CAZASP+CS','CRGH20CAZAP+KK+CS'):
            with self.assertRaises(ValueError): reader.parse(code)
    def test_fillet_fit(self):
        recipe = json.loads((ROOT / 'parametric/crg-block/crg-block.recipe.json').read_text())
        # This envelope has no rounds; no pair can consume an edge.
        self.assertFalse(any(c['command'] == 'sketch.fillet' for c in recipe['commands']))
        for row in reader.BLOCKS.values():
            self.assertGreater(float(row['H']), float(row['H1']))
