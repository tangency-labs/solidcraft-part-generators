"""AG catalog transcription, grammar refusals, recipes and proof selection."""
import importlib
import json
import math
import re
import sys
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from runtime.fieldtemplate import load
from tests import ag_recipe_eval as ev

ag = importlib.import_module('vendors.hiwin.ag.guideway.src.catalogue')
BASE = Path(__file__).resolve().parents[1] / 'vendors/hiwin/ag/guideway'


def codes():
    for line in (BASE / 'codes.txt').read_text().splitlines():
        line = line.strip()
        if line and not line.startswith('#'):
            yield line.lstrip('!'), not line.startswith('!')


class CatalogTests(unittest.TestCase):
    def test_merged_cells_and_hole_spacing(self):
        expected = {'AG20H': ('43', '56', '4.6', '5'), 'AG25C': ('46.4', '34', '12', '4.2'),
                    'AG25H': ('46.4', '64', '7.3', '4.2'), 'AG30C': ('58', '40', '15', '5.25'),
                    'AG30H': ('58', '76', '8.5', '5.25')}
        self.assertEqual(set(ag.SIZES), set(expected))
        for model, values in expected.items():
            row = ag.SIZES[model]
            self.assertEqual(tuple(row[k] for k in ('L2', 'B', 'B1', 'K1')), values)
            self.assertAlmostEqual(float(row['B']) + 2 * float(row['B1']), float(row['L1']))
            self.assertAlmostEqual((float(row['L1']) + float(row['WR'])) / 2, float(row['N']))
            if row['C'] != '-':
                self.assertEqual(float(row['C']) + float(row['C1']), float(row['C4']))

    def test_dimension_citations_match_ledger(self):
        with (BASE / 'sources.toml').open('rb') as stream:
            cited = {r['item']: r for r in tomllib.load(stream)['dimension']}
        for model, row in ag.SIZES.items():
            for key, value in row.items():
                if key in ('model', 'source', 'page', 'status') or value == '-':
                    continue
                with self.subTest(model=model, dimension=key):
                    self.assertEqual(float(value), cited[model + ' ' + key]['value'])
                    self.assertEqual(cited[model + ' ' + key]['source'], [row['source']])

    def test_standard_lengths_obey_the_length_equation(self):
        for row in ag.LENGTHS.values():
            for text in row['standard_lengths'].split('|'):
                length = int(text)
                self.assertEqual((length - 2 * int(row['end'])) % int(row['pitch']), 0)
                self.assertLessEqual(length, int(row['maximum']))


class PrintedHoleCountTests(unittest.TestCase):
    # Table 2-12-15, p.209: the hole count printed in brackets beside each rail length.
    PRINTED = {
        '20': {220: 4, 280: 5, 340: 6, 460: 8, 640: 11, 820: 14, 1000: 17, 1180: 19},
        '25': {220: 4, 280: 5, 340: 6, 460: 8, 640: 11, 820: 14, 1000: 17, 1180: 19},
        '30': {280: 4, 440: 6, 600: 8, 760: 10, 1000: 13, 1640: 21, 2040: 26, 1160: 14},
    }

    def test_every_count_that_breaks_the_length_equation_is_declared(self):
        import csv
        root = Path(__file__).resolve().parent.parent / 'vendors/hiwin/ag/guideway/data'
        lengths = {r['size']: r for r in csv.DictReader((root / 'lengths.csv').open())}
        with (root / 'conflicts.csv').open() as f:
            declared = {(r['model'], r['printed'], r['other']) for r in csv.DictReader(f) if r['item'] == 'hole count'}
        broken = set()
        for size, counts in self.PRINTED.items():
            row = lengths[size]
            for length, printed in counts.items():
                holes = (length - 2 * float(row['end'])) / float(row['pitch']) + 1
                self.assertEqual(holes, int(holes))
                if holes != printed:
                    broken.add((f'AG{size}', f'{length} ({printed})', str(int(holes))))
        self.assertEqual(declared, broken)


class GrammarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.templates = {d: load(BASE / 'parametric' / d) for d in ag.DESIGNS}

    def test_every_valid_code_matches_exactly_one_design(self):
        for code, valid in codes():
            if not valid:
                continue
            with self.subTest(code=code):
                matched = [d for d, t in self.templates.items() if t.match(code)]
                self.assertEqual(matched, ['ag-' + ag.parse(code).model[2:].lower()])

    def test_codes_file_acceptance(self):
        for code, valid in codes():
            with self.subTest(code=code):
                if valid:
                    ag.parse(code)
                else:
                    with self.assertRaises(ValueError):
                        ag.parse(code)

    def test_every_size_has_a_grid_and_a_single_station(self):
        seen = {(ag.parse(c).model, ag.parse(c).blocks) for c, valid in codes() if valid}
        self.assertEqual(seen, {(m, n) for m in ag.SIZES for n in (1, 2)})

    def test_refusals_name_their_rule(self):
        for code, rule in (
                ('AG20C2R1000/R1000Z0PII', 'p.210'), ('AG25HE2R1000/R1000Z0PII', 'special'),
                ('AG25H2R1000/R1000Z0PII+E2', 'dust protection'), ('AG25H2T1000/R1000Z0PII', 'HG chapter'),
                ('AG25H3R1000/R1000Z0PIII', '1 or 2 blocks'), ('AG25H2R1000/R1000Z0PI', 'rails per axis'),
                ('AG25H2R1000/R1000Z0P', 'rails per axis'), ('AG25C1R340/R340ZAPI', 'order AG25C1R340/R340ZAP$'),
                ('AG25C1R340/R340ZAPII', 'rails per axis'),
                ('AG30H2R1640/R1000Z0PII', 'maximum'), ('AG25H2R999/R1000Z0PII', 'end distance'),
                ('AG30H2R280/R280Z0PII', 'do not fit'), ('AG25H2R1000/R1000Z0PIIV', 'Roman'),
                ('AG25H2R1000/R1000ZCPII', 'preload')):
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, rule):
                    ag.parse(code)

    def test_readers_use_the_checkers_station_and_fit_numbers(self):
        for model, row in ag.SIZES.items():
            text = (BASE / 'parametric' / ('ag-' + model[2:].lower()) / 'generator.rhai').read_text()
            overall = float(row['L']) + 2 * float(row['G'])
            self.assertEqual(float(re.search(r'half_gap = "([\d.]+)";\n        needed', text)[1]), ag.station(row) / 2)
            self.assertEqual(int(re.search(r'let needed = (\d+);', text)[1]), math.ceil(overall))
            self.assertEqual(int(re.search(r'        needed = (\d+);', text)[1]), math.ceil(ag.station(row) + overall))


class RecipeTests(unittest.TestCase):
    def test_suppression_rows_name_features_and_leave_one_station(self):
        for model in ag.SIZES:
            commands = ev.recipe(model)
            features = {c['params']['name'] for c in commands if 'name' in c['params']}
            rows = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
            self.assertEqual(set(rows), {'N1', 'N2'})
            for values in rows.values():
                self.assertEqual({k.removeprefix('suppress:') for k in values} - features, set())
            part = ag.parse(model + '1R1000/R1000Z0P')
            bodies, _ = ev.run(part)
            self.assertEqual(set(bodies), {'X rail 1', 'Y rail 1', 'Block 1', 'Block 1 X nipple', 'Block 1 Y nipple'})

    def test_no_fillets_so_none_can_fail_to_fit(self):
        for model in ag.SIZES:
            self.assertFalse([c for c in ev.recipe(model) if 'fillet' in c['command']])

    def test_bodies_do_not_overlap(self):
        for model in ag.SIZES:
            bodies, _ = ev.run(ag.parse(model + '2R1000/R1000Z0PII'))
            blocks = [b['bbox'] for n, b in bodies.items() if re.fullmatch(r'Block \d', n)]
            for i, a in enumerate(blocks):
                for b in blocks[i + 1:]:
                    self.assertTrue(any(a['max'][k] <= b['min'][k] or b['max'][k] <= a['min'][k] for k in range(3)))
            x = bodies['X rail 1']['bbox']
            y = bodies['Y rail 1']['bbox']
            self.assertLess(x['max'][2], y['min'][2])

    def test_every_extrusion_section_is_a_closed_polygon_without_repeats(self):
        for model in ag.SIZES:
            for command in ev.recipe(model):
                if command['command'] == 'sketch.line':
                    points = [json.dumps(p) for p in command['params']['points']]
                    self.assertTrue(command['params']['closed'])
                    self.assertEqual(len(points), len(set(points)))


