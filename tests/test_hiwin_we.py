"""Offline catalogue groundwork; these tests make no geometry claim."""
from runtime.preview_fit import PREVIEW_BYTE_LIMIT
import re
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
from hiwin_we_test.tables import tables


class SpecCheckEntry(unittest.TestCase):
    """Exercise CI's module-level measurement wrapper without running SolidCraft."""

    def test_inserted_body_references_use_the_wrapped_measurement(self):
        import importlib
        from types import SimpleNamespace
        from unittest.mock import patch
        from runtime.model import spec_check
        entry = importlib.import_module('hiwin_we_test.check')
        codes = ('WER17R110C', 'WER17T110C', 'WEH17CAZAP',
                 'WEW27CCZ0H', 'WEH35CA2R1000ZAP', 'WEW27CC2T1600ZAP')
        for code in codes:
            with self.subTest(code=code):
                part = parse(code)
                calls = []
                result = object()

                def measure(design, commands, out, name):
                    calls.append(commands)
                    if len(calls) == 1:
                        return [{'bodies': [{'name': code}]}]
                    return [{'faces': []}]

                gen = SimpleNamespace(manifest={'entry': {'check': 'check:check'}},
                                      module=lambda name: entry, check=entry.check)
                with patch.object(entry, 'run_measure', measure), \
                     patch.object(entry, 'evaluate_carriage', return_value=result), \
                     patch.object(entry, 'evaluate_rail', return_value=result), \
                     patch.object(entry, 'evaluate_bottom_rail', return_value=result), \
                     patch.object(entry, 'rail_depths', return_value=[]):
                    self.assertIs(spec_check(gen, part, Path('host.sc'), Path('out'),
                                             'InsertedBody', code), result)
                    self.assertIs(entry.run_measure, measure)
                self.assertEqual(calls, [
                    [{'command': 'inspect.measure', 'params': {}}],
                    [{'command': 'model.faces', 'params': {'body': 'InsertedBody'}}]])

    def test_measurement_error_restores_the_entry_hook(self):
        import importlib
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        from runtime.model import spec_check
        entry = importlib.import_module('hiwin_we_test.check')
        gen = SimpleNamespace(manifest={'entry': {'check': 'check:check'}},
                              module=lambda name: entry, check=entry.check)
        measure = Mock(side_effect=RuntimeError('measurement failed'))
        with patch.object(entry, 'run_measure', measure):
            with self.assertRaisesRegex(RuntimeError, 'measurement failed'):
                spec_check(gen, parse('WER17R110C'), Path('host.sc'), Path('out'),
                           'InsertedBody', 'WER17R110C')
            self.assertIs(entry.run_measure, measure)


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
        for name, rows in tables('we-carriage').items():
            columns = rows[0]
            for row in rows[1:]:
                self.assertEqual(row[columns.index('source')], 'S1')
                for page in row[columns.index('page')].split(','):
                    self.assertIn(page, ('68', '69', '73', '74', '75'))
                self.assertTrue(all(len(str(value)) <= 512 for value in row))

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
                              ('XI', 11), ('XXXIX', 39)]:
            self.assertEqual(matched_rails(symbol), count)
            parse('WEW27CC2R1600ZAP' + symbol)
        for symbol in ('I', 'IIII', 'VX', 'IC', 'IIV', 'XXC', 'XXXX', 'L', 'XL', 'C', 'D', 'M', 'MII'):
            with self.subTest(symbol=symbol), self.assertRaisesRegex(ValueError, 'p.62'):
                parse('WEW27CC2R1600ZAP' + symbol)

    def test_oversized_block_counts_refuse_with_the_catalog_fit_rule(self):
        # Python limits decimal conversion length; that implementation error
        # must not replace the same named fit refusal used by the Rhai reader.
        for model in BLOCKS:
            for mount in 'RT':
                for count in ('1000', '9' * 5000):
                    with self.subTest(model=model, mount=mount, digits=len(count)):
                        with self.assertRaisesRegex(ValueError, 'p.73/74: block envelopes cannot fit'):
                            parse(f'{model}{count}{mount}4000ZAP')

    def test_standalone_block_cannot_order_rail_caps(self):
        with self.assertRaisesRegex(ValueError, 'RC reinforced caps'):
            parse('WEH17CAZAP+RC')
        self.assertEqual(parse('WER17R110P+RC').options, ('RC',))
        self.assertEqual(parse('WEH17CA1R110ZAP+RC').options, ('RC',))


