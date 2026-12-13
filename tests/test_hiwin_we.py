"""Offline catalogue groundwork; these tests make no geometry claim."""
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'hiwin_we_test', ROOT / 'vendors/hiwin/we/guideway/src/__init__.py',
    submodule_search_locations=[str(ROOT / 'vendors/hiwin/we/guideway/src')])
PKG = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PKG
SPEC.loader.exec_module(PKG)
from hiwin_we_test.catalogue import BLOCKS, BOTTOM, LENGTHS, parse, rail_layout, rail_holes_fit
from hiwin_we_test.check import specification_rows
from hiwin_we_test.tables import tables


class Catalogue(unittest.TestCase):
    def test_all_printed_models(self):
        self.assertEqual(len(BLOCKS), 10)
        self.assertEqual(set(BOTTOM), {17, 21, 27, 35, 50})
        for size in BOTTOM:
            for shape, mount in [('H', 'A'), ('W', 'C')]:
                for suffix, kind in [('ZAP', 'block'), ('2R1000ZBUPII+KK+RC', 'assembly')]:
                    part = parse(f'WE{shape}{size}C{mount}' + suffix)
                    self.assertEqual(part.kind, kind)
                    self.assertEqual(part.spec['page'], '73' if shape == 'H' else '74')
            for mount in ('R', 'T'):
                self.assertEqual(parse(f'WER{size}{mount}1000P+RC').kind, 'rail')

    def test_refusal_rules(self):
        for code, rule in [('WEH17CCZAP', 'square'), ('WEW21CAZAP', 'square'),
                           ('WEH27CAZBP', 'Z0 or ZA'), ('WEH35CAZASP', 'C, H or P'),
                           ('WER50R4001P', '100 to 4000'), ('WER17R110P+KK', 'RC only'),
                           ('WEW17CCZAP+KK+DD', 'one dust'), ('WEW17CCZAP+RC+RC', 'repetition'),
                           ('WER27R1000EP', 'customer drawing'), ('WER99R1000P', 'sizes')]:
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, rule):
                parse(code)

    def test_length_equation_and_standard_ends(self):
        for size, row in LENGTHS.items():
            for length in map(int, row['standard_lengths'].split('|')):
                count, end = rail_layout(size, length)
                self.assertEqual(end, float(row['E']))
                self.assertEqual((count - 1) * float(row['P']) + 2 * end, length)
            for length in range(100, 4001):
                count, end = rail_layout(size, length)
                self.assertGreater(end, 0)
                self.assertLessEqual(end, float(row['P']) / 2)
                self.assertEqual((count - 1) * float(row['P']) + 2 * end, length)

    def test_data_citations_and_table_limits(self):
        for name, rows in tables('we-guideway').items():
            columns = rows[0]
            for row in rows[1:]:
                self.assertEqual(row[columns.index('source')], 'S1')
                self.assertIn(row[columns.index('page')], ('68', '69', '72', '73', '74', '75'))
                self.assertTrue(all(len(str(value)) <= 512 for value in row))

    def test_every_dimension_is_in_inventory_and_no_gap_passes(self):
        rows = specification_rows()
        self.assertGreater(len(rows), 250)
        self.assertTrue(all(row['status'] == 'GAP' and row['measured'] is None for row in rows))
        self.assertEqual(sum(row['label'] == 'rail_kg_m' for row in rows), 15)
        self.assertEqual(sum(row['label'] == 'block_kg' for row in rows), 10)
        self.assertFalse(any(row['label'] == 'K1' and row['model'].startswith(('WEH17', 'WEW17')) for row in rows))

    def test_protection_lengths_and_citations(self):
        for size in BOTTOM:
            for shape, mount in [('H', 'A'), ('W', 'C')]:
                base = f'WE{shape}{size}C{mount}ZAP'
                standard = parse(base)
                for option in ('ZZ', 'DD', 'KK'):
                    part = parse(base + '+' + option)
                    self.assertGreater(float(part.spec['L']), float(standard.spec['L']))
                    self.assertGreater(float(part.spec['L_max']), float(part.spec['L']))
                    self.assertEqual(part.spec['length_page'], '69')
        with self.assertRaisesRegex(ValueError, 'maximum protected'):
            parse('WEH17CA2R110ZAP+KK')

    def test_maximum_standard_lengths(self):
        for size, row in LENGTHS.items():
            count, end = rail_layout(size, int(row['max_standard_length']))
            self.assertEqual(end, float(row['E']))
            self.assertGreater(count, 1)

    def test_optional_pdf_dependency_is_not_loaded(self):
        self.assertNotIn('pypdf', {name for name in sys.modules if name.startswith('hiwin_we_test.')})

    def test_matched_rail_numerals(self):
        from hiwin_we_test.catalogue import matched_rails
        for symbol, count in [('', 1), ('II', 2), ('IV', 4), ('IX', 9),
                              ('XI', 11), ('XL', 40), ('XC', 90), ('CD', 400),
                              ('CM', 900), ('MMXXIV', 2024)]:
            self.assertEqual(matched_rails(symbol), count)
            parse('WEW27CC2R1600ZAP' + symbol)
        for symbol in ('I', 'IIII', 'VX', 'IC', 'IIV', 'XXC'):
            with self.subTest(symbol=symbol), self.assertRaisesRegex(ValueError, 'p.62'):
                parse('WEW27CC2R1600ZAP' + symbol)

    def test_standalone_block_cannot_order_rail_caps(self):
        with self.assertRaisesRegex(ValueError, 'RC reinforced caps'):
            parse('WEH17CAZAP+RC')
        self.assertEqual(parse('WER17R110P+RC').options, ('RC',))
        self.assertEqual(parse('WEH17CA1R110ZAP+RC').options, ('RC',))

    def test_inventory_covers_all_dimension_cells(self):
        # Keep this independent of the checker's label lists: new catalogue
        # dimensions must not silently disappear from the inventory.
        from hiwin_we_test.catalogue import read
        metadata = {'model', 'source', 'page', 'status', 'load_dynamic', 'load_static',
                    'MR', 'MP', 'MY'}
        actual = {(r['model'], r['label'], r['expected']) for r in specification_rows()}
        for name in ('square', 'flange', 'bottom'):
            for spec in read(name):
                for label, value in spec.items():
                    if label not in metadata and value != '-':
                        self.assertIn((spec['model'], label, value), actual)
        for spec in read('lengths'):
            self.assertIn(('WE' + spec['size'], 'standard_lengths', spec['standard_lengths']), actual)


