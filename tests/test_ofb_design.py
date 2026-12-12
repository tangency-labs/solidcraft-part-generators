"""Straight design data and independent-check regressions without SolidCraft."""
import csv
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'vendors/misumi/ofb/oil-free-bushing'
SPEC = importlib.util.spec_from_file_location('ofb_design_src', ROOT / 'src/__init__.py',
                                            submodule_search_locations=[str(ROOT / 'src')])
PACKAGE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PACKAGE
SPEC.loader.exec_module(PACKAGE)
from ofb_design_src.check import evaluate
from ofb_design_src.straight import SIZES
from ofb_design_src.tables import tables


class StraightDesign(unittest.TestCase):
    def test_recipe_configurations_cover_catalog_rows(self):
        commands = json.loads((ROOT / 'parametric/ofb-straight/ofb-straight.recipe.json').read_text())['commands']
        configurations = {c['params']['name']: c['params']['values'] for c in commands
                          if c['command'] == 'config.row'}
        self.assertEqual(set(configurations), {kind+size for kind, size in SIZES})
        for (kind, size), spec in SIZES.items():
            self.assertEqual(configurations[kind+size], {
                'param:bore_d': spec['bore_mm'], 'param:outer_d': spec['outer_mm']})
        # There are no rounds; no fillet pair can collide at any size/length.
        self.assertFalse(any('fillet' in c['command'] for c in commands))

    def test_tables_are_generated_and_cells_fit(self):
        for name, rows in tables('ofb-straight').items():
            stream = io.StringIO()
            csv.writer(stream, lineterminator='\n').writerows(rows)
            self.assertEqual((ROOT / 'parametric/ofb-straight/tables' / name).read_text(), stream.getvalue())
            self.assertTrue(all(len(str(cell)) <= 512 for row in rows for cell in row))

    def test_missing_geometry_fails_real_dimensions_and_keeps_gaps(self):
        rows = evaluate('MPBZ5-8', {}, []).rows
        self.assertTrue(any(r[0] is False and r[1] == 'd bore diameter' for r in rows))
        gaps = [r for r in rows if r[0] == 'GAP']
        self.assertEqual(len(gaps), 2)
        self.assertTrue(all(r[0] is not False for r in gaps))

    def test_measurements_drive_rows_including_missing_bore(self):
        measurement = {'bodies': [{'closed': True, 'bbox': {'min': [0, -4.5, -4.5], 'max': [8, 4.5, 4.5]}}]}
        faces = [{'cylinder': {'axis': [1, 0, 0], 'origin': [0, 0, 0], 'radius': r}} for r in (2.5, 4.5)]
        rows = evaluate('MPBZ5-8', measurement, faces).rows
        self.assertFalse(any(r[0] is False for r in rows))
        faces[0]['cylinder']['radius'] = 2.7
        rows = evaluate('MPBZ5-8', measurement, faces).rows
        self.assertTrue(any(r[0] is False and r[1] == 'd bore diameter' for r in rows))