class RailRecipe(unittest.TestCase):
    def test_suppressed_features_are_declared_before_rows_in_every_recipe(self):
        import json
        paths = sorted((ROOT / 'vendors/hiwin/we/guideway/parametric').glob('*/*.recipe.json'))
        self.assertEqual(len(paths), 3)
        for path in paths:
            features, declared = set(), set()
            for command in json.loads(path.read_text())['commands']:
                params = command['params']
                # config.configure declares the suppression columns; a second
                # config.column declaration of the same target is not used.
                self.assertNotEqual(command['command'], 'config.column')
                if command['command'].startswith('solid.'):
                    features.add(params['name'])
                if command['command'] == 'timeline.suppress':
                    self.assertIn(params['feature'], features, path.name)
                if command['command'] == 'config.configure':
                    self.assertLessEqual(set(params['features']), features)
                    declared |= {'suppress:' + name for name in params['features']}
                if command['command'] == 'config.row':
                    used = {key for key in params['values'] if key.startswith('suppress:')}
                    self.assertLessEqual(used, declared, path.name)

    def test_reader_expression_budgets(self):
        from hiwin_we_test.reader_depth import budgets
        for path in (ROOT / 'vendors/hiwin/we/guideway/parametric').glob('*/generator.rhai'):
            for name, depth, limit in budgets(path.read_text()):
                self.assertLessEqual(depth, limit, (path.parent.name, name))

    def test_package_parameters_configuration_and_entries(self):
        import json
        import re
        import tomllib
        package = ROOT / 'vendors/hiwin/we/guideway'
        metadata = tomllib.loads((package / 'generator.toml').read_text())
        for entry in metadata['entry'].values():
            self.assertTrue((package / 'src' / (entry.split(':')[0] + '.py')).is_file())
        for path in (package / 'parametric').glob('*/*.recipe.json'):
            commands = json.loads(path.read_text())['commands']
            parameters = {c['params']['name'] for c in commands if c['command'] == 'parameters.add'}
            rows = {c['params']['name'] for c in commands if c['command'] == 'config.row'}
            features = {c['params']['name'] for c in commands if c['command'].startswith('solid.')}
            self.assertLessEqual(len(parameters), 64, path.name)
            for command in commands:
                kind, params = command['command'], command['params']
                if kind == 'config.activate':
                    self.assertIn(params['name'], rows, path.name)
                if kind == 'config.configure':
                    self.assertLessEqual(set(params['params']), parameters, path.name)
                    self.assertLessEqual(set(params['features']), features, path.name)
                if kind == 'config.row':
                    self.assertLessEqual({k[6:] for k in params['values'] if k.startswith('param:')},
                                         parameters, path.name)
                if kind.startswith('solid.'):
                    for key in ('length', 'width', 'height', 'diameter', 'corner', 'base', 'count1', 'spacing1'):
                        value = params.get(key, [])
                        for expression in value if isinstance(value, list) else [value]:
                            names = set(re.findall(r'[A-Za-z_][A-Za-z_0-9]*', str(expression)))
                            self.assertLessEqual(names, parameters, (path.name, key, expression))

    def test_size_configurations_and_parametric_hole_stations(self):
        import json
        import re
        for design, mounting in [('we-rail', 'R'), ('we-bottom-rail', 'T')]:
            path = ROOT / 'vendors/hiwin/we/guideway/parametric' / design
            commands = json.loads((path / (design + '.recipe.json')).read_text())['commands']
            configs = {c['params']['name']: c['params']['values']
                       for c in commands if c['command'] == 'config.row'}
            self.assertEqual(set(configs), set(map(str, LENGTHS)))
            holes = [c['params'] for c in commands if c['command'] == 'solid.cylinder' and c['params'].get('operation') != 'new']
            patterns = [c['params'] for c in commands if c['command'] == 'solid.pattern.rectangular' and 'features' in c['params']]
            self.assertEqual({f for p in patterns for f in p.get('features', [])}, {h['name'] for h in holes})
            self.assertEqual(len(holes), 4 if mounting == 'R' else 2)
            self.assertFalse(any('fillet' in c['command'] for c in commands))
            for size in LENGTHS:
                spec = BLOCKS[f'WEH{size}CA'] if mounting == 'R' else BOTTOM[size]
                ns = {k[6:]: float(v) for k, v in configs[str(size)].items()}
                if mounting == 'R':
                    from hiwin_we_test.catalogue import PROTECTION
                    self.assertEqual(ns['bolt_cap_d'], float(PROTECTION[size]['cap_D']))
                    self.assertEqual(ns['bolt_cap_h'], float(PROTECTION[size]['cap_H']))
                    caps = [c['params'] for c in commands if c['command'] == 'solid.cylinder' and c['params'].get('operation') == 'new']
                    self.assertEqual(len(caps), 2)
                    for cap in caps:
                        self.assertEqual((cap['diameter'], cap['height'], cap['base'][2]),
                                         ('bolt_cap_d', 'bolt_cap_h', 'rail_h-bolt_cap_h'))
                for key, label in [('rail_w', 'WR'), ('rail_h', 'HR'), ('hole_pitch', 'P'), ('row_spacing', 'WB')]:
                    self.assertEqual(ns[key], float(spec[label]))
                for length in map(int, LENGTHS[size]['standard_lengths'].split('|')):
                    part = parse(f'WER{size}{mounting}{length}P')
                    ns.update(rail_length=length, end_distance=part.end, hole_count=part.stations)
                    actual = set()
                    for pattern in patterns:
                        self.assertEqual(pattern['dir1'], [0, 1, 0])
                        for hole in holes:
                            if hole['name'] not in pattern['features']:
                                continue
                            base = [eval(str(v), {'__builtins__': {}}, ns) for v in hole['base']]
                            for station in range(int(ns[pattern['count1']])):
                                actual.add(((base[0], base[1] + station * ns[pattern['spacing1']], base[2]),
                                            ns[hole['diameter']], ns[hole['height']]))
                    expected = set()
                    for station in range(part.stations):
                        for sign in (-1, 1):
                            x, y = sign * float(spec['WB']) / 2, part.end + station * float(spec['P'])
                            if mounting == 'R':
                                expected.add(((x, y, 0), float(spec['d']), float(spec['HR'])))
                                expected.add(((x, y, float(spec['HR']) - float(spec['h'])), float(spec['D']), float(spec['h'])))
                            else:
                                diameter = float(re.match(r'M([0-9.]+)', spec['S'])[1])
                                expected.add(((x, y, 0), diameter, float(spec['h'])))
                    self.assertEqual(actual, expected)

    def test_reader_tables_are_reproducible(self):
        import csv
        for design in ('we-rail', 'we-bottom-rail'):
            for name, rows in tables(design).items():
                path = ROOT / 'vendors/hiwin/we/guideway/parametric' / design / 'tables' / name
                with path.open(newline='') as stream:
                    self.assertEqual(list(csv.reader(stream)), rows)
                self.assertEqual(len(rows), 6)

    def test_package_files_stay_below_200_kib(self):
        package = ROOT / 'vendors/hiwin/we/guideway'
        for path in package.rglob('*'):
            # Rendered images and their check records have their own limits; this bounds the sources.
            if path.is_file() and path.suffix != '.png' and '__pycache__' not in path.parts:
                self.assertLess(path.stat().st_size, PREVIEW_BYTE_LIMIT, str(path.relative_to(package)))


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
        from hiwin_we_test.catalogue import PROTECTION
        cap = PROTECTION[size]
        d, h = float(cap['cap_D']), float(cap['cap_H'])
        for station in range(part.stations):
            for side in (-1, 1):
                x, y = side * float(s['WB']) / 2, part.end + station * float(s['P'])
                body['bodies'].append({'closed': True, 'bbox': {
                    'min': [x - d / 2, y - d / 2, float(s['HR']) - h],
                    'max': [x + d / 2, y + d / 2, float(s['HR'])]}})
        return part, body, faces, [float(s['h'])] * (2 * part.stations)

    def evaluate(self, fixture):
        from hiwin_we_test.check import evaluate_rail
        return evaluate_rail(*fixture).rows

    def test_every_size_rejects_bad_bolt_caps(self):
        from copy import deepcopy
        for size in LENGTHS:
            fixture = self.fixture(size)
            self.assertFalse(any(r[0] is False for r in self.evaluate(fixture)))
            for fault in ('missing', 'thin', 'moved', 'open', 'extra'):
                part, measurement, faces, depths = deepcopy(fixture)
                bodies = measurement['bodies']
                if fault == 'missing':
                    bodies.pop()
                elif fault == 'extra':
                    bodies.append(deepcopy(bodies[-1]))
                elif fault == 'open':
                    bodies[-1]['closed'] = False
                elif fault == 'thin':
                    bodies[-1]['bbox']['min'][2] += .1
                else:
                    for edge in ('min', 'max'):
                        bodies[-1]['bbox'][edge][1] += .1
                with self.subTest(size=size, fault=fault):
                    self.assertTrue(any(r[0] is False for r in
                                        self.evaluate((part, measurement, faces, depths))))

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
        self.assertEqual(set(proof.DRAWINGS), set(BOTTOM) | set(BLOCKS))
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
            for text in ('X/Y ratio', 'DECLARED GAP', 'no mass calculation'):
                self.assertIn(text, notes)

    def test_generic_rail_artwork_does_not_claim_size_specific_evidence(self):
        from hiwin_we_test import proof
        for size in BOTTOM:
            code = f'WER{size}T1000P'
            with self.subTest(size=size):
                self.assertIn('size not designated', proof.drawing(code)['source_html'])
                notes = ' '.join(proof.notes(code, {}, {
                    'scale_x_vs_y': 1, 'stroke_mm': .1, 'pt_per_mm': 2}))
                self.assertIn('not an independently established drawing scale', notes)
                self.assertIn('Do not derive geometry', notes)
                self.assertIn('does not identify which size', notes)
                self.assertIn('X/Y scale ratio 1.000000', notes)

    def test_block_views_compare_the_block_section(self):
        from hiwin_we_test import proof
        for model, spec in BLOCKS.items():
            code = model + 'ZAP'
            view = proof.drawing(code)
            self.assertEqual((view['page'], view['plane'], view['at']),
                             (75 if spec['page'] == '73' else 76, 'y', -float(spec['L1']) / 2))
            w, h, h1 = (float(spec[k]) for k in ('W', 'H', 'H1'))
            rows = proof.dimensions(code, {'bbox': [h1, h, -w / 2, w / 2]}, {})
            self.assertEqual([r['item'] for r in rows], ['W', 'H', 'H1'])
            self.assertTrue(all(abs(r['ours'] - r['printed']) < 1e-9 for r in rows))
            drawn = {'scale_x_vs_y': 1.0, 'stroke_mm': .3, 'pt_per_mm': 1.4}
            notes = ' '.join(proof.notes(code, {}, drawn))
            for text in ('X/Y scale ratio', 'Half-stroke uncertainty', 'DECLARED GAP', 'no mass calculation'):
                self.assertIn(text, notes)
        self.assertEqual(proof.drawing('WEH17CA2R1000ZAP')['at'], 250 - 35 / 2)

    def test_shared_artwork_keeps_its_own_printed_dimensions(self):
        from hiwin_we_test import proof
        # The p.73 and p.74 size-27 drawings cannot establish a size-50
        # outline by stretching them to size-50 dimensions.
        for shape, suffix, width in [('H', 'CA', 62), ('W', 'CC', 80)]:
            reference = proof.drawing(f'WE{shape}27{suffix}ZAP')
            for size in (35, 50):
                code = f'WE{shape}{size}{suffix}ZAP'
                view = proof.drawing(code)
                self.assertEqual(view['size_mm'], (width, 27))
                self.assertEqual(view['origin_mm'], reference['origin_mm'])
                self.assertIn('not evidence for the requested size', ' '.join(proof.notes(code, {}, {})))
        self.assertEqual(proof.drawing('WEW21CCZAP')['size_mm'], (80, 27))

    def test_block_overlay_plane_contains_the_existing_steel_front_edges(self):
        from hiwin_we_test import proof
        from runtime.proof.section import face_edges
        # Independent ideal face-edge fixture from printed dimensions. A
        # center-plane request must fail: the runner does not slice solids.
        for model, spec in BLOCKS.items():
            for suffix, center in [('ZAP', 0), ('2R1000ZAP', 250)]:
                code = model + suffix
                y = center - float(spec['L1']) / 2
                w, h, low = (float(spec[k]) for k in ('W', 'H', 'H1'))
                corners = [(-w/2, y, low), (w/2, y, low),
                           (w/2, y, h), (-w/2, y, h)]
                edges = []
                for index, start in enumerate(corners):
                    end = corners[(index + 1) % 4]
                    mid = tuple((a + b) / 2 for a, b in zip(start, end))
                    length = sum((a - b)**2 for a, b in zip(start, end))**.5
                    edges.append(dict(index=index, start=start, end=end, mid=mid, length=length))
                view = proof.drawing(code)
                self.assertEqual(len(face_edges({'edges': edges}, view['plane'], view['at'])), 4)
                with self.assertRaisesRegex(ValueError, 'no edges'):
                    face_edges({'edges': edges}, 'y', center)

    def test_rail_dimension_citations_follow_the_mounting_table(self):
        from hiwin_we_test import proof
        for size in BOTTOM:
            for mount, page in (('R', '73'), ('T', '75')):
                code = f'WER{size}{mount}1000P'
                part = parse(code)
                w, h = (float(part.spec[k]) for k in ('WR', 'HR'))
                rows = proof.dimensions(code, {'bbox': [0, h, -w / 2, w / 2]}, {})
                self.assertTrue(all('printed p.' + page + ';' in r['note'] for r in rows))

    def test_top_rail_uses_visible_portions_with_honest_calibration(self):
        from hiwin_we_test import proof
        for size in BOTTOM:
            with self.subTest(size=size):
                code = f'WER{size}R1000C'
                view = proof.drawing(code)
                drawn_size = size if size in (17, 21, 27) else 27
                row = BLOCKS[f'WEH{drawn_size}CA']
                self.assertEqual(view['size_mm'], (float(row['WR']), float(row['HR'])))
                self.assertEqual((view['page'], view['plane'], view['at']), (75, 'y', 0))
                self.assertIn('occluded', view['source_html'])
                notes = ' '.join(proof.notes(code, {}, {
                    'scale_x_vs_y': 1.01, 'stroke_mm': .3, 'pt_per_mm': 1.4}))
                for text in ('not a complete rail section', 'Do not derive geometry',
                             'X/Y scale ratio 1.010000', 'Half-stroke uncertainty'):
                    self.assertIn(text, notes)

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
                            reader.index('let configuration = code.sub_string('))
            # SolidCraft knows two kinds; any other one ends in a script error.
            self.assertLessEqual(set(re.findall(r'refuse\("([^"]*)"', reader)), {'invalid', 'not_modelled'})
            for rule in ('this design accepts standalone WER rails', 'expected WER<size>', 'WE sizes are',
                         'rail mounting must be R', 'use the rail design matching', 'rail options allow RC only',
                         'special E rails', 'interchangeable rails support accuracy', 'rail length must be',
                         'selected equal-end layout intersects'):
                self.assertIn(rule, reader)
            self.assertIn('configuration.to_string()', reader)