class RailRecipe(unittest.TestCase):
    def test_suppression_columns_exist_before_rows_in_every_recipe(self):
        import json
        paths = sorted((ROOT / 'vendors/hiwin/we/guideway/parametric').glob('*/*.recipe.json'))
        self.assertTrue(paths)
        for path in paths:
            columns = set()
            features = set()
            for step, command in enumerate(json.loads(path.read_text())['commands'], 1):
                params = command['params']
                if command['command'].startswith('solid.') and 'name' in params:
                    features.add(params['name'])
                if command['command'] == 'config.column':
                    self.assertEqual(set(params), {'feature'})
                    self.assertIn(params['feature'], features)
                    columns.add('suppress:' + params['feature'])
                if command['command'] == 'config.row':
                    for key in params['values']:
                        if key.startswith('suppress:'):
                            with self.subTest(recipe=path.name, step=step, column=key):
                                self.assertIn(key, columns)
                                self.assertIn(key.split(':', 1)[1], features)

    def test_rail_configurations_match_independent_catalogue(self):
        import json
        design = ROOT / 'vendors/hiwin/we/guideway/parametric/we-rail'
        commands = json.loads((design / 'we-rail.recipe.json').read_text())['commands']
        configs = [c['params'] for c in commands if c['command'] == 'config.row']
        self.assertEqual({c['name'] for c in configs},
                         {'21_100'} | {str(size) + '_' + length for size, row in LENGTHS.items()
                          for length in map(str, range(100, int(row['max_length']) + 1))
                          if (int(length) - 2 * int(row['E'])) % int(row['P']) == 0})
        for config in configs:
            size = int(config['name'].split('_')[0])
            spec = BLOCKS[f'WEH{size}CA']
            values = config['values']
            for param, label in [('rail_w', 'WR'), ('rail_h', 'HR'),
                                 ('hole_pitch', 'P'), ('end_distance', 'E'),
                                 ('row_spacing', 'WB'), ('hole_d', 'd'),
                                 ('counterbore_d', 'D'), ('counterbore_depth', 'h')]:
                self.assertEqual(float(values['param:' + param]), (25 if config['name'] == '21_100' and label == 'E' else float(spec[label])))
            length = int(values['param:rail_length'])
            count, end = rail_layout(size, length)
            self.assertGreaterEqual(count, 2)
            self.assertEqual(end, 25 if config['name'] == '21_100' else float(spec['E']))
            self.assertEqual(sum(not v for k, v in values.items() if k.startswith('suppress:')), 4 * count)
            self.assertLess(float(spec['D']), float(spec['WB']))
            self.assertLess(float(spec['h']), float(spec['HR']))
        # No fillets are authored: no guessed radius or tangent-fit claim.
        self.assertFalse(any('fillet' in c['command'] for c in commands))

    def test_every_standard_length_has_exact_hole_stations(self):
        import json
        path = ROOT / 'vendors/hiwin/we/guideway/parametric/we-rail/we-rail.recipe.json'
        commands = json.loads(path.read_text())['commands']
        holes = [c['params'] for c in commands if c['command'] == 'solid.cylinder']
        for command in commands:
            if command['command'] != 'config.row':
                continue
            config = command['params']
            size, length = map(int, config['name'].split('_'))
            count, end = rail_layout(size, length)
            spec = BLOCKS[f'WEH{size}CA']
            values = config['values']
            namespace = {k[6:]: float(v) for k, v in values.items()
                         if k.startswith('param:')}
            actual = set()
            for hole in holes:
                if values.get('suppress:' + hole['name'], False):
                    continue
                point = tuple(eval(str(v), {'__builtins__': {}}, namespace)
                              for v in hole['base'])
                diameter = namespace[hole['diameter']]
                depth = namespace[hole['height']]
                actual.add((point, diameter, depth))
            expected = set()
            for station in range(count):
                for sign in (-1, 1):
                    x = sign * float(spec['WB']) / 2
                    y = end + station * float(spec['P'])
                    expected.add(((x, y, 0), float(spec['d']), float(spec['HR'])))
                    expected.add(((x, y, float(spec['HR']) - float(spec['h'])),
                                  float(spec['D']), float(spec['h'])))
            self.assertEqual(actual, expected, config['name'])
            self.assertEqual(len(actual), 4 * count)

    def test_rail_reader_table_is_reproducible_and_independently_accepted(self):
        import csv
        path = ROOT / 'vendors/hiwin/we/guideway/parametric/we-rail/tables/rail_codes.csv'
        with path.open(newline='') as stream:
            self.assertEqual(list(csv.reader(stream)), tables('we-rail')['rail_codes.csv'])
        for row in tables('we-rail')['rail_codes.csv'][1:]:
            part = parse(row[0])
            self.assertEqual(part.kind, 'rail')
            self.assertEqual(str(part.size), str(row[1]))


