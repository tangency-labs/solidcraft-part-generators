"""Draft recipe routing and source constraints, without building geometry."""
import csv
import json
from pathlib import Path
import tomllib
import unittest

from vendors.misumi.scs.collar.src.catalog import slit_samples, slit_selection, _rows
from vendors.misumi.scs.collar.src.tables import tables

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / 'vendors/misumi/scs/collar/parametric/scs-slit'


class SlitDraft(unittest.TestCase):
    def test_all_unambiguous_availability_cells(self):
        codes = slit_samples()
        self.assertEqual(len(codes), len(set(codes)))
        expected = {typ + r['D'] + '-' + r['B']
                    for r in _rows('slit-standard') if r['types']
                    and not any('/' in r[k] for k in ('D1', 'M', 'd', 'R', 'X', 'Y'))
                    for typ in r['types'].split('|')}
        self.assertEqual(set(codes), expected)
        for code in codes:
            with self.subTest(code=code):
                row = slit_selection(code)
                self.assertEqual(row['source'], 'US332')
                self.assertEqual(row['page'], '2019 US p.332')

    def test_unavailable_and_ambiguous_codes(self):
        for code in ('SCSAB3-8', 'SCS60-22', 'SCS8-10', 'PSCS20-15',
                     'SCSAW25-15', 'SCS5-9', 'SCS03-8', 'SCS3-08',
                     'SCS3-8-T', 'SCS3.0-8'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                slit_selection(code)
        with self.assertRaisesRegex(ValueError, 'US standard code: SCSAW6-8'):
            slit_selection('C-SCSAW6-8')

    def test_recipe_rows_and_tables_follow_independent_source(self):
        recipe = json.loads((DESIGN / 'scs-slit.recipe.json').read_text())
        configs = {c['params']['name']: c['params']['values']
                   for c in recipe['commands'] if c['command'] == 'config.row'}
        manifest = tomllib.loads((DESIGN / 'generator.toml').read_text())
        self.assertEqual(set(configs), set(manifest['rows']))
        for code in slit_samples():
            row = slit_selection(code)
            values = configs[row['D'] + '-' + row['B']]
            for param, column in {'bore_d':'D', 'width':'B', 'outer_d':'D1',
                                  'slit_w':'W', 'screw_x':'X', 'counterbore_y':'Y',
                                  'clearance_d':'d', 'head_r':'R'}.items():
                self.assertEqual(float(values['param:' + param]), float(row[column]))
            z = list(map(float, row['Z'].split(':')))
            self.assertLessEqual(z[0], float(values['param:slit_end']))
            self.assertGreaterEqual(z[-1], float(values['param:slit_end']))
            self.assertEqual(manifest['rows'][row['D'] + '-' + row['B']]['status'], 'needs_review')
        for name, expected in tables('scs-slit').items():
            with (DESIGN / 'tables' / name).open(newline='') as stream:
                self.assertEqual(list(csv.reader(stream)), expected)

    def test_no_fillet_fit_claim(self):
        recipe = json.loads((DESIGN / 'scs-slit.recipe.json').read_text())
        self.assertFalse(any('fillet' in c['command'] for c in recipe['commands']))
        # Printed screw seats must fit axially for every represented size.
        for code in slit_samples():
            row = slit_selection(code)
            self.assertLessEqual(2 * float(row['R']), float(row['B']))
            self.assertGreater(float(row['D1']), float(row['D']))

    def test_cut_bore_uses_printed_tolerance_midpoint(self):
        from vendors.misumi.scs.collar.src.check import requirements, evaluate
        recipe = json.loads((DESIGN / 'scs-slit.recipe.json').read_text())
        parameters = {c['params']['name']: c['params']['expression']
                      for c in recipe['commands'] if c['command'] == 'parameters.add'}
        common = {r['key']: float(r['value']) for r in _rows('slit-standard-common')}
        for key in ('bore_lower_deviation', 'bore_upper_deviation'):
            self.assertEqual(float(parameters[key]), common[key])
        self.assertEqual(parameters['shaft_bore_d'],
                         'bore_d+(bore_lower_deviation+bore_upper_deviation)/2')
        cut = next(c['params'] for c in recipe['commands']
                   if c['params'].get('name') == 'ShaftBore')
        self.assertEqual(cut['diameter'], 'shaft_bore_d')
        # Check every configured diameter against the independent source bounds.
        # This validates the recipe expression, not an inserted solid.
        for code in slit_samples():
            spec, bounds, _ = requirements(code)
            actual = float(spec['D']) + (common['bore_lower_deviation'] +
                                         common['bore_upper_deviation']) / 2
            lo, hi = bounds['D']
            self.assertLess(lo, actual)
            self.assertGreater(hi, actual)
            result = evaluate(code, {'D': actual})
            self.assertIs(next(r[0] for r in result.rows if r[1] == 'D'), True)


class SharedPrintedCell(unittest.TestCase):
    def test_d8_parenthesized_x_spans_both_widths(self):
        # US p.332: X is one merged cell across B8 and B10. The two
        # alternatives must survive transcription for both widths.
        for width in ('8', '10'):
            row = next(r for r in _rows('slit-standard')
                       if r['D'] == '8' and r['B'] == width)
            self.assertEqual(row['X'], '8/7')
            for typ in row['types'].split('|'):
                with self.subTest(code=typ + '8-' + width):
                    with self.assertRaisesRegex(ValueError, 'parenthesized'):
                        slit_selection(typ + '8-' + width)
