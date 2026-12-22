"""US stock boundaries and Economy refusals, independent of SolidCraft."""
import json
from math import pi
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'vendors/misumi/sfj/shaft/src'
spec = importlib.util.spec_from_file_location('sfj_test', SRC / '__init__.py', submodule_search_locations=[str(SRC)])
package = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = package
spec.loader.exec_module(package)
from sfj_test.shaft import parse, SIZES, TYPES, REFUSALS, STOCK, FLATS, UNMODELLED
from sfj_test.check import evaluate, evaluate_tapped
from sfj_test.shaft import TAP, STEP, STEP_TYPES


class ShaftTests(unittest.TestCase):
    def test_stepped_alteration_grammar_and_length(self):
        from runtime.fieldtemplate import load, Refusal
        template = load(SRC.parent / 'parametric/end-stepped-shaft').templates[0]
        fields = dict(part_type='PSSFPH', size=50, length=1499.999,
                      step_f=300, step_p=60, thread_m='10.0', step_t=300,
                      sc=1500, alts='LKC')
        code = template.print(fields)
        self.assertEqual(template.match(code), fields)
        # The longest alteration text still prints as a code SolidCraft reads.
        self.assertLessEqual(len(template.print({**fields, 'alts': 'X'*64})), 128)
        # A catalog-valid largest-diameter both-end example with LKC.
        part = parse('PSSFPH50-1299.1-F100-P40-M20-T100-SC100-LKC')
        self.assertTrue(part.precision)
        # US pp.249, 253 list LKC once. The template lets the other printed
        # alterations through, so that the reader can name the reason.
        for alt in ('LKC-LKC', 'BOGUS', 'FC10-E8'):
            with self.subTest(alteration=alt):
                self.assertEqual(template.match(code[:-3] + alt), {**fields, 'alts': alt})
                with self.assertRaisesRegex(ValueError, 'duplicate LKC|only LKC'):
                    parse('PSSFPH50-1299.1-F100-P40-M20-T100-SC100-' + alt)
        for alt in ('LKC-' * 40 + 'LKC', 'LKC/SC10', ''):
            with self.subTest(alteration=alt):
                with self.assertRaisesRegex(ValueError, 'alts'):
                    template.print({**fields, 'alts': alt})
                invalid = code.rsplit('-', 1)[0] + '-' + alt
                if len(invalid) > 128:
                    with self.assertRaisesRegex(Refusal, 'longer than 128'):
                        template.match(invalid)
                else:
                    self.assertIsNone(template.match(invalid))

    def test_pilot_depth_is_an_appearance_assumption(self):
        import tomllib
        sources = tomllib.loads((SRC.parent / 'sources.toml').read_text())
        depth = next(row for row in sources['dimension'] if row['id'] == 485)
        self.assertEqual(depth['status'], 'approximate')
        self.assertIn('threshold does not specify', depth['page'])

    def test_parity_codes_and_independent_parameters(self):
        from runtime.parity_codes import misumi_sfj_shaft as maker
        from types import SimpleNamespace
        gen = SimpleNamespace(dir=SRC.parent)
        probes = maker.codes(gen, 2)
        self.assertEqual(probes, maker.codes(gen, 2))
        self.assertEqual(len(dict(probes)), len(probes))
        with self.assertRaises(ValueError):
            maker.codes(gen, -1)
        families = set()
        for code, kind in probes:
            with self.subTest(code=code):
                if kind == 'valid':
                    part = parse(code)
                    families.add(part.family)
                    result = maker.expected(part)
                    self.assertEqual(result['configuration'], part.size)
                    self.assertEqual(result['parameters']['length'], part.length)
                elif kind.startswith('invalid:'):
                    with self.assertRaises(ValueError):
                        parse(code)
        self.assertEqual(families, {'', 'T', 'C', 'W', 'Z', 'PG', 'PH'})
        flat = maker.expected(parse('SFJ20-100-WFC5-A2-E4'))['parameters']
        self.assertEqual((flat['cut_depth'], flat['cut_start'], flat['cut_end']), ('2', 2, 4))
        step = maker.expected(parse('SFPG12-100-F10-P8-M4-SC5'))['parameters']
        self.assertEqual((step['step_d'], step['step_f'], step['step_t'], step['both_ends']), (8, 10, 1, 0))
        tapped = maker.expected(parse('SFJW12-100-M4-N5'))['parameters']
        self.assertEqual((tapped['tap_m'], tapped['tap_n'], tapped['pilot_l'], tapped['pilot_r']), (4, 5, 10, 12.5))

    def test_valid_code_template_captures_and_type_tables(self):
        """Keep CI's valid codes aligned with the packaged reader inputs."""
        import csv
        import tomllib
        from runtime.fieldtemplate import Template
        designs = {}
        for design in (SRC.parent / 'parametric').iterdir():
            manifest = tomllib.loads((design / 'generator.toml').read_text())
            templates = [Template.parse(row['pattern'], choices={k: v['values'] for k, v in manifest['parameters'].items() if v['type'] == 'choice'}, parameters=manifest['parameters'])
                         for row in manifest['template']]
            with (design / 'tables/types.csv').open(newline='') as stream:
                types = {row['key'] for row in csv.DictReader(stream)}
            designs[design.name] = templates, types
        checked = 0
        for raw in (SRC.parent / 'codes.txt').read_text().splitlines():
            code = raw.strip()
            if not code or code.startswith(('#', '!')):
                continue
            part = parse(code)
            if part.step_p:
                name = 'end-stepped-shaft'
            elif part.family:
                name = 'end-tapped-shaft'
            elif part.flat_end is not None:
                name = 'two-set-flat-shaft'
            elif part.flat_length is not None:
                name = 'set-flat-shaft'
            elif part.flat_at is not None:
                name = 'wrench-shaft'
            else:
                name = 'straight-shaft'
            templates, types = designs[name]
            with self.subTest(code=code, design=name):
                captures = next((m for t in templates if (m := t.match(code)) is not None), None)
                self.assertIsNotNone(captures)
                self.assertEqual(captures['part_type'], part.part_type)
                self.assertEqual(str(captures['size']), part.size)
                self.assertIn(part.base_type, types)
            checked += 1
        self.assertGreater(checked, 100)
        self.assertLessEqual(checked, 210)

    def test_one_design_reads_economy_codes_to_refuse_them(self):
        from runtime.fieldtemplate import load
        for design in (SRC.parent / 'parametric').iterdir():
            templates = load(design)
            for typ in TYPES:
                for prefix in ('E-', 'C-'):
                    found = templates.match(prefix + typ + '13-100')
                    if design.name == 'straight-shaft':
                        self.assertNotIn('part_type', found[1])
                    else:
                        self.assertIsNone(found)

    def test_configuration_activations_reference_preceding_rows(self):
        recipes = sorted((SRC.parent / 'parametric').glob('*/*.recipe.json'))
        self.assertEqual(len(recipes), 6)
        activations = 0
        for recipe in recipes:
            rows = set()
            for index, step in enumerate(json.loads(recipe.read_text())['commands']):
                params = step.get('params', {})
                if step['command'] == 'config.row':
                    rows.add(params['name'])
                elif step['command'] == 'config.activate':
                    activations += 1
                    with self.subTest(design=recipe.parent.name, command=index + 1):
                        self.assertIn(params['row'], rows,
                                      'Activation must name a row already declared in this recipe')
        self.assertEqual(activations, 2)

    def test_package_limits_and_entry_modules(self):
        import ast
        import tomllib
        from runtime.rhai_depth import depths
        root = SRC.parent
        for path in root.rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts:
                with self.subTest(file=path.relative_to(root)):
                    self.assertLess(path.stat().st_size, 200 * 1024)
        manifest = tomllib.loads((root / 'generator.toml').read_text())
        for entry in manifest['entry'].values():
            self.assertTrue((SRC / (entry.split(':')[0] + '.py')).is_file())
        check_module = manifest['entry']['check'].split(':')[0]
        imports = [node for node in ast.parse((SRC / (check_module + '.py')).read_text()).body
                   if isinstance(node, ast.ImportFrom) and node.module == 'runtime.check']
        self.assertTrue(any(alias.name == 'run_measure' for node in imports for alias in node.names),
                        'The check entry must import run_measure at module scope')
        for reader in (root / 'parametric').glob('*/generator.rhai'):
            for line, depth, in_function in depths(reader.read_text()):
                with self.subTest(reader=reader.parent.name, line=line):
                    self.assertLessEqual(depth, 14 if in_function else 12)

    def test_conservative_reader_depth(self):
        from sfj_test.reader_depth import budgets, measure
        for reader in (SRC.parent / 'parametric').glob('*/generator.rhai'):
            for name, depth, _ in budgets(reader.read_text()):
                with self.subTest(reader=reader.parent.name, function=name):
                    self.assertLessEqual(depth, 10)
        simple = 'fn f(x) { if x { 1 } }'
        ladder = 'fn f(x) { if x { 1 } else if x { 2 } else if x { 3 } }'
        self.assertGreater(measure(ladder), measure(simple))
        self.assertGreater(measure('fn f(x) { x[x[x[0]]] }'),
                           measure('fn f(x) { x[0] }'))

    def test_reader_depth_counts_method_receivers(self):
        from sfj_test.reader_depth import measure
        for reader in (SRC.parent / 'parametric').glob('*/generator.rhai'):
            import re
            for literal in re.findall(r'#[{]([^{}]*)[}]', reader.read_text()):
                self.assertNotRegex(literal, r'\blet\b')
        simple = 'fn f(x) { x.to_string(); }'
        chained = 'fn f(x) { x.to_string().trim().to_upper(); }'
        self.assertGreater(measure(chained), measure(simple))
        self.assertEqual(measure(chained), measure(chained.replace('.', '\n.')))
        self.assertLess(measure('fn f(x) { x.f().g(); x.f().g(); }'),
                        measure('fn f(x) { x.f().g().f().g(); }'))
        self.assertGreater(measure('fn f(x) { x[0].f().g(); }'),
                           measure('fn f(x) { x[0]; }'))

    def test_recipe_parameters_and_configuration_targets(self):
        import re
        # Numeric geometry fields may contain parameter expressions. Text fields
        # such as feature names, thread designations and axes are not expressions.
        scalar = {'diameter', 'distance', 'length', 'width', 'height', 'radius'}
        vector = {'center', 'corner', 'base', 'from'}
        units = {'mm', 'deg', 'in', 'm'}
        for recipe in (SRC.parent / 'parametric').glob('*/*.recipe.json'):
            commands = json.loads(recipe.read_text())['commands']
            declared = set()
            for step in commands:
                params = step.get('params', {})
                if step['command'] == 'parameters.add':
                    name = params['name']
                    self.assertNotIn(name, units)
                    self.assertNotIn(name, declared)
                    declared.add(name)
                    if params.get('unit') != 'text':
                        names = set(re.findall(r'[A-Za-z_][A-Za-z_0-9]*', params['expression']))
                        self.assertFalse(names - declared - units)
                elif step['command'].startswith(('solid.', 'sketch.')):
                    for key, value in params.items():
                        values = value if key in vector and isinstance(value, list) else [value] if key in scalar else []
                        for expression in values:
                            if isinstance(expression, str):
                                names = set(re.findall(r'[A-Za-z_][A-Za-z_0-9]*', expression))
                                with self.subTest(recipe=recipe.parent.name, expression=expression):
                                    self.assertFalse(names - declared - units)
                elif step['command'] == 'config.configure':
                    self.assertFalse(set(params['params']) - declared)
                elif step['command'] == 'config.column':
                    self.assertIn(params['parameter'], declared)
                elif step['command'] == 'config.rule':
                    def conditions(value):
                        if isinstance(value, dict):
                            if value.get('type') == 'parameter':
                                self.assertIn(value['parameter'], declared)
                            for child in value.values():
                                conditions(child)
                        elif isinstance(value, list):
                            for child in value:
                                conditions(child)
                    conditions(params['rules'])
            self.assertLessEqual(len(declared), 64)

    def test_all_text_parameters_fit_host_limits(self):
        import tomllib
        manifests = sorted((SRC.parent / 'parametric').glob('*/generator.toml'))
        self.assertEqual(len(manifests), 6)
        for path in manifests:
            parameters = tomllib.loads(path.read_text())['parameters']
            for name, parameter in parameters.items():
                if parameter['type'] != 'text':
                    continue
                with self.subTest(design=path.parent.name, parameter=name):
                    self.assertIs(type(parameter.get('min')), int)
                    self.assertIs(type(parameter.get('max')), int)
                    self.assertLessEqual(1, parameter['min'])
                    self.assertLessEqual(parameter['min'], parameter['max'])
                    self.assertLessEqual(parameter['max'], 128)

    def test_reader_schema_and_parser_traps(self):
        import csv
        import re
        import tomllib
        reserved = set('thread fn let const import export private static shared go spawn sync async await yield package super module default void null case public protected new use with is var match goto exit print debug eval'.split())
        for design in (SRC.parent / 'parametric').iterdir():
            if not design.is_dir():
                continue
            manifest = tomllib.loads((design / 'generator.toml').read_text())
            # Parameter types belong to the reader manifest, not recipe units.
            for parameter in manifest.get('parameters', {}).values():
                self.assertIn(parameter['type'], {'choice', 'map', 'int', 'decimal', 'text'})
            reader = (design / 'generator.rhai').read_text()
            self.assertNotRegex(reader, r'\.to_(?:float|int)\(')
            self.assertNotIn('refuse("unmodelled",', reader)
            self.assertIn('parse_float(text)', reader)
            self.assertFalse(re.search(r'\.(?:trim|make_upper|pad|truncate)\([^;\n]*\)\s*\.', reader))
            for name in re.findall(r'\b(?:let|const)\s+(\w+)', reader):
                self.assertNotIn(name, reserved)
            for table in (design / 'tables').glob('*.csv'):
                self.assertRegex(table.stem, r'^[A-Za-z0-9_]+$')
                with table.open(newline='') as stream:
                    for row in csv.reader(stream):
                        self.assertTrue(all(len(cell) <= 512 for cell in row))
            commands = json.loads(next(design.glob('*.recipe.json')).read_text())['commands']
            self.assertFalse(any('fillet' in step['command'] for step in commands),
                             'Adding rounds requires an exhaustive edge-fit test for every size')

    def test_published_unmodelled_types(self):
        for typ, row in UNMODELLED.items():
            with self.subTest(typ=typ), self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                parse(f'{typ}12-100-M4')
            self.assertIn(row['page'], {'202', '204', '206', '208', '210', '248', '252'})
        # One design reads these types, only to refuse them.
        readers = [reader.parent.name for reader in (SRC.parent / 'parametric').glob('*/generator.rhai')
                   if 'table("unmodelled",' in reader.read_text()]
        self.assertEqual(readers, ['straight-shaft'])
        with self.assertRaisesRegex(ValueError, 'type not listed'):
            parse('UNKNOWN12-100')

    def test_every_size_and_finish_boundaries(self):
        for typ in TYPES.keys() - {'RSFJ', 'ZSFJ'}:
            for size, row in SIZES.items():
                for length in (row['l_min'], row['l_max']):
                    with self.subTest(typ=typ, size=size, length=length):
                        self.assertEqual(parse(f'{typ}{size}-{length}').size, size)
                for length in (float(row['l_min'])-1, float(row['l_max'])+1):
                    with self.assertRaisesRegex(ValueError, 'range'):
                        parse(f'{typ}{size}-{length}')

    def test_special_stock_tables(self):
        for key, row in STOCK.items():
            typ = 'RSFJ' if key.startswith('R') else 'ZSFJ'
            size = key[len(typ):]
            lengths = (row['l_min'], row['l_max'])
            if typ == 'ZSFJ':
                lengths = row['fixed_lengths'].split('|')
            for length in lengths:
                part = parse(f'{key}-{length}')
                self.assertEqual(part.spec['l_max'], row['l_max'])
                self.assertEqual(part.spec['g6_lower'], SIZES[size]['g6_lower'])
            for length in (int(row['l_min'])-1, int(row['l_max'])+1):
                with self.assertRaises(ValueError):
                    parse(f'{key}-{length}')
            if typ == 'RSFJ':
                self.assertTrue(parse(f'{key}-{row["l_min"]}.1-LKC').precision)
        for code in ('RSFJ35-100', 'RSFJ40-100', 'RSFJ50-100',
                     'RSFJ6-19', 'RSFJ6-501', 'ZSFJ6-100',
                     'ZSFJ12-200', 'ZSFJ10-100-LKC'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                parse(code)

    def test_economy_refusal_and_suggestions(self):
        for code, row in REFUSALS.items():
            with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US') as got:
                parse(code)
            if row['standard'] != 'NONE':
                self.assertIn(row['standard'], str(got.exception))
        with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
            parse('C-PSFJ6-20')

    def test_options_and_increments(self):
        self.assertEqual(parse('SSFJ10-123.4-LKC').length, 123.4)
        for code in ('SFJ6-20.1', 'SFJ6-20.01-LKC', 'SFJ6-20-SC13', 'SFJ6-20-LKC-LKC'):
            with self.assertRaises(ValueError):
                parse(code)
        with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
            parse('PSFGT12-60-M6')

    def test_checker_detects_wrong_envelope(self):
        part = parse('SFJ6-20-LKC')
        good = {'bodies': [{'closed': True, 'volume_mm3': pi*3**2*20, 'bbox': {'min': [0,-3,-3], 'max': [20,3,3]}}]}
        self.assertTrue(all(r[0] for r in evaluate(part, good).rows))
        good['bodies'][0]['bbox']['max'][1] = 4
        self.assertTrue(any(r[0] is False for r in evaluate(part, good).rows))
        self.assertTrue(any(r[0] is False for r in evaluate(part, {}).rows))

    def test_checker_rejects_box_and_displaced_stock(self):
        part = parse('SFJ6-20')
        body = {'closed': True, 'volume_mm3': 6*6*20,
                'bbox': {'min': [0,-3,-3], 'max': [20,3,3]}}
        rows = evaluate(part, {'bodies': [body]}).rows
        self.assertTrue(any(r[0] is False and 'volume' in r[1] for r in rows))
        body['volume_mm3'] = pi*3**2*20
        body['bbox'] = {'min': [1,-3,-3], 'max': [21,3,3]}
        rows = evaluate(part, {'bodies': [body]}).rows
        self.assertTrue(any(r[0] is False and 'datum X' in r[1] for r in rows))

    def test_nominal_tolerances_are_gaps(self):
        part = parse('SFJ6-20')
        body = {'closed': True, 'volume_mm3': pi*3**2*20,
                'bbox': {'min': [0,-3,-3], 'max': [20,3,3]}}
        limits = [r for r in evaluate(part, {'bodies': [body]}).rows
                  if 'limit' in r[1]]
        self.assertEqual(len(limits), 2)
        self.assertTrue(all(r[0] == 'GAP' for r in limits))

    def test_lkc_tolerance_boundaries(self):
        for length, tolerance in ((199.9, .03), (200, .05),
                                  (499.9, .05), (500, .1)):
            part = parse(f'SFJ10-{length}-LKC')
            body = {'closed': True, 'volume_mm3': pi*5**2*length,
                    'bbox': {'min': [0,-5,-5], 'max': [length,5,5]}}
            row = next(r for r in evaluate(part, {'bodies': [body]}).rows
                       if r[1] == 'L (LKC)')
            self.assertEqual(row[4], f'+-{tolerance:g}')

    def test_precision_length_limits_and_wrong_nominal_for_every_family(self):
        # A displacement inside the manufacturing band must still fail the
        # nominal geometry check. Cover both sides of each printed breakpoint.
        from sfj_test.check import precision_length
        from runtime.check import Rows
        for source in ('S203 p.203', 'S1204 p.204', 'S1206 p.206',
                       'S1208 p.208', 'S1210 p.210', 'S1248 p.248', 'S1252 p.252'):
            for length, band in ((199.9, .03), (200, .05), (499.9, .05), (500, .1)):
                for actual in (None, length, length + .01):
                    with self.subTest(source=source, length=length, actual=actual):
                        rows = Rows()
                        precision_length(rows, length, actual, source)
                        nominal = next(r for r in rows.rows if r[1] == 'L nominal geometry')
                        self.assertIs(nominal[0], actual == length)
                        limits = [r for r in rows.rows if r[1].endswith('limit')]
                        self.assertEqual([r[2] for r in limits],
                                         [f'{length-band:.4g}', f'{length+band:.4g}'])
                        self.assertTrue(all(r[0] == 'GAP' and r[5] == source for r in limits))

    def test_lkc_nominal_check_reaches_straight_tapped_and_stepped_rows(self):
        for code in ('SFJ20-100-LKC', 'SFJT20-100-M6-LKC',
                     'SFPG20-100-F10-P16-M6-SC0-LKC'):
            part = parse(code)
            body = {'closed': True, 'bbox': {'min': [0, -10, -10],
                                             'max': [100.01, 10, 10]}}
            if part.family:
                rows = evaluate_tapped(part, {'bodies': [body]}, steps={'L': 100.01}).rows
            else:
                rows = evaluate(part, {'bodies': [body]}).rows
            with self.subTest(code=code):
                self.assertIs(next(r for r in rows if r[1] == 'L (LKC)')[0], True)
                self.assertIs(next(r for r in rows if r[1] == 'L nominal geometry')[0], False)
                self.assertEqual(len([r for r in rows if r[1].startswith('L LKC ')
                                      and r[0] == 'GAP']), 2)

    def test_proof_section_area_detects_missing_material(self):
        from sfj_test import proof
        from math import acos, sqrt
        cases = [('SFJ20-100', pi*100),
                 ('SFJ20-100-SC0', pi*100 - 2*(100*acos(8.5/10)-8.5*sqrt(27.75))),
                 ('SFJ20-100-FC5-A0', pi*100-(100*acos(8/10)-8*6)),
                 ('SFJ20-100-WFC5-A0-E10', pi*100-(100*acos(8/10)-8*6)),
                 ('SFJ20-100-FC5-A10', pi*100)]
        for code, area in cases:
            with self.subTest(code=code):
                row = proof.dimensions(code, {'bbox': (-10,10,-10,10), 'area': area}, {})[-1]
                self.assertAlmostEqual(row['printed'], area)
                self.assertLessEqual(abs(row['ours']-row['printed']), row['tol'])
                bad = proof.dimensions(code, {'bbox': (-10,10,-10,10), 'area': area-1}, {})[-1]
                self.assertGreater(abs(bad['ours']-bad['printed']), bad['tol'])
                missing = proof.dimensions(code, {'bbox': (-10,10,-10,10)}, {})[-1]
                self.assertIsNone(missing['ours'])

    def test_tapped_end_section_requires_bore_area_and_center(self):
        from sfj_test import proof
        from sfj_test.shaft import THREADS
        from math import acos, sqrt
        for key, spec in TAP.items():
            family, size = key[0], key[1:]
            for thread in spec['m_options'].split('|'):
                # The catalog limits differ by material; use the accepted
                # samples rather than assuming one material offers every tap.
                code = f'SFJ{family}{size}-100-M{thread}'
                if family in 'WZ':
                    code += f'-N{thread}'
                if family in 'CZ':
                    code += '-SC0'
                try:
                    part = parse(code)
                except ValueError:
                    continue
                diameter = float(size)
                bore = float(THREADS[thread]['pilot'])
                expected = pi*(diameter**2-bore**2)/4
                if part.wrench:
                    radius = diameter/2
                    chord = float(FLATS[size]['width'])/2
                    expected -= 2*(radius**2*acos(chord/radius)-chord*sqrt(radius**2-chord**2))
                props = dict(bbox=(-diameter/2, diameter/2, -diameter/2, diameter/2),
                             area=expected, centroid=[0, 0])
                with self.subTest(code=code):
                    rows = proof.dimensions(code, props, {})
                    self.assertAlmostEqual(rows[-1]['printed'], expected)
                    self.assertEqual(len(rows), 7)
                    self.assertIn(THREADS[thread]['source'], rows[-1]['note'])
                    # Filling in the bore preserves both spans but must fail.
                    bad = proof.dimensions(code, dict(props, area=expected+pi*bore**2/4), {})[-1]
                    self.assertGreater(abs(bad['ours']-bad['printed']), bad['tol'])
                    moved = proof.dimensions(code, dict(props, centroid=[1, 0]), {})[2]
                    self.assertGreater(abs(moved['ours']-moved['printed']), moved['tol'])

    def test_proof_centroid_detects_reversed_and_translated_flats(self):
        from sfj_test import proof
        from math import acos
        # For D20/h2 the removed segment has first moment 2/3 * 6**3.
        area = pi*100 - (100*acos(.8)-48)
        expected = -144/area
        for code, vertical in (('SFJ20-100', 0), ('SFJ20-100-SC0', 0),
                               ('SFJ20-100-FC5-A0', expected),
                               ('SFJ20-100-WFC5-A0-E10', expected),
                               ('SFJ20-100-FC5-A10', 0)):
            for centroid in ([0, vertical], [1, vertical], [0, vertical+1]):
                rows = proof.dimensions(code, {'bbox': (-10,10,-10,10),
                                               'centroid': centroid}, {})[2:4]
                with self.subTest(code=code, centroid=centroid):
                    self.assertEqual([r['printed'] for r in rows], [0, vertical])
                    self.assertEqual([abs(r['ours']-r['printed']) <= r['tol'] for r in rows],
                                     [centroid[0] == 0, centroid[1] == vertical])
            missing = proof.dimensions(code, {'bbox': (-10,10,-10,10)}, {})[2:4]
            self.assertTrue(all(r['ours'] is None for r in missing))
        reversed_rows = proof.dimensions('SFJ20-100-FC5-A0',
                                         {'bbox': (-10,10,-8,10),
                                          'centroid': [0, -expected]}, {})
        self.assertGreater(abs(reversed_rows[3]['ours']-reversed_rows[3]['printed']),
                           reversed_rows[3]['tol'])

    def test_section_moments_detect_equal_area_outline_changes(self):
        from sfj_test import proof
        # Integrate horizontal strips independently of the closed-form formulas.
        from math import sqrt
        for code in ('SFJ20-100', 'SFJ20-100-SC0', 'SFJ20-100-FC5-A0',
                     'SFJT20-100-M6', 'SFJC20-100-M6-SC0'):
            part = parse(code)
            bore = part.pilot(part.threads[0])[0]/2 if part.threads else 0
            low, high = -10, 10
            if part.flat_at == 0:
                low, high = -8.5, 8.5
            elif part.flat_start == 0 and part.flat_length is not None:
                high = 8
            area = first = iu = iv = 0
            slices = 40000
            dz = (high-low)/slices
            for index in range(slices):
                z = low + (index+.5)*dz
                outer = sqrt(100-z*z)
                inner = sqrt(max(0, bore*bore-z*z))
                strip = 2*(outer-inner)*dz
                area += strip
                first += z*strip
                iu += z*z*strip
                iv += 2/3*(outer**3-inner**3)*dz
            props = dict(bbox=(-10, 10, low, high), area=area,
                         centroid=[0, first/area], Iu=iu-first*first/area, Iv=iv)
            rows = proof.dimensions(code, props, {})[4:6]
            for row in rows:
                with self.subTest(code=code, item=row['item']):
                    self.assertAlmostEqual(row['ours']/row['printed'], 1, places=6)
                    wrong = dict(props, Iu=props['Iu']*1.01, Iv=props['Iv']*.99)
                    bad = next(r for r in proof.dimensions(code, wrong, {}) if r['item'] == row['item'])
                    self.assertGreater(abs(bad['ours']-bad['printed']), bad['tol'])
                    missing = next(r for r in proof.dimensions(code, dict(props, Iu=None, Iv=None), {}) if r['item'] == row['item'])
                    self.assertIsNone(missing['ours'])

    def test_proof_import_without_pypdf(self):
        # Whole import is under the stub: no hidden dependency on proof packages.
        from unittest.mock import patch
        with patch.dict(sys.modules, {'pypdf': None}):
            from sfj_test import proof
            self.assertEqual({key.split(':')[0] for key in proof.DRAWINGS},
                             {'straight', 'T', 'C', 'W', 'Z', 'PG', 'PH'})
            for code in ('SFJ6-20', 'SFJT12-100-M5', 'SFJC12-100-M5-SC10', 'SFJW12-100-M5-N5',
                         'SFJZ12-100-M5-N5-SC10', 'SFPG20-100-F10-P16-M6-SC0', 'SFPH20-100-F10-P16-M6-T10-SC5'):
                drawing = proof.drawing(code)
                size = float(parse(code).size)
                self.assertEqual((drawing['size_mm'], drawing['plane'], drawing['at']), ((size, size), 'x', 0))
                notes = ' '.join(proof.notes(code, {}, {}))
                self.assertIn('not to scale', notes)
                rows = proof.dimensions(code, {'bbox': (-size/2, size/2, -size/2, size/2)}, {})
                self.assertEqual([row['ours'] for row in rows[:2]], [size, size])

    def test_proof_section_accounts_for_end_flats(self):
        from sfj_test import proof
        from sfj_test.shaft import DEPTHS
        for code in ('SFJ20-100-SC0', 'SFJC20-100-M5-SC0',
                     'SFPG20-100-F10-P16-M6-SC0',
                     'SFJ20-100-FC5-A0', 'SFJ20-100-WFC5-A0-E10'):
            part = parse(code)
            vertical = (float(FLATS[part.size]['width']) if part.flat_at == 0
                        else 20-float(DEPTHS[part.size]['depth']))
            with self.subTest(code=code):
                rows = proof.dimensions(code, {'bbox': (-10, 10, -10, vertical-10)}, {})
                self.assertEqual([r['printed'] for r in rows[:2]], [20, vertical])
                self.assertEqual([r['ours'] for r in rows[:2]], [20, vertical])
                wrong = proof.dimensions(code, {'bbox': (-10, 10, -10, 10)}, {})
                self.assertGreater(abs(wrong[1]['ours']-wrong[1]['printed']), wrong[1]['tol'])
                self.assertIn('cannot establish a drawing match', ' '.join(proof.notes(code, {}, {})))

    def test_end_view_diameter_checks_both_axes_for_every_size(self):
        from sfj_test import proof
        codes = [line.strip() for line in (SRC.parent / 'codes.txt').read_text().splitlines()
                 if line.strip() and not line.startswith(('!', '#'))]
        covered = set()
        for code in codes:
            part = parse(code)
            key = (part.family or 'straight', part.size)
            if key in covered:
                continue
            covered.add(key)
            diameter = float(part.size)
            for axis in (0, 1):
                vertical = diameter
                if part.flat_at == 0:
                    vertical = float(FLATS[part.size]['width'])
                elif part.flat_length is not None and part.flat_start == 0:
                    from sfj_test.shaft import DEPTHS
                    vertical -= float(DEPTHS[part.size]['depth'])
                bounds = [-diameter/2, diameter/2, -diameter/2, vertical-diameter/2]
                bounds[2*axis+1] += 1
                rows = proof.dimensions(code, {'bbox': bounds}, {})
                with self.subTest(code=code, axis=axis):
                    self.assertEqual(len(rows), 2 if part.step_f else 7)
                    self.assertEqual(len({row['item'] for row in rows}), len(rows))
                    self.assertEqual([abs(row['ours'] - row['printed']) > row['tol']
                                      for row in rows[:2]], [axis == 0, axis == 1])
        self.assertEqual(covered, {tuple(key.split(':')) for key in proof.DRAWINGS})

    def test_overlay_registry_covers_each_catalog_size(self):
        from sfj_test import proof
        expected = {'straight:' + size for size in SIZES}
        for family in ('T', 'C', 'W', 'Z', 'PG', 'PH'):
            table = STEP if family in ('PG', 'PH') else TAP
            expected.update(family + ':' + key[len(family):]
                            for key in table if key.startswith(family))
        self.assertEqual(set(proof.DRAWINGS), expected)
        for key, drawing in proof.DRAWINGS.items():
            family, size = key.split(':')
            with self.subTest(overlay=key):
                self.assertEqual(drawing['size_mm'], (float(size), float(size)))
                self.assertGreater(drawing['stroke_pt'], 0)
                self.assertEqual(drawing['page'], 0)
                page = proof.VIEWS[family][0]
                self.assertTrue(drawing['url'].endswith(f'{int(page):04d}_001.pdf'))
                self.assertLess(drawing['clip'][0], drawing['clip'][2])
                self.assertLess(drawing['clip'][1], drawing['clip'][3])


class WrenchFlatTests(unittest.TestCase):
    def test_all_printed_sizes_and_sc_endpoints(self):
        for size, flat in FLATS.items():
            ell = int(flat['flat_length'])
            for at in (0, 100-ell):
                self.assertEqual(parse(f'SFJ{size}-100-SC{at}').flat_at, at)
            with self.assertRaisesRegex(ValueError, r'SC \+ l1'):
                parse(f'SFJ{size}-100-SC{101-ell}')
            self.assertTrue(parse(f'SFJ{size}-100.1-SC0-LKC').precision)

    def test_wsc_source_conflict_is_explicit(self):
        for code in ('SFJ6-100-WSC12-X8', 'PSFJ20-300-LKC-WSC12-X8',
                     'RSFJ30-100-X8-WSC12'):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, r'CONFLICT: US pp\.203, 209'):
                parse(code)
        for reader in (SRC.parent / 'parametric').glob('*/generator.rhai'):
            if reader.parent.name != 'end-stepped-shaft':    # pp.249 and 253 offer no WSC
                self.assertIn('CONFLICT: US pp.203, 209', reader.read_text())

    def test_invalid_sc_grammar(self):
        for code in ('SFJ3-100-SC0', 'SFJ6-20-SC-1', 'SFJ6-20-SC1.5',
                     'SFJ6-20-SC0-SC1', 'SFJ6-20-SC0-LKC-LKC',
                     'ZSFJ10-100-SC0'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                parse(code)

    def test_wrench_face_area_probes_follow_position_probe(self):
        from unittest.mock import patch
        from sfj_test.check import check
        part = parse('SFJ20-100-SC5')
        result = [{}, {'distance_mm': 17}, {'distance_mm': 5},
                  {'items': [{'area_mm2': 60}]}, {'items': [{'area_mm2': 61}]},
                  {'faces': [{'plane_normal': [0, 0, z], 'centroid': [10, 0, 8.5*z]} for z in (-1, 1)]}]
        with patch('sfj_test.check.run_measure', return_value=result) as measure, \
                patch('sfj_test.check.evaluate') as evaluate_mock:
            check(part, 'design', 'out')
        commands = measure.call_args.args[1]
        self.assertEqual([c['command'] for c in commands], ['inspect.measure']*5 + ['model.faces'])
        self.assertEqual(evaluate_mock.call_args.kwargs, {'places': [(10, -1), (10, 1)]})
        points = [c['params']['items'][0]['point'] for c in commands[-3:-1]]
        axial = float(FLATS['20']['flat_length'])
        half = float(FLATS['20']['width'])/2
        self.assertEqual(points, [[5+axial/2, 0, -half], [5+axial/2, 0, half]])
        self.assertEqual(evaluate_mock.call_args.args[-2:], ({'SC': 5}, [60, 61]))

    def test_each_wrench_flat_length_is_required(self):
        from math import sqrt
        for size, flat in FLATS.items():
            part = parse(f'SFJ{size}-100-SC5')
            chord = 2*sqrt((int(size)/2)**2-(float(flat['width'])/2)**2)
            axial = float(flat['flat_length'])
            for lengths in ((axial-1, axial+1), (axial, axial+1), ()):
                with self.subTest(size=size, lengths=lengths):
                    rows = evaluate(part, {}, flat_areas=[chord*x for x in lengths]).rows
                    individual = [r for r in rows if 'individual axial length' in r[1]]
                    self.assertEqual(len(individual), 2)
                    self.assertTrue(any(r[0] is False for r in individual))

    def test_flat_width_and_removed_volume(self):
        from math import acos, sqrt
        for size, flat in FLATS.items():
            part = parse(f'SFJ{size}-100-SC5')
            radius, half = int(size)/2, float(flat['width'])/2
            segment = radius**2*acos(half/radius)-half*sqrt(radius**2-half**2)
            volume = pi*radius**2*100-2*segment*float(flat['flat_length'])
            body = {'closed': True, 'volume_mm3': volume,
                    'bbox': {'min': [0,-radius,-radius], 'max': [100,radius,radius]}}
            area = 2*sqrt(radius**2-half**2)*float(flat['flat_length'])
            rows = evaluate(part, {'bodies': [body]}, 2*half, positions={'SC': 5},
                            flat_areas=(area, area)).rows
            self.assertFalse(any(r[0] is False for r in rows))
            bad = evaluate(part, {'bodies': [body]}, 2*half+1).rows
            self.assertTrue(any(r[0] is False and 'width W' in r[1] for r in bad))


class SetFlatTests(unittest.TestCase):
    def test_fc_boundaries(self):
        for size in SIZES:
            d = int(size)
            for length, start in ((1, 0), (3*d, 2)):
                part = parse(f'SFJ{size}-400-FC{length}-A{start}')
                self.assertEqual(part.flat_length, length)
                self.assertEqual(part.flat_start, start)
            with self.assertRaisesRegex(ValueError, '3xD'):
                parse(f'SFJ{size}-400-FC{3*d+1}-A0')
        for code in ('SFJ6-100-FC5-A1', 'SFJ6-20-FC11-A0',
                     'SFJ6-100-FC0-A0', 'SFJ6-100-FC5-A96',
                     'SFJ6-100-FC5', 'SFJ6-100-A0',
                     'SFJ6-100-FC5-A0-A2', 'SFJ6-100-FC5-A0-SC0',
                     'SFJ6-100-FC5.5-A0', 'SFJ6-100-FC5-A0.5'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                parse(code)
        self.assertEqual(parse('SFJ6-20-FC9-A2').flat_length, 9)
        self.assertEqual(parse('SFJ6-20-FC10-A2').flat_length, 10)

    def test_independent_fc_checks(self):
        from math import acos, sqrt
        from sfj_test.shaft import DEPTHS
        for size in SIZES:
            part = parse(f'SFJ{size}-100-FC5-A2')
            radius = int(size)/2
            depth = float(DEPTHS[size]['depth'])
            chord = radius-depth
            segment = radius**2*acos(chord/radius)-chord*sqrt(radius**2-chord**2)
            body = {'closed': True, 'volume_mm3': pi*radius**2*100-5*segment,
                    'bbox': {'min': [0,-radius,-radius], 'max': [100,radius,radius]}}
            rows = evaluate(part, {'bodies': [body]}, flat_depth=depth, positions={'A': 2},
                            flat_areas=[2*sqrt(radius**2-chord**2)*5]).rows
            self.assertFalse(any(r[0] is False for r in rows))
            bad = evaluate(part, {'bodies': [body]}, flat_depth=depth+1).rows
            self.assertTrue(any(r[0] is False and r[1] == 'FC depth h' for r in bad))
            position = next(r for r in rows if r[1] == 'FC position A')
            self.assertIs(position[0], True)
            unmeasured = evaluate(part, {'bodies': [body]}, flat_depth=depth).rows
            self.assertIs(next(r for r in unmeasured if r[1] == 'FC position A')[0], False)

    def test_fc_face_length_is_independent_of_total_volume(self):
        from math import sqrt
        from sfj_test.shaft import DEPTHS
        for size in SIZES:
            part = parse(f'SFJ{size}-100-FC5-A2')
            radius = int(size)/2
            chord = radius-float(DEPTHS[size]['depth'])
            width = 2*sqrt(radius**2-chord**2)
            for length in (None, 4, 5, 6):
                with self.subTest(size=size, measured_length=length):
                    areas = [] if length is None else [width*length]
                    rows = evaluate(part, {}, flat_areas=areas).rows
                    row = next(r for r in rows if r[1] == 'FC individual axial length')
                    self.assertIs(row[0], length == 5)

    def test_fc_probe_routing_with_and_without_shoulder(self):
        from unittest.mock import patch
        from sfj_test.check import check
        for start in (0, 2):
            part = parse(f'SFJ20-100-FC5-A{start}')
            result = [{}, {'distance_mm': 2}]
            if start:
                result.append({'distance_mm': start})
            result.append({'items': [{'area_mm2': 60}]})
            result.append({'faces': [{'plane_normal': [0, 0, 1],
                                       'centroid': [start+2.5, 0, 8]}]})
            with patch('sfj_test.check.run_measure', return_value=result) as measure, \
                    patch('sfj_test.check.evaluate') as evaluated:
                check(part, None, None)
            commands = measure.call_args.args[1]
            self.assertEqual(commands[-2]['params']['items'][0]['point'], [start+2.5, 0, 8])
            self.assertEqual(evaluated.call_args.args[-1], [60])
            self.assertEqual(evaluated.call_args.args[-2], {'A': start} if start else {})

    def test_registered_samples(self):
        for line in (SRC.parent / 'codes.txt').read_text().splitlines():
            code = line.strip()
            if not code or code.startswith('#'):
                continue
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(ValueError):
                        parse(code[1:])
                else:
                    parse(code)

    def test_flat_covering_whole_length(self):
        from math import acos, sqrt
        part = parse('SFJ20-30-FC30-A0')
        radius, depth = 10, 2
        chord = radius-depth
        segment = radius**2*acos(chord/radius)-chord*sqrt(radius**2-chord**2)
        body = {'closed': True, 'volume_mm3': (pi*radius**2-segment)*30,
                'bbox': {'min': [0,-10,-10], 'max': [30,10,8]}}
        rows = evaluate(part, {'bodies': [body]}, flat_depth=depth,
                        flat_areas=[2*sqrt(radius**2-chord**2)*30]).rows
        self.assertFalse(any(r[0] is False for r in rows))


class TwoSetFlatTests(unittest.TestCase):
    def test_wfc_rules(self):
        for size in SIZES:
            d = int(size)
            self.assertEqual(parse(f'SFJ{size}-{400 if d <= 30 else 1000}-WFC{3*d}-A0-E2').flat_end, 2)
        self.assertEqual(parse('SFJ6-40-WFC10-A0-E0').flat_length, 10)
        for suffix in ('WFC11-A0-E0', 'WFC5-A1-E0', 'WFC5-A0-E1',
                       'WFC5-A0', 'WFC5-E0', 'WFC5-A0-E0-E2',
                       'WFC5-A0-E0-FC5', 'WFC5-A0-E0-SC0',
                       'WFC5.5-A0-E0', 'WFC5-A0-E0.5',
                       'WFC5-A0-E28'):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                parse('SFJ6-40-'+suffix)

    def test_both_depths_and_total_cut_volume(self):
        from math import acos, sqrt
        from sfj_test.shaft import DEPTHS
        for size in SIZES:
            part = parse(f'SFJ{size}-100-WFC5-A0-E2')
            radius = int(size)/2
            depth = float(DEPTHS[size]['depth'])
            chord = radius-depth
            segment = radius**2*acos(chord/radius)-chord*sqrt(radius**2-chord**2)
            body = {'closed': True, 'volume_mm3': pi*radius**2*100-10*segment,
                    'bbox': {'min': [0,-radius,-radius], 'max': [100,radius,radius]}}
            rows = evaluate(part, {'bodies': [body]}, flat_depth=depth, second_depth=depth,
                            positions={'E': 2}, flat_areas=[10*sqrt(radius**2-chord**2)]*2,
                            places=[(2.5, 1), (95.5, 1)]).rows
            self.assertFalse(any(r[0] is False for r in rows))
            gaps = [r for r in rows if r[0] == 'GAP' and r[1].startswith('WFC')]
            self.assertEqual(len(gaps), 2)
            # Opposite length errors preserve volume and must fail both local rows.
            area = 2*sqrt(radius**2-chord**2)
            wrong = evaluate(part, {'bodies': [body]}, flat_depth=depth, second_depth=depth,
                             positions={'E': 2}, flat_areas=[4*area, 6*area]).rows
            self.assertEqual(sum(r[0] is False and 'individual length' in r[1] for r in wrong), 2)
            missing = evaluate(part, {'bodies': [body]}, flat_depth=depth, second_depth=depth).rows
            self.assertEqual(sum(r[0] is False and 'individual length' in r[1] for r in missing), 2)
            rows = evaluate(part, {'bodies': [body]}, flat_depth=depth, second_depth=depth+1).rows
            self.assertTrue(any(r[0] is False and r[1] == 'WFC second depth h' for r in rows))


class TappedTests(unittest.TestCase):
    def body(self, part):
        from math import acos, sqrt
        radius = int(part.size)/2
        volume = pi*radius**2*part.length
        for thread in part.threads:
            hole, depth, _ = part.pilot(thread)
            volume -= pi*hole**2*depth/4
        height = radius
        if part.wrench:
            half = float(FLATS[part.size]['width'])/2
            volume -= 2*float(FLATS[part.size]['flat_length'])*(radius**2*acos(half/radius)-half*sqrt(radius**2-half**2))
        return {'closed': True, 'volume_mm3': volume,
                'bbox': {'min': [0, -radius, -height], 'max': [part.length, radius, height]}}

    def measured(self, part):
        from math import sqrt
        faces = [{'cylinder': {'radius': part.pilot(t)[0]/2,
                  'origin': [-part.step_f-1 if i == 0 else part.length+part.step_t-part.pilot(t)[1], 0, 0]}}
                 for i, t in enumerate(part.threads)]
        threads = [{'designation': 'M'+t, 'axis': [1, 0, 0], 'axis_point': [0, 0, 0], 'start': 0 if i == 0 else part.length-part.pilot(t)[2],
                    'end': part.pilot(t)[2] if i == 0 else part.length}
                   for i, t in enumerate(part.threads) if t != '2.6']
        walls = [pi*part.pilot(t)[0]*part.pilot(t)[1] for t in part.threads]
        kw = {}
        if part.wrench:
            width, ell = [float(FLATS[part.size][k]) for k in ('width', 'flat_length')]
            kw = dict(flat_width=width, sc_distance=part.flat_at,
                      flat_area=2*sqrt((int(part.size)/2)**2-(width/2)**2)*ell)
        if part.wrench:
            kw['opposite_flat_area'] = kw['flat_area']
        return dict(faces=faces, threads=threads, walls=walls, **kw)

    def test_every_size_thread_and_family(self):
        for key, row in TAP.items():
            family, size = key[0], key[1:]
            for thread in row['m_options'].split('|'):
                second = f'-N{thread}' if family in 'WZ' else ''
                flat = '-SC5' if family in 'CZ' else ''
                part = parse(f'SFJ{family}{size}-200-M{thread}{second}{flat}')
                with self.subTest(code=part.code):
                    rows = evaluate_tapped(part, {'bodies': [self.body(part)]}, **self.measured(part)).rows
                    self.assertEqual([r[1] for r in rows if r[0] is False], [])

    def test_wrong_thread_and_diameter_fail(self):
        part = parse('SFJW12-100-M5-N8')
        good = self.measured(part)
        body = {'bodies': [self.body(part)]}
        for key, value in (('threads', good['threads'][:1]), ('faces', [])):
            with self.subTest(key=key):
                rows = evaluate_tapped(part, body, **dict(good, **{key: value})).rows
                self.assertTrue(any(r[0] is False for r in rows))

    def test_two_bores_cannot_reuse_one_correct_cylinder(self):
        for code in ('SFJW12-100-M5-N5', 'SFJW12-100-M5-N8'):
            part = parse(code)
            for end in range(2):
                measured = self.measured(part)
                # Keep all volume, thread and wall-area measurements correct.
                # Only the selected bore diameter is wrong or missing.
                for missing in (False, True):
                    faces = [dict(f) for f in measured['faces']]
                    if missing:
                        del faces[end]
                    else:
                        faces[end] = {'cylinder': {'radius': 0.25}}
                    with self.subTest(code=code, end=end, missing=missing):
                        rows = evaluate_tapped(part, {'bodies': [self.body(part)]},
                                              **dict(measured, faces=faces)).rows
                        self.assertTrue(any(r[0] is False and 'pilot bore diameter' in r[1]
                                            for r in rows))

    def test_displaced_thread_with_correct_length_fails(self):
        for code in ('SFJW12-100-M5-N8', 'SFPH20-100-F25-P16-M10-T20-SC5'):
            part = parse(code)
            for index in range(2):
                measured = self.measured(part)
                for i, thread in enumerate(measured['threads']):
                    depth = thread['end'] - thread['start']
                    thread['start'] = -part.step_f if i == 0 else part.length + part.step_t - depth
                    thread['end'] = thread['start'] + depth
                # Move outward, preserving length and the old end-selection condition.
                shift = -1 if index == 0 else 1
                measured['threads'][index]['start'] += shift
                measured['threads'][index]['end'] += shift
                with self.subTest(code=code, end=index):
                    rows = evaluate_tapped(part, {'bodies': [self.body(part)]}, **measured).rows
                    failures = [r[1] for r in rows if r[0] is False]
                    label = ('left M' if index == 0 else 'right N') + part.threads[index]
                    self.assertIn(label + ' thread at end face', failures)
                    self.assertNotIn(label + ' effective thread length M x 2', failures)

    def test_displaced_tapped_axis_fails_z_datum(self):
        part = parse('SFJT12-100-M5')
        body = self.body(part)
        body['bbox']['min'][2] += 1
        body['bbox']['max'][2] += 1
        rows = evaluate_tapped(part, {'bodies': [body]}, **self.measured(part)).rows
        self.assertIs(next(r for r in rows if r[1] == 'Z diameter')[0], True)
        self.assertIs(next(r for r in rows if r[1] == 'stock datum Z')[0], False)

    def test_missing_or_different_pilot_depth_is_a_gap(self):
        part = parse('SFJW12-100-M5-N8')
        measured = self.measured(part)
        body = {'bodies': [self.body(part)]}
        for walls in ([], [None, None], [w*1.1 for w in measured['walls']]):
            with self.subTest(walls=walls):
                rows = evaluate_tapped(part, body, **dict(measured, walls=walls)).rows
                gaps = [r for r in rows if 'pilot bore depth and point' in r[1]]
                self.assertEqual(len(gaps), 2)
                self.assertTrue(all(r[0] == 'GAP' for r in gaps))
                self.assertFalse(any(r[0] is False for r in rows))
                self.assertFalse(any('pilot bore wall area' in r[1] for r in rows))

    def test_missing_geometry_still_fails_with_declared_gaps(self):
        for code in ('SFJ12-100', 'SFJC12-100-M5-SC0',
                     'SFPG20-500-F25-P16-M10-SC10'):
            part = parse(code)
            rows = (evaluate_tapped if part.family else evaluate)(part, {}).rows
            with self.subTest(code=code):
                self.assertTrue(any(r[0] is False for r in rows))
                self.assertTrue(any(r[0] == 'GAP' for r in rows))
                self.assertTrue(all(r[0] == 'GAP' for r in rows
                                    if r[-1].startswith('DECLARED GAP:')))

    def test_every_length_boundary(self):
        for key, row in TAP.items():
            family, size = key[0], key[1:]
            thread = [m for m in row['m_options'].split('|') if m != row['m_g6_only']][0]
            tail = f'M{thread}' + (f'-N{thread}' if family in 'WZ' else '') + ('-SC0' if family in 'CZ' else '')
            for typ, low in (('SFJ', row['l_min_g6']), ('SFU', row['l_min'])):
                low, high = int(low), int(row['l_max'])
                for length, ok in ((low-1, False), (high+1, False), (high, True)):
                    with self.subTest(code=f'{typ}{family}{size}-{length}-{tail}'):
                        if ok:
                            parse(f'{typ}{family}{size}-{length}-{tail}')
                        else:
                            with self.assertRaisesRegex(ValueError, 'range'):
                                parse(f'{typ}{family}{size}-{length}-{tail}')

    def test_refusals_name_the_rule(self):
        for code, rule in (('SFJT6-30', 'thread after L'), ('SFJW6-30-M3', 'require M and N'),
                           ('SFJT6-30-M3-N3', 'M only'), ('SFJT6-30-M4', 'selection'),
                           ('SFUT12-100-M3', 'g6 diameter'), ('SFJC10-100-M5', 'require SC'),
                           ('SFJC10-107-M5-SC100', r'SC \+ l1'), ('SFJW30-60-M20-N20', 'M x 2'),
                           ('SFJW30-90-M20-N20', 'meet'), ('RSFJT35-100-M8', 'D <= 30'),
                           ('SFJT10-100-M5-MSC8', 'not modeled'), ('SFJ10-100-M5', 'tapped types only'),
                           ('E-PSFJT6-30-M3', 'not sold')):
            with self.subTest(code=code), self.assertRaisesRegex(ValueError, rule):
                parse(code)

    def test_recipe_has_a_rule_pair_per_switched_feature(self):
        path = SRC.parent / 'parametric/end-tapped-shaft/end-tapped-shaft.recipe.json'
        commands = json.loads(path.read_text())['commands']
        built = [c['params']['name'] for c in commands if c['command'] in ('solid.cylinder', 'solid.thread', 'solid.box')]
        rules = [r for c in commands if c['command'] == 'config.rule' for r in c['params']['rules']]
        self.assertEqual({r['effect']['feature'] for r in rules}, set(built))
        self.assertEqual(len(rules), 2*len(built))
        for command in commands:
            if command['command'] == 'solid.thread':
                p = command['params']
                self.assertEqual((p['faces'][0]['body'], p['single_face_selection']), ('Shaft', True))
                self.assertEqual(p['length'], 2*float(p['designation'][1:]))


def stepped_code(typ, key, **over):
    row = STEP[key]
    thread = row['m_options'].split('|')[0]
    values = dict(length=100, f=10, p=max(int(row['p_min']), int(float(thread))+3), m=thread, t=10, sc=5)
    values.update(over)
    both = key.startswith('PH')
    tail = f"-T{values['t']}" if both else ''
    return f"{typ}{key[2:]}-{values['length']}-F{values['f']}-P{values['p']}-M{values['m']}{tail}-SC{values['sc']}"


class SteppedTests(unittest.TestCase):
    def test_coincident_right_step_and_pilot_starts(self):
        for size in (40, 50):
            part = parse(f'SFPH{size}-100-F10-P11-M6-T15-SC10')
            # Synthetic model.faces reply: the exterior and bore cylinders
            # share X=100, but their radii are 5.5 and 2.5 mm.
            exterior = {'cylinder': {'origin': [100, 0, 0], 'radius': 5.5}}
            pilot = {'cylinder': {'origin': [100, 0, 0], 'radius': 2.5}}
            for faces, good in (([exterior, pilot], True), ([pilot, exterior], True),
                                ([exterior], False), ([], False),
                                ([exterior, {'cylinder': {'origin': [100, 0, 0], 'radius': 3}}], False),
                                ([exterior, {'cylinder': {'origin': [100, 1, 0], 'radius': 2.5}}], False)):
                with self.subTest(size=size, faces=faces):
                    rows = evaluate_tapped(part, {}, faces=faces).rows
                    row = next(r for r in rows if r[1] == 'right N6 pilot bore diameter (tap drill)')
                    self.assertIs(row[0], good)

    def test_all_accepted_step_p_thread_sc_combinations_fit(self):
        count = 0
        for typ, entry in STEP_TYPES.items():
            for key, spec in STEP.items():
                if not key.startswith(entry['family']):
                    continue
                size = key[2:]
                ell = int(FLATS[size]['flat_length'])
                for p in range(int(spec['p_min_g6']), int(spec['p_max']) + 1):
                    for m in spec['m_options'].split('|'):
                        for sc in range(101 - ell):
                            try:
                                part = parse(stepped_code(typ, key, p=p, m=m, sc=sc))
                            except ValueError:
                                continue
                            hole, depth, effective = part.pilot(m)
                            with self.subTest(code=part.code):
                                self.assertGreater(hole, 0)
                                self.assertGreater(depth, effective)
                                self.assertGreater((p - float(m))/2, 0)
                                self.assertGreater((p - hole)/2, 0)
                                # SC removes material only beyond W/2 in the
                                # D portion; even the thread envelope fits.
                                self.assertGreater(float(FLATS[size]['width']), float(m))
                                self.assertLessEqual(sc + ell, part.length)
                                self.assertLess(depth * len(part.threads), part.total)
                            count += 1
        self.assertGreater(count, 10000)

    def test_every_size_and_type(self):
        for typ, entry in STEP_TYPES.items():
            for key in STEP:
                if not key.startswith(entry['family']) or (entry['base'] == 'RSFJ' and int(key[2:]) > 30):
                    continue
                with self.subTest(typ=typ, key=key):
                    self.assertEqual(parse(stepped_code(typ, key)).base_type, entry['base'])

    def test_printed_boundaries(self):
        for key, row in STEP.items():
            family = key[:2]
            typ = 'SF'+family
            p = int(row['p_max'])
            factor = int(row['f_factor_g6'])
            good = [dict(p=int(row['p_min_g6'])), dict(p=p, f=factor*p, length=500), dict(f=2),
                    dict(length=int(row['l_max']), f=2, t=2), dict(sc=100-int(FLATS[key[2:]]['flat_length']))]
            bad = [dict(p=int(row['p_min_g6'])-1), dict(p=p+1), dict(f=1), dict(p=p, f=factor*p+1, length=500),
                   dict(length=int(row['l_max'])+1, f=2, t=2), dict(length=24),
                   dict(sc=101-int(FLATS[key[2:]]['flat_length']))]
            if row['p_min'] != row['p_min_g6']:
                with self.assertRaises(ValueError):
                    parse(stepped_code(f'SF{family[0]}U' if family == 'PG' else 'SFHU', key, p=int(row['p_min_g6'])))
            for over in good:
                with self.subTest(key=key, good=over):
                    parse(stepped_code(typ, key, **over))
            for over in bad:
                with self.subTest(key=key, bad=over), self.assertRaises(ValueError):
                    parse(stepped_code(typ, key, **over))

    def test_refusals_name_the_rule(self):
        for code, rule in (('SFPG20-100-F10-P18-M10-SC5', 'P outside'), ('SFPG20-100-F10-P12-M10-SC5', r'M \+ 3'),
                           ('SFPG20-100-F10-P16-M3-SC5', 'thread selection'), ('SFPH20-100-F10-P16-M10-SC5', 'require T'),
                           ('SFPG20-100-F10-P16-M10-T10-SC5', 'no T'), ('SFPG20-100.5-F10-P16-M10-SC5', 'increments'),
                           ('SFPG20-100-F10-P17-M10-SC5-LKC', None), ('SFPG8-100-F10-P6-M3-SC5-LKC', 'D - P'),
                           ('SFPG20-100-F10-P16-M10-SC5-FC10', 'only LKC'), ('SFPG20-500', 'ordered'),
                           ('SFPG30-100-F2-P9-M5-SC5', None), ('SFPH30-25-F5-P11-M8-T5-SC0', 'meet')):
            with self.subTest(code=code):
                if rule is None:
                    parse(code)
                else:
                    with self.assertRaisesRegex(ValueError, rule):
                        parse(code)

    def test_checker_rows(self):
        for code in ('SFPG20-100-F25-P16-M10-SC10', 'SFPH20-100.5-F25-P16-M10-T20-SC0-LKC', 'SFPH8-50-F5-P6-M3-T5-SC5'):
            part = parse(code)
            helper = TappedTests()
            body = helper.body(part)
            body['volume_mm3'] += pi*part.step_p**2*(part.step_f+part.step_t)/4
            body['bbox']['min'][0] = -part.step_f
            body['bbox']['max'][0] = part.length + part.step_t
            measured = helper.measured(part)
            for thread in measured['threads']:
                width = thread['end'] - thread['start']
                thread['start'] = -part.step_f if thread['start'] == 0 else part.length + part.step_t - width
                thread['end'] = thread['start'] + width
            measured['faces'].append({'cylinder': {'radius': part.step_p/2}})
            steps = {'F': part.step_f, 'L': part.length, 'T': part.step_t,
                     'P left': part.step_p, 'P right': part.step_p}
            with self.subTest(code=code):
                rows = evaluate_tapped(part, {'bodies': [body]}, steps=steps, **measured).rows
                self.assertEqual([r[1] for r in rows if r[0] is False], [])
                wrong = evaluate_tapped(part, {'bodies': [body]}, steps=dict(steps, F=1), **measured).rows
                self.assertTrue(any(r[0] is False and r[1] == 'F step length' for r in wrong))

    def test_overall_nominal_length_cannot_hide_inside_lkc_tolerance(self):
        # Hold every shoulder distance correct while perturbing the envelope.
        # This catches a misplaced end even when the individual probes pass.
        for key in STEP:
            for length in (100, 200, 500):
                for lkc in ('', '-LKC'):
                    p = int(STEP[key]['p_max'])
                    if lkc and int(key[2:]) - p <= 2:
                        p -= 1
                    if p < int(STEP[key]['p_min_g6']):
                        continue
                    part = parse(stepped_code('SF' + key[:2], key,
                                              length=length, p=p) + lkc)
                    for error in (0, -.01, .01, None):
                        measurement = {} if error is None else {'bodies': [{
                            'closed': True,
                            'bbox': {'min': [-part.step_f, -int(part.size)/2, -int(part.size)/2],
                                     'max': [part.length + part.step_t + error,
                                             int(part.size)/2, int(part.size)/2]}}]}
                        rows = evaluate_tapped(part, measurement,
                                              steps={'F': part.step_f, 'L': part.length,
                                                     'T': part.step_t}).rows
                        overall = next(r for r in rows if r[1] == '(Y) overall length')
                        nominal = next(r for r in rows if r[1] == 'L nominal geometry')
                        with self.subTest(code=part.code, error=error):
                            self.assertIs(overall[0], error == 0)
                            self.assertIs(nominal[0], True)
                            self.assertIn('p.' + STEP[key]['page'], overall[5])

    def test_step_wall_measurements_reach_their_own_rows(self):
        from unittest.mock import patch
        from sfj_test.check import check_tapped
        part = parse('SFPH20-100-F25-P16-M10-T20-SC0')
        result = [{}, {'faces': []}, {'threads': []},
                  {'items': [{}]}, {'items': [{}]},  # pilot walls
                  {'distance_mm': 17}, {'items': [{'area_mm2': 99}]},  # wrench flats
                  {'items': [{'area_mm2': 88}]},  # opposite wrench flat
                  {'distance_mm': 25}, {'distance_mm': 20}, {'distance_mm': 100},
                  {'items': [{'area_mm2': pi*16*25}]},
                  {'items': [{'area_mm2': pi*15*20}]}]
        with patch('sfj_test.check.run_measure', return_value=result) as measure:
            rows = check_tapped(part, None, None).rows
        self.assertIs(next(r for r in rows if r[1] == 'P left step diameter')[0], True)
        self.assertIs(next(r for r in rows if r[1] == 'P right step diameter')[0], False)
        flat = next(r for r in rows if r[1] == 'SC axial length l1 (flat face area)')
        self.assertEqual(float(flat[3]), 99)
        from math import sqrt
        opposite = next(r for r in rows if r[1] == 'SC negative Z individual axial length l1')
        self.assertAlmostEqual(float(opposite[3]), 88/(2*sqrt(10**2-8.5**2)), places=3)
        commands = measure.call_args.args[1]
        probes = [c['params']['items'][0]['point'] for c in commands[-2:]]
        self.assertEqual(probes, [[-12.5, 8, 0], [110, 8, 0]])

    def test_each_step_diameter_is_required_independently(self):
        for key in STEP:
            part = parse(stepped_code('SF' + key[:2], key))
            for end in ('left', 'right') if part.step_t else ('left',):
                for value in (None, part.step_p + 1):
                    steps = {'P left': part.step_p, 'P right': part.step_p}
                    steps['P ' + end] = value
                    # A correct cylinder elsewhere must never satisfy this end.
                    rows = evaluate_tapped(part, {},
                        faces=[{'cylinder': {'radius': part.step_p/2}}], steps=steps).rows
                    with self.subTest(code=part.code, end=end, value=value):
                        row = next(r for r in rows if r[1] == 'P ' + end + ' step diameter')
                        self.assertIs(row[0], False)

    def test_standard_geometric_tolerances_are_gaps_for_every_size(self):
        for key in STEP:
            for lkc in ('', '-LKC'):
                if lkc and int(key[2:]) - max(int(STEP[key]['p_min']), 6) <= 2:
                    continue
                part = parse(stepped_code('SF' + key[:2], key) + lkc)
                rows = evaluate_tapped(part, {}).rows
                p_limit, = [r for r in rows if r[1] == 'P g6 tolerance']
                self.assertEqual(p_limit[0], 'GAP')
                self.assertEqual(float(p_limit[2]), part.step_p)
                self.assertIn('p.' + STEP[key]['page'], p_limit[5])
                limits = [r for r in rows if r[1] in
                          ('step concentricity tolerance', 'step perpendicularity tolerance')]
                with self.subTest(code=part.code):
                    self.assertEqual(len(limits), 2)
                    self.assertTrue(all(r[0] == 'GAP' for r in limits))
                    self.assertTrue(all('standard type drawing' in r[5] for r in limits))

    def test_each_tapped_wrench_face_length_is_required(self):
        codes = [f'SFJ{key[0]}{key[1:]}-200-M{row["m_options"].split("|")[0]}'
                 + (f'-N{row["m_options"].split("|")[0]}' if key[0] == 'Z' else '') + '-SC5'
                 for key, row in TAP.items() if key[0] in 'CZ']
        codes += [stepped_code('SF' + key[:2], key) for key in STEP]
        for code in codes:
            part = parse(code)
            good = TappedTests().measured(part)
            area = good['flat_area']
            for areas in ((area, area), (area*.8, area*1.2), (area, None), (None, area)):
                rows = evaluate_tapped(part, {}, **dict(good, flat_area=areas[0],
                                                       opposite_flat_area=areas[1])).rows
                lengths = [r for r in rows if 'individual axial length l1' in r[1]]
                with self.subTest(code=code, areas=areas):
                    self.assertEqual(len(lengths), 2)
                    self.assertEqual([r[0] for r in lengths], [a == area for a in areas])

    def test_sc_length_has_an_independent_millimeter_row(self):
        part = parse('SFJC12-100-M5-SC5')
        helper = TappedTests()
        measured = helper.measured(part)
        body = {'bodies': [helper.body(part)]}
        for factor in (1, 1.1):
            rows = evaluate_tapped(part, body, **dict(measured, flat_area=measured['flat_area']*factor)).rows
            row = next(r for r in rows if r[1] == 'SC axial length l1')
            self.assertIs(row[0], factor == 1)
        rows = evaluate_tapped(part, body, **dict(measured, flat_area=None)).rows
        self.assertIs(next(r for r in rows if r[1] == 'SC axial length l1')[0], False)

    def test_recipe_has_a_rule_pair_per_switched_feature(self):
        path = SRC.parent / 'parametric/end-stepped-shaft/end-stepped-shaft.recipe.json'
        commands = json.loads(path.read_text())['commands']
        built = {c['params']['name'] for c in commands if c['command'] in ('solid.cylinder', 'solid.thread', 'solid.box')}
        rules = [r for c in commands if c['command'] == 'config.rule' for r in c['params']['rules']]
        self.assertEqual({r['effect']['feature'] for r in rules}, built - {'StepLeft'})

class DepthAndThreadProbeTests(unittest.TestCase):
    def test_absent_tangent_depth_is_gap(self):
        from sfj_test.check import flat_depth_row
        from runtime.check import Rows
        rows = Rows()
        flat_depth_row(rows, 'FC depth h', .5, None)
        self.assertEqual(rows.rows[0][0], 'GAP')
        rows = Rows()
        flat_depth_row(rows, 'FC depth h', .5, 3)
        self.assertIs(rows.rows[0][0], False)

    def test_thread_points_follow_variable_end_faces(self):
        for name in ('end-tapped-shaft', 'end-stepped-shaft'):
            path = SRC.parent / 'parametric' / name / (name + '.recipe.json')
            for command in json.loads(path.read_text())['commands']:
                if command['command'] != 'solid.thread':
                    continue
                params = command['params']
                left = params['name'].startswith('TapL')
                with self.subTest(design=name, feature=params['name']):
                    self.assertEqual(params['from'][0], (-100 if left else 1700) if name == 'end-stepped-shaft' else (0 if left else 1600))
                    seed = (-100 if left else 1700) if name == 'end-stepped-shaft' else (0 if left else 1600)
                    self.assertEqual(params['faces'][0]['point'][0], seed + (.5 if left else -.5))
                    self.assertTrue(all(isinstance(v, (int, float)) for v in params['faces'][0]['point']))


class FlatAreaDepthTests(unittest.TestCase):
    def test_every_published_depth_and_wrong_cut(self):
        from sfj_test.check import area_depth, segment_area
        from sfj_test.shaft import DEPTHS
        from math import sqrt
        for size, row in DEPTHS.items():
            diameter = float(size)
            radius = diameter/2
            expected = float(row['depth'])
            for length in (5, 17, 30):
                for depth in (expected, min(radius, expected + 1)):
                    area = 2*sqrt(radius**2-(radius-depth)**2)*length
                    with self.subTest(size=size, length=length, depth=depth):
                        self.assertAlmostEqual(area_depth(diameter, length, area), depth)
                # Changing length to hide a wrong depth in face area cannot
                # also preserve removed volume: the two constraints differ.
                wrong = min(radius, expected + 1)
                chord = 2*sqrt(radius**2-(radius-expected)**2)
                wrong_chord = 2*sqrt(radius**2-(radius-wrong)**2)
                disguised_length = length*chord/wrong_chord
                self.assertNotAlmostEqual(segment_area(radius, radius-expected)*length,
                                          segment_area(radius, radius-wrong)*disguised_length)

    def test_absent_or_impossible_area_does_not_invent_depth(self):
        from sfj_test.check import area_depth
        for area in (None, -1, 0, 101):
            self.assertIsNone(area_depth(10, 10, area))

    def test_check_uses_each_flat_plane(self):
        from unittest.mock import patch
        from sfj_test.check import check, area_depth
        from math import sqrt
        part = parse('SFJ20-100-WFC5-A2-E2')
        areas = [2*sqrt(100-(10-depth)**2)*5 for depth in (2, 3)]
        responses = [{}, {'distance_mm': 2}, {'distance_mm': 2}] + [
            {'items': [{'area_mm2': area}]} for area in areas] + [{'faces': [
                {'plane_normal': [0, 0, 1], 'centroid': [4.5, 0, 8]},
                {'plane_normal': [0, 0, 1], 'centroid': [95.5, 0, 7]}]}]
        with patch('sfj_test.check.run_measure', return_value=responses) as run, \
                patch('sfj_test.check.evaluate') as evaluate_mock:
            check(part, None, None)
        args = evaluate_mock.call_args.args
        self.assertAlmostEqual(args[3], 2)
        self.assertAlmostEqual(args[4], 3)
        self.assertEqual(len(run.call_args.args[1]), len(responses))


class PlanarDepthTests(unittest.TestCase):
    def test_depth_does_not_depend_on_area_or_expected_depth(self):
        from sfj_test.check import planar_depth
        from sfj_test.shaft import DEPTHS
        for size, row in DEPTHS.items():
            radius = float(size)/2
            depth = float(row["depth"])
            face = {"plane_normal": [0, 0, 1], "centroid": [5, 0, radius-depth]}
            self.assertAlmostEqual(planar_depth(float(size), 2, 6, [face]), depth)
        for depth in (.5, 2, 3, 7):
            face = {'plane_normal': [0, 0, 1], 'centroid': [5, 0, 10-depth]}
            self.assertEqual(planar_depth(20, 2, 6, [face]), depth)
            self.assertIsNone(planar_depth(20, 10, 6, [face]))
            self.assertIsNone(planar_depth(20, 2, 6, [face, face]))
        self.assertIsNone(planar_depth(20, 2, 6, []))
        self.assertIsNone(planar_depth(20, 2, 6, [
            {'plane_normal': [1, 0, 0], 'centroid': [5, 0, 9.5]}]))

class ExhaustiveCatalogReaderTests(unittest.TestCase):
    def test_all_printed_type_size_length_boundaries(self):
        """Mirror packaged stock/size rows independently of checker data loading."""
        import csv
        from runtime.fieldtemplate import load
        design = SRC.parent / 'parametric/straight-shaft'
        templates = load(design)
        def rows(name):
            with (design / 'tables' / name).open(newline='') as stream:
                return {r['key']: r for r in csv.DictReader(stream)}
        sizes, stock, types = rows('sizes.csv'), rows('stock.csv'), rows('types.csv')
        count = 0
        for typ in types:
            for size, default in sizes.items():
                row = dict(default)
                if typ in ('RSFJ', 'ZSFJ'):
                    if typ + size not in stock:
                        continue
                    row.update(stock[typ + size])
                for length in (map(int, row['fixed_lengths'].split('|')) if typ == 'ZSFJ' else (int(row['l_min']), int(row['l_max']))):
                    code = f'{typ}{size}-{length}'
                    matched = templates.match(code)
                    self.assertIsNotNone(matched)
                    part = parse(code)
                    self.assertEqual((part.part_type, part.size, part.length),
                                     (typ, size, length))
                    count += 1
        self.assertGreater(count, 200)

    def test_printed_limit_float_roundoff(self):
        from runtime.check import within
        self.assertTrue(within(10.05, 10, .05))
        self.assertTrue(within(9.95, 10, .05))
        self.assertFalse(within(10.05001, 10, .05))