class RailMeasurements(unittest.TestCase):
    def fixture(self, size=17):
        part = parse(f'WER{size}R' + LENGTHS[size]['standard_lengths'].split('|')[0] + 'P')
        s = part.spec
        body = {'bodies': [{'closed': True, 'bbox': {
            'min': [-float(s['WR']) / 2, 0, 0],
            'max': [float(s['WR']) / 2, part.length, float(s['HR'])]}}]}
        faces = []
        for station in range(part.stations):
            for side in (-1, 1):
                for key in ('d', 'D'):
                    faces.append({'cylinder': {'radius': float(s[key]) / 2,
                        'origin': [side * float(s['WB']) / 2,
                                   part.end + station * float(s['P']), 123],
                        'axis': [0, 0, -1]}})
        return part, body, faces, [float(s['h'])] * (2 * part.stations)

    def evaluate(self, fixture):
        from hiwin_we_test.check import evaluate_rail
        return evaluate_rail(*fixture).rows

    def test_all_sizes_have_independent_passing_rail_rows_and_explicit_gaps(self):
        for size in LENGTHS:
            rows = self.evaluate(self.fixture(size))
            self.assertFalse(any(row[0] is False for row in rows), size)
            self.assertEqual([row[1] for row in rows if row[0] == 'GAP'],
                             ['rail kg/m', 'raceway outline'])

    def test_missing_geometry_and_each_wrong_interface_fail(self):
        import copy
        fixture = self.fixture()
        broken = []
        for field, delta in [('radius', .1), ('origin', .1), ('axis', .1)]:
            changed = copy.deepcopy(fixture)
            cyl = changed[2][0]['cylinder']
            if field == 'radius':
                cyl[field] += delta
            else:
                cyl[field][0] += delta
            broken.append(changed)
        changed = copy.deepcopy(fixture)
        changed[1]['bodies'][0]['bbox']['max'][0] += 1
        broken.append(changed)
        changed = copy.deepcopy(fixture)
        changed[2].pop()
        broken.append(changed)
        changed = copy.deepcopy(fixture)
        changed[3][0] += .1
        broken.append(changed)
        changed = copy.deepcopy(fixture)
        changed[3].clear()
        broken.append(changed)
        changed = copy.deepcopy(fixture)
        changed[1]['bodies'].clear()
        broken.append(changed)
        for index, changed in enumerate(broken):
            self.assertTrue(any(row[0] is False for row in self.evaluate(changed)), index)

    def test_split_cylindrical_faces_do_not_inflate_hole_count(self):
        import copy
        fixture = self.fixture()
        fixture[2].extend(copy.deepcopy(fixture[2]))
        self.assertFalse(any(row[0] is False for row in self.evaluate(fixture)))

    def test_bottom_mounting_does_not_use_top_mount_probes(self):
        from hiwin_we_test.check import evaluate_rail
        part, body, faces, depths = self.fixture()
        part = parse('WER17T110P')
        with self.assertRaisesRegex(ValueError, 'top-mounted'):
            evaluate_rail(part, body, faces, depths)