class AllRailLengths(unittest.TestCase):
    def test_all_lengths_use_independently_validated_layout(self):
        for design, mounting in [('we-rail', 'R'), ('we-bottom-rail', 'T')]:
            rows = next(iter(tables(design).values()))
            for size, pitch, standard_end, fit_d, source, page in rows[1:]:
                size, pitch, standard_end = int(size), int(pitch), int(standard_end)
                for length in range(100, 4001):
                    if (length - 2 * standard_end) % pitch == 0:
                        count, end = (length - 2 * standard_end) // pitch + 1, float(standard_end)
                    else:
                        count = (length - 1) // pitch + 1
                        end = (length - (count - 1) * pitch) / 2
                    self.assertEqual((count, end), rail_layout(size, length))
                    self.assertEqual(end * 2 > float(fit_d), rail_holes_fit(size, end, mounting))


class BlockSpacing(unittest.TestCase):
    """A grease fitting G (pp.73-74) must not reach the next block."""
    RULE = 'pp.69,73-74: the blocks with their grease fittings G between them do not fit on this rail length'

    def test_the_gap_between_blocks_holds_the_fitting(self):
        with self.assertRaises(ValueError) as raised:
            parse('WEH17CA2R103ZAC')
        self.assertEqual(str(raised.exception), self.RULE)
        for model, row in BLOCKS.items():
            for count in (2, 3, 4):
                need = count*float(row['L'])+(count-1)*float(row['G'])
                for length in range(100, 700, 7):
                    try:
                        parse(f'{model}{count}R{length}ZAC')
                    except ValueError:
                        continue
                    self.assertGreaterEqual(length, need)

    def test_reader_has_the_rule_and_the_shortest_pitch(self):
        reader = (ROOT/'vendors/hiwin/we/guideway/parametric/we-carriage/generator.rhai').read_text()
        self.assertIn(self.RULE, reader)
        self.assertIn('let shortest_pitch = total_l + fitting;', reader)