class ProofTests(unittest.TestCase):
    def test_two_axis_calibration_preserves_origin_and_stroke_uncertainty(self):
        from vendors.hiwin.ag.guideway.src.proof import two_axis
        for ratio in (1.006, 1.012, 0.982):
            with self.subTest(ratio=ratio):
                origin = (10, 20)
                # The shared proof helper initially divides both axes by their mean scale.
                point = (10 + 23 * 2 * ratio / (1 + ratio), 20 + 22 * 2 / (1 + ratio))
                result = two_axis(dict(scale_x_vs_y=ratio, stroke_mm=0.5,
                                       segments=[['l', [origin, point]]]), origin)
                self.assertEqual(result['segments'][0][1][0], origin)
                for got, expected in zip(result['segments'][0][1][1], (33, 42)):
                    self.assertAlmostEqual(got, expected)
                self.assertGreaterEqual(result['stroke_mm'], 0.5)

    def test_proof_imports_without_pypdf_and_selects_rail_vertices_only(self):
        with patch.dict(sys.modules, {'pypdf': None}):
            sys.modules.pop('vendors.hiwin.ag.guideway.src.proof', None)
            proof = importlib.import_module('vendors.hiwin.ag.guideway.src.proof')
            spec = proof.drawing('AG25H2R1000/R1000Z0PII')
            self.assertEqual(spec['size_mm'], (23.0, 22.0))
            a, b = proof.vertices('25')[:2]
            path = dict(op='stroke', width=0.475, items=[('l', a, b)])
            stray = dict(op='stroke', width=0.475, items=[('l', a, (0, 0))])
            thin = dict(path, width=0.238)
            self.assertEqual(proof.rail_paths([path, stray, thin], '25', 0.475), [path])
            # The line under the flank runs on to the seal: it ends at the rail's corner.
            view = proof.VIEWS['25']
            at = lambda u, w: (view['center'] + u * proof.PT_PER_MM, view['base'] - w * proof.PT_PER_MM)
            long = dict(op='stroke', width=0.475, items=[('l', at(-12.1, 5.45), at(-7.8, 9.75))])
            (kept,) = proof.rail_paths([long], '25', 0.475)
            self.assertEqual(kept['items'], [('l', at(-11.5, 6.04), at(-7.8, 9.75))])
            self.assertEqual(long['items'][0][1], at(-12.1, 5.45))
            # The base beside the relief notch belongs to the outline.
            base = dict(op='stroke', width=0.475, items=[('l', at(10.02, 0), at(2.25, 0))])
            self.assertEqual(proof.rail_paths([base], '25', 0.475), [base])


if __name__ == '__main__':
    unittest.main()


class OmittedSideDetailTests(unittest.TestCase):
    def test_measured_omission_is_disclosed(self):
        import tomllib
        manifest = tomllib.loads((BASE / 'generator.toml').read_text())
        limits = ' '.join(manifest['guarantee']['not_guaranteed'])
        readme = (BASE / 'README.md').read_text()
        for term in ['p.210', 'right block side wall', '2x2-hole', '0.55 mm', '1.45 mm', '5.0 mm']:
            with self.subTest(term=term):
                self.assertIn(term, limits)
                self.assertIn(term, readme)
        self.assertIn('not printed dimensions', limits)