class BottomRailRecipe(unittest.TestCase):
    def test_all_bottom_configurations_and_blind_holes(self):
        import json
        import re
        path = ROOT / 'vendors/hiwin/we/guideway/parametric/we-bottom-rail'
        commands = json.loads((path / 'we-bottom-rail.recipe.json').read_text())['commands']
        holes = [c['params'] for c in commands if c['command'] == 'solid.cylinder']
        configs = [c['params'] for c in commands if c['command'] == 'config.row']
        self.assertEqual(len(configs), 1 + sum(
            (length - 2 * int(row['E'])) % int(row['P']) == 0
            for row in LENGTHS.values() for length in range(100, 4001)))
        for config in configs:
            size, length = map(int, config['name'].split('_'))
            part = parse(f'WER{size}T{length}P')
            spec = BOTTOM[size]
            values = config['values']
            namespace = {k[6:]: float(v) for k, v in values.items() if k.startswith('param:')}
            actual = set()
            for hole in holes:
                if values.get('suppress:' + hole['name'], False):
                    continue
                point = tuple(eval(str(v), {'__builtins__': {}}, namespace) for v in hole['base'])
                actual.add((point, namespace[hole['diameter']], namespace[hole['height']]))
            diameter = float(re.match(r'M([0-9.]+)', spec['S'])[1])
            expected = {((side * float(spec['WB']) / 2,
                          part.end + station * float(spec['P']), 0), diameter, float(spec['h']))
                        for station in range(part.stations) for side in (-1, 1)}
            self.assertEqual(actual, expected, config['name'])
            self.assertLess(float(spec['h']), float(spec['HR']))
        self.assertFalse(any('fillet' in c['command'] for c in commands))
        import csv
        with (path / 'tables/bottom_rail_codes.csv').open() as stream:
            self.assertEqual(list(csv.reader(stream)), tables('we-bottom-rail')['bottom_rail_codes.csv'])
        for row in tables('we-bottom-rail')['bottom_rail_codes.csv'][1:]:
            self.assertEqual(parse(row[0]).fields['rail_mount'], 'T')

    def test_independent_bottom_probes_reject_wrong_hole_and_depth(self):
        import re
        from copy import deepcopy
        from hiwin_we_test.check import evaluate_bottom_rail
        for size in LENGTHS:
            part = parse(f'WER{size}T' + LENGTHS[size]['standard_lengths'].split('|')[0] + 'P')
            spec = part.spec
            body = {'bodies': [{'closed': True, 'bbox': {
                'min': [-float(spec['WR']) / 2, 0, 0],
                'max': [float(spec['WR']) / 2, part.length, float(spec['HR'])]}}]}
            radius = float(re.match(r'M([0-9.]+)', spec['S'])[1]) / 2
            faces = [{'cylinder': {'radius': radius, 'axis': [0, 0, 1],
                      'origin': [side * float(spec['WB']) / 2,
                                 part.end + station * float(spec['P']), 100]}}
                     for station in range(part.stations) for side in (-1, 1)]
            depths = [float(spec['h'])] * len(faces)
            rows = evaluate_bottom_rail(part, body, faces, depths).rows
            self.assertFalse(any(r[0] is False for r in rows))
            self.assertEqual(sum(r[0] == 'GAP' for r in rows), 3)
            for fault in ('diameter', 'axis', 'missing', 'depth'):
                bad_faces, bad_depths = deepcopy(faces), depths[:]
                if fault == 'diameter': bad_faces[0]['cylinder']['radius'] += 1
                if fault == 'axis': bad_faces[0]['cylinder']['axis'] = [1, 0, 0]
                if fault == 'missing': bad_faces.pop()
                if fault == 'depth': bad_depths[0] += 1
                self.assertTrue(any(r[0] is False for r in
                                    evaluate_bottom_rail(part, body, bad_faces, bad_depths).rows), fault)


class BottomRailProof(unittest.TestCase):
    def test_all_sizes_use_end_faces_before_holes(self):
        from hiwin_we_test import proof
        self.assertEqual(set(proof.DRAWINGS), set(BOTTOM))
        for size, spec in BOTTOM.items():
            part = parse(f'WER{size}T1000P')
            view = proof.drawing(part.code)
            self.assertEqual((view['page'], view['plane'], view['stroke_pt']), (77, 'y', .5))
            self.assertEqual(view['at'], 0)
            self.assertLess(view['at'], part.end)
            w, h = float(spec['WR']), float(spec['HR'])
            props = {'bbox': [0, h, -w / 2, w / 2]}
            rows = proof.dimensions(part.code, props, {})
            self.assertEqual([r['item'] for r in rows], ['WR', 'HR'])
            self.assertTrue(all(r['ours'] == r['printed'] for r in rows))
            self.assertEqual(proof.independent(part.code, props, {}), [])
            notes = ' '.join(proof.notes(part.code, props, {}))
            for text in ('X/Y ratio', 'Half-stroke uncertainty', 'DECLARED GAP', 'no mass calculation'):
                self.assertIn(text, notes)

    def test_other_views_are_explicitly_refused(self):
        from hiwin_we_test import proof
        for code in ('WER17R110C', 'WEH17CAZAP', 'WEW17CC2R1000ZBUPII'):
            with self.assertRaisesRegex(ValueError, 'p.75 bottom-mounted'):
                proof.drawing(code)

    def test_outline_swaps_both_vectors_and_raster_axes(self):
        from unittest.mock import patch
        from types import ModuleType
        from hiwin_we_test import proof
        stub = ModuleType('runtime.proof.drawing')
        stub.outline = lambda *args: {
            'segments': [['l', [(1, 2), (3, 4)]]],
            'all_paths_mm': [['stroke', .5, [['l', [(1, 2), (3, 4)]]]]],
            'clip_mm': [(0, 0), (5, 6)],
        }
        # Keep the PDF module stub active throughout the call: importing this
        # test or running the hook never requires pypdf.
        with patch.dict(sys.modules, {'runtime.proof.drawing': stub}), \
                patch('runtime.proof.drawing', stub, create=True):
            result = proof.outline('WER17T110P', None, proof.DRAWINGS[17])
        self.assertEqual(result['segments'], [['l', [(2, 1), (4, 3)]]])
        self.assertEqual(result['all_paths_mm'][0][2], result['segments'])
        self.assertEqual(result['raster_clip_mm'], [(0, 0), (5, 6)])
        self.assertEqual(result['clip_mm'], [(0, 0), (6, 5)])
        self.assertEqual(result['raster_transform'], [0, -1, -1, 0, 0, 0])


class RailReaderRules(unittest.TestCase):
    def test_both_designs_validate_before_table_lookup(self):
        # Guard the refusal contract even when the Rhai engine is CI-only.
        for name, mounting in [('we-rail', 'R'), ('we-bottom-rail', 'T')]:
            reader = (ROOT / 'vendors/hiwin/we/guideway/parametric' /
                      name / 'generator.rhai').read_text()
            self.assertLess(reader.index(f'validate_rail(code, "{mounting}");'),
                            reader.index('let configuration = table('))
            for rule in ('part_kind', 'grammar', 'size', 'rail_mount', 'design',
                         'options', 'special', 'accuracy', 'length', 'end_distance'):
                self.assertIn(f'refuse("{rule}",', reader)
            self.assertIn('configuration.to_string()', reader)


class AllRailLengths(unittest.TestCase):
    def test_all_lengths_select_matching_station_topology(self):
        import json
        for design in ('we-rail', 'we-bottom-rail'):
            path = ROOT / 'vendors/hiwin/we/guideway/parametric' / design
            commands = json.loads((path / (design + '.recipe.json')).read_text())['commands']
            configs = {c['params']['name']: c['params']['values']
                       for c in commands if c['command'] == 'config.row'}
            rows = next(iter(tables(design).values()))
            mounting = 'R' if design == 'we-rail' else 'T'
            expected = sum(rail_holes_fit(size, rail_layout(size, length)[1], mounting)
                           for size in LENGTHS for length in range(100, 4001)) * 3
            self.assertEqual(len(rows) - 1, expected)
            for row in rows[1:]:
                part = parse(row[0])
                values = configs[row[2]]
                active = sum(not v for k, v in values.items() if k.startswith('suppress:'))
                self.assertEqual(active, part.stations * (4 if design == 'we-rail' else 2), row[0])
                self.assertEqual(float(row[-1]), part.end, row[0])
                self.assertEqual((part.stations - 1) * float(part.spec['P']) + 2 * float(row[-1]), part.length)

class RailOptionParity(unittest.TestCase):
    def test_rc_reader_keeps_ordering_code_and_uses_base_lookup(self):
        for design in ('we-rail', 'we-bottom-rail'):
            reader = (ROOT / 'vendors/hiwin/we/guideway/parametric' / design / 'generator.rhai').read_text()
            self.assertIn('if code.ends_with("+RC")', reader)
            self.assertIn('code = code.sub_string(0, code.len() - 3)', reader)
            self.assertIn('ordering_code: ordering_code', reader)
            self.assertIn('part_number: ordering_code', reader)
            self.assertIn('validate_rail(code,', reader)

    def test_noncanonical_length_is_refused_before_integer_conversion(self):
        for code in ('WER17R0110P', 'WER21T000100C',
                     'WEW27CC2R01000ZAP', 'WER50R' + '9' * 5000 + 'P'):
            with self.subTest(code=code[:40]), self.assertRaisesRegex(ValueError, 'without leading zeros'):
                parse(code)

    def test_registration_accepts_rc_for_all_rail_sizes(self):
        import re
        import tomllib
        manifest = tomllib.loads((ROOT / 'vendors/hiwin/we/guideway/generator.toml').read_text())
        for entry in manifest['declares']['matches']:
            mounting = 'R' if entry['id'] == 'we-rail' else 'T'
            for size in BOTTOM:
                self.assertIsNotNone(re.fullmatch(entry['pattern'], f'WER{size}{mounting}1000P+RC'))


class RailEndFit(unittest.TestCase):
    def test_tangent_and_breakthrough_holes_are_refused(self):
        for size in LENGTHS:
            for mounting in ('R', 'T'):
                for length in range(100, 4001):
                    _, end = rail_layout(size, length)
                    code = f'WER{size}{mounting}{length}C'
                    if rail_holes_fit(size, end, mounting):
                        self.assertEqual(parse(code).end, end)
                    else:
                        with self.assertRaisesRegex(ValueError, 'nominal mounting hole'):
                            parse(code)

    def test_top_counterbores_and_bottom_nominal_threads_use_their_own_radius(self):
        self.assertFalse(rail_holes_fit(17, 3, 'R'))
        self.assertTrue(rail_holes_fit(17, 3, 'T'))
        self.assertFalse(rail_holes_fit(17, 3.75, 'R'))
        self.assertFalse(rail_holes_fit(17, 2, 'T'))


class RailDatumMeasurements(unittest.TestCase):
    def test_translated_envelope_cannot_pass_extent_checks(self):
        from copy import deepcopy
        from hiwin_we_test.check import evaluate_bottom_rail, evaluate_rail
        fixture = RailMeasurements().fixture()
        for axis in (0, 2):
            moved = deepcopy(fixture)
            for bound in ('min', 'max'):
                moved[1]['bodies'][0]['bbox'][bound][axis] += 1
            rows = evaluate_rail(*moved).rows
            self.assertTrue(any(r[0] is False and 'datum' in r[1] for r in rows))
        # The bottom design must use the same section datum as the top design.
        part = parse('WER17T110P')
        body = fixture[1]
        for axis in (0, 2):
            moved = deepcopy(body)
            for bound in ('min', 'max'):
                moved['bodies'][0]['bbox'][bound][axis] += 1
            rows = evaluate_bottom_rail(part, moved, [], []).rows
            self.assertTrue(any(r[0] is False and 'datum' in r[1] for r in rows))

    def test_missing_bounds_are_failures_not_exceptions(self):
        from hiwin_we_test.check import rail_datums
        from runtime.check import Rows
        for lo, hi in ((None, None), ([-16.5, 0, 0], None)):
            rows = Rows()
            rail_datums(rows, BLOCKS['WEH17CA'], lo, hi, 'S1 printed p.73')
            self.assertTrue(any(r[0] is False for r in rows.rows))
