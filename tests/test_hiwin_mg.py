"""Catalog data preservation and rail-length arithmetic for the MG port."""
from runtime.preview_fit import PREVIEW_BYTE_LIMIT
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT/'vendors/hiwin/mg/rail-set'
spec = importlib.util.spec_from_file_location('hiwin_mg_catalogue', GEN/'src/catalogue.py')
mg = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mg
spec.loader.exec_module(mg)

class HiwinMG(unittest.TestCase):
    def test_fieldtemplate_reader_matches_checker(self):
        """Mirror mg-set/generator.rhai using only its generated tables.

        Exhaust the finite printed option product (no sampling): four sizes,
        two block types, four counts, all listed standard lengths, 64 suffixes,
        and both cap settings. Probe length and count boundaries separately.
        Unmatched codes have distinct diagnostics, retained pending source evidence.
        """
        import itertools
        import math
        from runtime import fieldtemplate
        from runtime.table import read_csv
        design = GEN / 'parametric/mg-set'
        templates = fieldtemplate.load(design)
        rails = {r['size']: r for r in read_csv(design / 'tables/rails.csv')}
        blocks = {r['key']: r for r in read_csv(design / 'tables/blocks.csv')}

        def reader(code, caps):
            match = templates.match(code)
            if match is None:
                raise ValueError(fieldtemplate.default_no_match(code, templates.name))
            f = match[1]
            size, key = f['size'], f['size'] + f['block_type']
            length, count = float(f['rail_mm']), f['blocks']
            if not 1 <= count <= 4:
                raise ValueError("supported block count is one to four")
            rail = rails[size]
            if length > float(rail['max_len']):
                raise ValueError(f"MGNR{size} max single length is {int(float(rail['max_len']))} mm")
            pitch, minimum = float(rail['P']), float(rail['Es'])
            if length < 30:
                raise ValueError("p.79 table 2-4-1: the shortest MGN rail is 30 mm")
            holes = math.floor((length - 2 * minimum) / pitch) + 1
            end = (length - (holes - 1) * pitch) / 2
            suffix = (f.get('suffix') or '').upper()
            if suffix not in suffixes and (suffix.startswith('E') or suffix.rstrip('IVX') in suffixes):
                raise ValueError("p.78 special geometry, accessories and multiple rails are not modeled; a single rail has no symbol")
            if suffix not in suffixes:
                raise ValueError("p.78 MGN set model-number grammar: unsupported suffix")
            if suffix.startswith('ZF') and suffix[2:] in ('H', 'HM', 'HHC', 'HNC', 'P', 'PM', 'PHC', 'PNC'):
                raise ValueError("p.81 table 2-4-6: light clearance ZF is offered with normal accuracy C only; "
                                 "order Z0 or Z1 for H and P")
            if count * float(blocks[key]['L']) + (count - 1) * 10 > length:
                raise ValueError("blocks do not fit on rail (10 mm illustration spacing)")
            if caps and size not in ('12', '15'):
                raise ValueError("p.82 table 2-4-9 lists bolt caps for MGN12 and MGN15 only")
            return (f"MGN{key}{count}R{f['rail_mm']}{suffix}", key,
                    length, count, holes, end, caps)

        suffixes = {''.join(parts) for parts in itertools.product(
            ('', 'ZF', 'Z0', 'Z1'), ('', 'C', 'H', 'P'), ('', 'M', 'HC', 'NC'))}
        samples = set()
        for line in (GEN / 'codes.txt').read_text().splitlines():
            text = line.partition('#')[0].strip()
            if text and 'MGW' not in text:      # the MGW design has its own reader and tests (test_hiwin_mgw.py)
                words = text.lstrip('!').split()
                samples.add((words[0], 'caps' in words[1:]))
        # Table 2-4-15 prints max standard lengths, not a discrete length list.
        # Enumerate those lengths plus each hole, fit and maximum boundary.
        for key, block in blocks.items():
            rail = rails[block['size']]
            for count in range(0, 6):
                fit = count * float(block['L']) + (count - 1) * 10
                lengths = {1, 29, 30, int(2 * float(rail['Es'])) - 1,
                           int(2 * float(rail['Es'])), int(float(rail['max_std'])),
                           int(float(rail['max_len'])), int(float(rail['max_len'])) + 1,
                           math.ceil(fit) - 1, math.ceil(fit)}
                for length, suffix, caps in itertools.product(sorted(lengths), sorted(suffixes), (False, True)):
                    if length > 0:
                        samples.add((f"MGN{key}{count}R{length}{suffix}", caps))
        for code, caps in sorted(samples):
            for spelling in (code, code.lower()):
                with self.subTest(code=spelling, caps=caps):
                    # No template match means Rhai is never called. Catalog rows
                    # do not choose between the host and checker syntax messages.
                    if templates.match(spelling) is None:
                        with self.assertRaises(ValueError) as routed:
                            reader(spelling, caps)
                        with self.assertRaises(ValueError) as checked:
                            mg.parse(spelling, caps=caps)
                        self.assertEqual(str(routed.exception),
                            fieldtemplate.default_no_match(spelling, templates.name))
                        self.assertEqual(str(checked.exception),
                            "p.78 special geometry, accessories and multiple rails are not modeled; a single rail has no symbol")
                        continue
                    try:
                        actual = reader(spelling, caps)
                    except ValueError as routed:
                        with self.assertRaises(ValueError) as checked:
                            mg.parse(spelling, caps=caps)
                        self.assertEqual(str(routed), str(checked.exception))
                    else:
                        part = mg.parse(spelling, caps=caps)
                        self.assertEqual(actual, (part.code, part.size + part.block_type,
                            part.rail_length, part.n_blocks, part.holes,
                            part.end_distance, part.caps))

    def test_reader_numeric_captures_for_all_sample_codes(self):
        from runtime.fieldtemplate import load
        templates = load(GEN/'parametric/mg-set')
        for line in (GEN/'codes.txt').read_text().splitlines():
            code = line.split('#')[0].strip()
            if not code or code.startswith('!') or 'MGW' in code:
                continue
            code = code.split()[0]
            with self.subTest(code=code):
                _, fields = templates.match(code)
                part = mg.parse(code)
                self.assertIsInstance(fields['rail_mm'], int)
                self.assertIsInstance(fields['blocks'], int)
                self.assertEqual(fields['rail_mm'], part.rail_length)
                self.assertEqual(fields['blocks'], part.n_blocks)
                self.assertNotIn('length', fields)
        reader = (GEN/'parametric/mg-set/generator.rhai').read_text()
        self.assertIn('fields.rail_mm.to_float()', reader)
        self.assertNotIn('fields.length', reader)

    def test_reader_ignores_suffix_case_and_keeps_it_in_the_part_number(self):
        reader = (GEN/'parametric/mg-set/generator.rhai').read_text()
        self.assertIn('suffix = suffix.to_upper(); ordered = suffix;', reader)
        self.assertIn('fields.rail_mm.to_string()+ordered', reader)

    def test_registry_examples_are_accepted_codes(self):
        import tomllib
        from runtime.fieldtemplate import load
        templates = load(GEN/'parametric/mg-set')
        match = tomllib.loads((GEN/'generator.toml').read_text())['declares']['matches'][0]
        for code in match['examples']:
            with self.subTest(code=code):
                mg.parse(code)
                self.assertIsNotNone(templates.match(code))

    def test_reader_preserves_numeric_table_values(self):
        # Match the established HFS conversion: never stringify host numbers.
        reader = (GEN/"parametric/mg-set/generator.rhai").read_text()
        self.assertNotIn("parse_float(value.to_string())", reader)
        self.assertIn('if type_of(value) == "string" { return parse_float(value); }', reader)
        self.assertIn("value.to_float()", reader)

    def test_length_equation_for_every_size(self):
        for size, rail in mg.RAILS.items():
            for length in range(int(2*rail['Es']), int(rail['max_len'])+1):
                n, end = mg.holes_for(length, rail['P'], rail['Es'])
                self.assertGreaterEqual(n, 1)
                self.assertGreaterEqual(end, rail['Es'])
                self.assertAlmostEqual(length, (n-1)*rail['P']+2*end)

    def test_offered_clearance_length_and_numerals(self):
        reader = (GEN/'parametric/mg-set/generator.rhai').read_text()
        for code, reason in (('MGN9C1R195ZFH', 'p.81 table 2-4-6'), ('MGN12H2R300ZFPM', 'p.81 table 2-4-6'),
                             ('MGN7C1R29Z0C', 'p.79 table 2-4-1'), ('MGN12H2R300Z0CV', 'multiple rails are not modeled'),
                             ('MGN12H2R300Z0CX', 'multiple rails are not modeled')):
            with self.subTest(code=code), self.assertRaises(ValueError) as raised:
                mg.parse(code)
            self.assertIn(reason, str(raised.exception))
            self.assertIn(str(raised.exception), reader)
        self.assertEqual(mg.parse('MGN9C1R195ZFC').preload, 'ZF')
        self.assertEqual(mg.parse('MGN7C1R30Z0C').rail_length, 30)

    def test_caps_sample_options_and_size_refusal(self):
        for size in ('12', '15'):
            self.assertTrue(mg.parse('MGN'+size+'H1R200Z0C', caps=True).caps)
        with self.assertRaisesRegex(ValueError, 'p.82'):
            mg.parse('MGN7C1R100', caps=True)

    def test_declared_omissions_are_gaps_when_build_is_measured(self):
        import importlib
        import types
        from unittest.mock import patch
        from runtime.check import GAP
        package = types.ModuleType('hiwin_gap_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_gap_test':package}):
            checker = importlib.import_module('hiwin_gap_test.check')
            part = mg.parse('MGN12H1R300', caps=True)
            bodies = [dict(name=name, volume_mm3=100) for name in ('Rail', 'Block 1')]
            result = [dict(bodies=bodies)]+[dict(faces=[]) for _ in range(4)]
            with patch.object(checker, 'run_measure', return_value=result), \
                 patch.object(checker, 'insert_with_caps'):
                rows = checker.check(part, None, None).rows
            declared = [r for r in rows if r[-1].startswith('DECLARED GAP:')]
            self.assertTrue(declared)
            self.assertTrue(all(r[0] == GAP for r in declared))
            self.assertTrue(any(r[0] is False for r in rows))

    def test_rail_diameters_measure_wrong_geometry_for_every_size(self):
        import importlib
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_diameter_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_diameter_test': package}):
            checker = importlib.import_module('hiwin_diameter_test.check')
            for size in mg.RAILS:
                part = mg.parse('MGN'+size+'C1R100')
                for error in (0, .2):
                    groups = {round((part.rail[k]+error)/2, 3): [
                        ([part.end_distance+j*part.rail['P'], 0, 0], [0, 0, 1])
                        for j in range(part.holes)] for k in ('d', 'D')}
                    result = [dict(bodies=[])] + [dict(faces=[]) for _ in range(4)]
                    with patch.object(checker, 'run_measure', return_value=result), \
                         patch.object(checker, 'cyl_groups', return_value=groups):
                        rows = checker.check(part, None, None).rows
                    measured = [r for r in rows if r[1] in
                                ('rail d diameter', 'rail D diameter')]
                    self.assertEqual(len(measured), 2)
                    self.assertTrue(all(r[0] == (error == 0) for r in measured))

    def test_end_region_dimensions_fail_independently(self):
        import importlib
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_end_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_end_test': package}):
            checker = importlib.import_module('hiwin_end_test.check')
            for size in mg.RAILS:
                for kind in ('C', 'H'):
                    part = mg.parse('MGN'+size+kind+'1R100')
                    b = part.block
                    for error in (0, .2):
                        bodies = []
                        for name, low, high, width in [
                            ('Block 1', -b['L1']/2, b['L1']/2, b['W']),
                            ('End region 1 start', -b['L']/2, -b['L1']/2, b['W']-error),
                            ('End region 1 end', b['L1']/2, b['L']/2, b['W'])]:
                            bodies.append(dict(name=name, bbox=dict(
                                min=[50+low, -width/2, b['H1']],
                                max=[50+high, width/2, b['H']])))
                        result = [dict(bodies=bodies)]+[dict(faces=[]) for _ in range(4)]
                        with patch.object(checker, 'run_measure', return_value=result):
                            rows = checker.check(part, None, None).rows
                        measured = [r for r in rows if r[1] == 'Block 1 end start W']
                        self.assertEqual(len(measured), 1)
                        self.assertEqual(measured[0][0], error == 0)

    def test_original_refusals(self):
        for code in ('MGN12H2R3000', 'MGN7C1R700'):
            with self.assertRaisesRegex(ValueError, 'max single length'):
                mg.parse(code)

    def test_printed_spec_coverage_for_every_block_variant(self):
        # Missing geometry must retain independent, cited requirements rather
        # than silently dropping dimensions from the report. Mass omissions
        # remain GAPs, even when no diagnostic volume is available.
        from runtime.check import GAP
        for size, kind in mg.BLOCKS:
            part, rows = self.check_with('MGN'+size+kind+'1R200', [])
            block, rail = part.block, part.rail
            look = mg.LOOK[(size, kind)]
            expected = {
                'Rail length': 200, 'Rail WR': rail['WR'], 'Rail HR': rail['HR'],
                'rail d diameter': rail['d'], 'rail D diameter': rail['D'],
                'rail d E start': part.end_distance,
                'rail d E end': part.end_distance,
                'rail d P 0': rail['P'],
                'Block 1 L': block['L'], 'Block 1 L1': block['L1'],
                'Block 1 W': block['W'], 'Block 1 H': block['H'],
                'Block 1 H1': block['H1'], 'Block 1 N': block['N'],
                'Block 1 B': block['B'], 'Block 1 C': block['C'],
                'Block 1 B1 left': block['B1'],
                'Block 1 B1 right': block['B1'],
                'Block 1 L Max': look['Lmax'],
            }
            for j in range(part.holes):
                expected['rail h '+str(j)] = rail['h']
            for j in range(4):
                expected['Block 1 M nominal '+str(j)] = float(block['M'][1:])
                expected['Block 1 M depth '+str(j)] = block['M_depth']
            for j in range(2):
                expected['Block 1 Gn nominal '+str(j)] = look['Gn']
                expected['Block 1 H2 '+str(j)] = look['H2']
            if look['G'] is not None:
                expected['Block 1 G'] = look['G']
            for name, value in expected.items():
                with self.subTest(size=size, kind=kind, dimension=name):
                    row = rows[name]
                    self.assertIs(row[0], False)
                    self.assertAlmostEqual(float(row[2]), value, places=3)
                    self.assertRegex(row[5], r'S4 p\.(85|88)')
            for name, value in [
                ('Block 1 mass kg (volume mm3 shown)', look['block_kg']),
                ('rail mass kg/m (volume mm3 shown)', rail['rail_kgm'])
            ]:
                with self.subTest(size=size, kind=kind, mass=name):
                    row = rows[name]
                    self.assertEqual(row[0], GAP)
                    self.assertAlmostEqual(float(row[2]), value)
                    self.assertIn('S4 p.88', row[5])

    def test_no_unjustified_special_geometry(self):
        for code in ('MGN12HE2R300Z0C', 'MGN12H2R300EZ0C', 'MGN12H2R300Z0C+EL'):
            with self.assertRaisesRegex(ValueError, 'p.78'):
                mg.parse(code)

    def test_accessory_separator_requires_a_supported_option(self):
        # An empty options capture must not silently discard the separator.
        # The recipe reader already rejects every accessory suffix (p.78).
        for suffix in ('+', '+ ', '+SS', '+U', '+EL', '+RC', '+-O'):
            with self.subTest(suffix=suffix):
                with self.assertRaisesRegex(ValueError, 'p.78'):
                    mg.parse('MGN12H2R300Z0C'+suffix)
        self.assertIsNone(mg.parse('MGN12H2R300Z0C').options)

    def test_invalid_suffix_names_the_model_number_rule(self):
        for suffix in ('Z2', 'Q', 'MM', 'L', 'NONE'):
            with self.subTest(suffix=suffix):
                with self.assertRaisesRegex(ValueError, 'p.78.*model-number grammar'):
                    mg.parse('MGN12H2R300'+suffix)

    def test_reader_absent_suffix_is_not_a_literal_ordering_symbol(self):
        reader = (GEN/'parametric/mg-set/generator.rhai').read_text()
        # Missing optional fields are unit values. A textual sentinel would
        # also admit that sentinel as an undocumented p.78 ordering suffix.
        self.assertIn('if suffix == () { return true; }', reader)
        self.assertNotIn('"NONE"', reader)

    def test_recipe_rounds_fit(self):
        # No rounds are presently modeled: verify that this stays explicit.
        import json
        recipe = json.loads((GEN/'parametric/mg-set/mg-set.recipe.json').read_text())
        self.assertFalse(any(c['command'] in ('sketch.fillet', 'solid.fillet') for c in recipe['commands']))

    def test_standard_suffix_combinations(self):
        for preload in ('', 'ZF', 'Z0', 'Z1'):
            for precision in ('', 'C', 'H', 'P'):
                for material in ('', 'M', 'HC', 'NC'):
                    if preload == 'ZF' and precision in ('H', 'P'):
                        with self.assertRaisesRegex(ValueError, 'p.81 table 2-4-6'):
                            mg.parse('MGN12H2R300'+preload+precision+material)
                        continue
                    part = mg.parse('MGN12H2R300'+preload+precision+material)
                    self.assertEqual(part.rails_per_axis, 1)

    def test_rail_count_symbols_are_refused(self):
        # p.78 note 1: a single rail has no symbol, so even a lone I is not a code.
        for symbol in ('I', 'II', 'III', 'IIII', 'V', 'X'):
            with self.subTest(symbol=symbol):
                with self.assertRaisesRegex(ValueError, 'p.78.*single rail has no symbol'):
                    mg.parse('MGN12H2R300Z0C'+symbol)
        reader = (GEN/'parametric/mg-set/generator.rhai').read_text()
        self.assertNotIn('candidate + "I"', reader)

    def test_blocks_must_fit(self):
        with self.assertRaisesRegex(ValueError, 'fit'):
            mg.parse('MGN12H4R100')

    def test_proof_definitions_without_pdf_dependency(self):
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_proof_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_proof_test':package, 'pypdf':None}):
            import importlib
            proof = importlib.import_module('hiwin_proof_test.proof')
            for size in ('7','9','12','15'):
                drawing = proof.drawing('MGN'+size+'C1R100')
                self.assertEqual(drawing['plane'], 'x')
                # Catalog PDF page = printed + 3; the proof API indexes from zero.
                self.assertEqual(drawing['page'], 88 + 3 - 1)
                self.assertEqual(drawing['stroke_pt'], .46)
                # tools/proof cuts the rail body only, so the plane is its
                # end face and the drawing is placed on the rail section.
                self.assertEqual(drawing['at'], 0)
                rail = mg.RAILS[size]
                self.assertEqual(drawing['size_mm'], (rail['WR'], rail['HR']))
                self.assertEqual(drawing['origin_mm'], (0, rail['HR']/2))
                props = dict(bbox=[-rail['WR']/2, rail['WR']/2, 0, rail['HR']])
                rows = proof.dimensions('MGN'+size+'C1R100', props, {})
                self.assertEqual([(r['item'], r['printed'], r['ours']) for r in rows],
                                 [(k, rail[k], rail[k]) for k in ('WR', 'HR')])
                left, top, right, bottom = drawing['clip']
                x0, y0, x1, y1 = drawing['rail']
                self.assertTrue(left < x0 < x1 < right and top < y0 < y1 < bottom)
            inside = dict(items=[('l', (141, 346), (160, 360))])
            crossing = dict(items=[('l', (127, 356), (141, 356))])
            self.assertEqual(proof.rail_paths([inside, crossing],
                                              proof.DRAWINGS['7']['rail']), [inside])

    def test_proof_mass_gaps_identify_each_published_value(self):
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_mass_proof_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_mass_proof_test': package, 'pypdf': None}):
            import importlib
            proof = importlib.import_module('hiwin_mass_proof_test.proof')
            for size, kind in mg.BLOCKS:
                code = 'MGN'+size+kind+'1R200'
                with self.subTest(code=code):
                    notes = proof.notes(code, {}, {})
                    mass = next(n for n in notes if 'kg/m' in n)
                    self.assertTrue(mass.startswith('GAP:'))
                    self.assertIn('p.88 table 2-4-19 (1)', mass)
                    self.assertIn(f"{mg.LOOK[(size, kind)]['block_kg']:g} kg per MGN{size}{kind}", mass)
                    self.assertIn(f"{mg.RAILS[size]['rail_kgm']:g} kg/m", mass)
                    self.assertIn('no mass comparison is made', mass)
                    self.assertEqual(proof.independent(code, {}, {}), [])

    def test_overlay_excludes_details_but_keeps_envelope(self):
        import types
        import importlib
        from unittest.mock import patch
        package = types.ModuleType('hiwin_mask_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_mask_test': package, 'pypdf': None}):
            proof = importlib.import_module('hiwin_mask_test.proof')
            envelope = [['l', [(-5, 0), (5, 0)]],
                        ['l', [(5, 0), (5, 8)]]]
            self.assertEqual(proof.detail_exclusions(envelope, (10, 8), (0, 4), .1), [])
            groove = ['c', [(5, 3), (3, 3), (3, 5), (5, 5)]]
            circles = proof.detail_exclusions(envelope + [groove], (10, 8), (0, 4), .1)
            self.assertEqual(len(circles), 1)
            x, y, radius = circles[0]
            for px, py in groove[1]:
                self.assertLessEqual(((px-x)**2+(py-y)**2)**.5, radius)
            self.assertLess(radius, 2)

    def test_proof_scale_notes_require_measured_drawing(self):
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_scale_proof_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_scale_proof_test': package, 'pypdf': None}):
            import importlib
            proof = importlib.import_module('hiwin_scale_proof_test.proof')
            for size, rail in mg.RAILS.items():
                code = 'MGN'+size+'C1R200'
                for incomplete in ({}, {'scale_x_vs_y': .946}, {'stroke_mm': .2}):
                    note = proof.notes(code, {}, incomplete)[0]
                    self.assertTrue(note.startswith('GAP:'))
                    self.assertNotIn('1.000', note)
                note = proof.notes(code, {}, {'scale_x_vs_y': .946, 'stroke_mm': .2})[0]
                self.assertIn(f"WR = {rail['WR']:g} mm", note)
                self.assertIn(f"HR = {rail['HR']:g} mm", note)
                self.assertIn('x/y scale ratio 0.946', note)
                self.assertIn('half-stroke uncertainty 0.1000 mm', note)

    def test_standard_rail_lengths_give_the_printed_hole_count(self):
        # p.85 Table 2-4-15, "Standard Length L (n)" columns.
        printed = {
            '7': '40:3 55:4 70:5 85:6 100:7 130:9 595:40',
            '9': '55:3 75:4 95:5 115:6 135:7 155:8 175:9 195:10 275:14 375:19 1195:60',
            '12': '70:3 95:4 120:5 145:6 170:7 195:8 220:9 245:10 270:11 320:13 '
                  '370:15 470:19 570:23 695:28 1995:80',
            '15': '70:2 110:3 150:4 190:5 230:6 270:7 310:8 350:9 390:10 430:11 '
                  '470:12 550:14 670:17 870:22 1990:50'}
        for size, column in printed.items():
            rail = mg.RAILS[size]
            for item in column.split():
                length, holes = map(int, item.split(':'))
                with self.subTest(size=size, length=length):
                    self.assertEqual(mg.holes_for(length, rail['P'], rail['Es']),
                                     (holes, rail['Es']))

    def test_missing_measurements_cannot_pass(self):
        import types
        import importlib
        from unittest.mock import patch
        package = types.ModuleType('hiwin_check_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_check_test':package}):
            checker = importlib.import_module('hiwin_check_test.check')
            part = mg.parse('MGN12H2R300')
            result = [{'bodies':[]}]+[{'faces':[]} for _ in range(7)]
            with patch.object(checker, 'run_measure', return_value=result):
                rows = checker.check(part,None,None)
            # The row API serialises all missing geometry as failed or GAP.
            self.assertTrue(rows.rows)
            self.assertFalse(any(r[0] is True for r in rows.rows if 'mass' in r[1]))

    def test_depths_use_measured_floors(self):
        import types
        import importlib
        from unittest.mock import patch
        package = types.ModuleType('hiwin_depth_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_depth_test':package}):
            checker = importlib.import_module('hiwin_depth_test.check')
            faces = [dict(plane_normal=[0,0,1],centroid=[4,0,z]) for z in (8,4.5)]
            self.assertEqual(checker.floor_depth(faces,8,[(4,0),(9,0)]),[3.5,None])
            # A wrong floor must return its actual depth, not the table depth.
            faces[1]['centroid'][2] = 5
            self.assertEqual(checker.floor_depth(faces,8,[(4,0)]),[3])

    def test_lubrication_features_for_every_block_and_row(self):
        import json
        commands = json.loads((GEN/'parametric/mg-set/mg-set.recipe.json').read_text())['commands']
        features = [c for c in commands if c['command']=='solid.cylinder' and c['params']['name'].startswith('Lube')]
        self.assertEqual(len(features),8)
        for command in commands:
            if command['command']=='config.row':
                key = command['params']['name']
                look = mg.LOOK[(key[:-1],key[-1])]
                values = command['params']['values']
                self.assertEqual(float(values['param:lube_drop']),look['H2'])
                self.assertEqual(float(values['param:lube_d']),3 if key[:-1]=='15' else look['Gn'])

    def test_central_lengths_and_end_region_suppression(self):
        import json
        commands = json.loads((GEN/'parametric/mg-set/mg-set.recipe.json').read_text())['commands']
        regions = [c['params'] for c in commands if c['command']=='solid.box'
                   and c['params']['name'].startswith('EndRegion')]
        self.assertEqual(len(regions), 8)
        rules = next(c['params']['rules'] for c in commands if c['command']=='config.rule')
        for region in regions:
            effects = [r['effect'] for r in rules if r['effect']['feature']==region['name']]
            self.assertEqual({e['value'] for e in effects}, {False,True})
        for c in commands:
            if c['command']=='config.row':
                key=c['params']['name']
                block=mg.BLOCKS[(key[:-1],key[-1])]
                self.assertEqual(float(c['params']['values']['param:central_length']),block['L1'])
                self.assertGreater((block['L']-block['L1'])/2, 0)

    def test_l1_is_measured_not_echoed_from_configuration(self):
        import importlib
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_l1_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_l1_test':package}):
            checker = importlib.import_module('hiwin_l1_test.check')
            part = mg.parse('MGN12H1R300')
            for length in (part.block['L1'], part.block['L1']+1):
                body = dict(name='Block 1', volume_mm3=100,
                            bbox={'min':[100,-13.5,3], 'max':[100+length,13.5,13]})
                result = [dict(bodies=[body])]+[dict(faces=[]) for _ in range(4)]
                with patch.object(checker, 'run_measure', return_value=result):
                    rows = checker.check(part,None,None).rows
                row = next(r for r in rows if r[1]=='Block 1 L1')
                self.assertEqual(row[0], length==part.block['L1'])

    def test_rail_end_distances_use_measured_bounds(self):
        import importlib
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_rail_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_rail_test':package}):
            checker = importlib.import_module('hiwin_rail_test.check')
            for size in mg.RAILS:
                part = mg.parse('MGN'+size+'C1R100')
                groups = {round(part.rail[k]/2,3): [
                    ([part.end_distance+i*part.rail['P'],0,0],[0,0,1])
                    for i in range(part.holes)] for k in ('d','D')}
                for offset in (0, 1):
                    body = dict(name='Rail', bbox={'min':[offset,0,0],
                                'max':[100+offset,part.rail['WR'],part.rail['HR']]})
                    result = [dict(bodies=[body])]+[dict(faces=[]) for _ in range(4)]
                    with patch.object(checker, 'run_measure', return_value=result), \
                         patch.object(checker, 'cyl_groups', return_value=groups):
                        rows = checker.check(part,None,None).rows
                    ends = [r for r in rows if ' E ' in r[1]]
                    self.assertEqual(len(ends),4)
                    self.assertTrue(all(r[0] == (offset == 0) for r in ends))
                    pitches = [r for r in rows if ' P ' in r[1]]
                    self.assertTrue(pitches)
                    self.assertTrue(all(r[0] is True for r in pitches))

    def test_mounting_pattern_margins_for_every_configuration(self):
        import importlib
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_mount_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_mount_test': package}):
            checker = importlib.import_module('hiwin_mount_test.check')
            for size, block_type in mg.BLOCKS:
                part = mg.parse('MGN'+size+block_type+'1R200')
                b = part.block
                body = dict(name='Block 1', bbox={
                    'min': [100-b['L1']/2, -b['W']/2, b['H1']],
                    'max': [100+b['L1']/2, b['W']/2, b['H']]})
                result = [dict(bodies=[body])]+[dict(faces=[]) for _ in range(4)]
                for dx, dy in ((0, 0), (1, 0), (0, 1)):
                    with self.subTest(size=size, block=block_type, dx=dx, dy=dy):
                        holes = [dict(origin=[100+sx*b['C']/2+dx,
                                              sy*b['B']/2+dy, b['H']],
                                      axis=[0,0,1], radius=float(b['M'][1:])/2)
                                 for sx in (-1,1) for sy in (-1,1)]
                        with patch.object(checker, 'run_measure', return_value=result), \
                             patch.object(checker, 'hole_cylinders', side_effect=[[], holes, [], []]):
                            rows = checker.check(part, None, None).rows
                        for label, expected in [(' C margin ', dx==0), (' B1 ', dy==0)]:
                            margins = [r for r in rows if label in r[1]]
                            self.assertEqual(len(margins), 2)
                            self.assertTrue(all(r[0] == expected for r in margins))
                        pitches = [r for r in rows if r[1] in ('Block 1 B','Block 1 C')]
                        self.assertTrue(all(r[0] is True for r in pitches))

    def test_rail_bores_must_be_on_transverse_center(self):
        import importlib
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_center_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_center_test':package}):
            checker = importlib.import_module('hiwin_center_test.check')
            for size in mg.RAILS:
                part = mg.parse('MGN'+size+'C1R100')
                for offset in (0,1):
                    groups = {round(part.rail[k]/2,3):[
                        ([part.end_distance+i*part.rail['P'],offset,0],[0,0,1])
                        for i in range(part.holes)] for k in ('d','D')}
                    result = [dict(bodies=[])]+[dict(faces=[]) for _ in range(4)]
                    with patch.object(checker,'run_measure',return_value=result), \
                         patch.object(checker,'cyl_groups',return_value=groups):
                        rows = checker.check(part,None,None).rows
                    centers = [r for r in rows if r[1].startswith('rail ')
                               and ' transverse center ' in r[1]]
                    self.assertEqual(len(centers),2*part.holes)
                    self.assertTrue(all(r[0] == (offset==0) for r in centers))

    def test_missing_mounting_corners_cannot_pass_spacing_alone(self):
        import importlib
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_corner_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_corner_test': package}):
            checker = importlib.import_module('hiwin_corner_test.check')
            for size, block_type in mg.BLOCKS:
                part = mg.parse('MGN'+size+block_type+'1R200')
                b = part.block
                body = dict(name='Block 1', bbox={
                    'min':[100-b['L1']/2,-b['W']/2,b['H1']],
                    'max':[100+b['L1']/2,b['W']/2,b['H']]})
                result = [dict(bodies=[body])]+[dict(faces=[]) for _ in range(4)]
                for malformed in (False, True):
                    corners = [(-1,-1),(-1,1),(1,-1),(1,1)]
                    if malformed:
                        corners = [(-1,-1),(-1,-1),(1,1),(1,1)]
                    holes = [dict(origin=[100+sx*b['C']/2,sy*b['B']/2,b['H']],
                                  axis=[0,0,1],radius=float(b['M'][1:])/2)
                             for sx,sy in corners]
                    with patch.object(checker,'run_measure',return_value=result), \
                         patch.object(checker,'hole_cylinders',side_effect=[[],holes,[],[]]):
                        rows = checker.check(part,None,None).rows
                    dimensions = [r for r in rows if r[1] in ('Block 1 B','Block 1 C')]
                    self.assertTrue(all(r[0] is True for r in dimensions))
                    corners = [r for r in rows if ' mounting corner ' in r[1]]
                    self.assertEqual(len(corners),4)
                    self.assertTrue(all(r[0] == (not malformed) for r in corners))

    def test_opposite_lubrication_bores_remain_separate(self):
        import importlib
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_lube_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_lube_test':package}):
            checker = importlib.import_module('hiwin_lube_test.check')
            for size in mg.RAILS:
                part = mg.parse('MGN'+size+'C1R100')
                look = mg.LOOK[(size,'C')]
                diameter = 3 if size == '15' else look['Gn']
                face = dict(cylinder=dict(radius=diameter/2, axis=[1,0,0],
                            origin=[0,0,part.block['H']-look['H2']]))
                for missing in (False, True):
                    body = dict(name='Block 1', bbox=dict(
                        min=[0, -part.block['W']/2, part.block['H1']],
                        max=[part.block['L1'], part.block['W']/2, part.block['H']]))
                    result = [dict(bodies=[body]),dict(faces=[]),dict(faces=[]),
                              dict(faces=[face,face]),dict(faces=[] if missing else [face])]
                    with patch.object(checker,'run_measure',return_value=result):
                        rows = checker.check(part,None,None).rows
                    count = next(r for r in rows if r[1]=='Block 1 lubrication axis count')
                    self.assertEqual(count[0], not missing)
                    dimensions = [r for r in rows if ' Gn nominal ' in r[1] or ' H2 ' in r[1]]
                    self.assertEqual(len(dimensions), 4)
                    self.assertEqual(sum(r[0] is True for r in dimensions),
                                     2 if missing else 4)
                    self.assertEqual(sum(r[0] is False for r in dimensions),
                                     2 if missing else 0)

    def test_two_bores_on_one_end_cannot_replace_the_opposite_bore(self):
        import importlib
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_lube_ends_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_lube_ends_test': package}):
            checker = importlib.import_module('hiwin_lube_ends_test.check')
            for size, kind in mg.BLOCKS:
                part = mg.parse('MGN'+size+kind+'1R200')
                radius = mg.LOOK[(size, kind)]['Gn']/2
                bores = [dict(radius=radius, axis=[1,0,0], origin=[0,y,0])
                         for y in (0, .2)]
                result = [dict(bodies=[])] + [dict(faces=[]) for _ in range(4)]
                for distribution in ((bores[:1], bores[1:]), (bores, []), ([], bores)):
                    with self.subTest(size=size, kind=kind, counts=list(map(len, distribution))):
                        with patch.object(checker, 'run_measure', return_value=result), \
                             patch.object(checker, 'hole_cylinders',
                                          side_effect=[[], [], *distribution]):
                            rows = checker.check(part, None, None).rows
                        total = next(r for r in rows if r[1]=='Block 1 lubrication axis count')
                        self.assertIs(total[0], True)
                        ends = [r for r in rows if r[1] in (
                            'Block 1 lubrication start axis count',
                            'Block 1 lubrication end axis count')]
                        self.assertEqual(len(ends), 2)
                        self.assertTrue(all(r[0] == (len(distribution[0]) == 1) for r in ends))

    def test_lubrication_bores_must_follow_end_view_centerline(self):
        import importlib
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_lube_center_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_lube_center_test': package}):
            checker = importlib.import_module('hiwin_lube_center_test.check')
            for size in mg.RAILS:
                part = mg.parse('MGN'+size+'C1R100')
                for offset in (0, .2):
                    face = dict(cylinder=dict(radius=mg.LOOK[(size, 'C')]['Gn']/2,
                                axis=[1,0,0], origin=[0,offset,0]))
                    result = [dict(bodies=[]), dict(faces=[]), dict(faces=[]),
                              dict(faces=[face]), dict(faces=[face])]
                    with patch.object(checker, 'run_measure', return_value=result):
                        rows = checker.check(part, None, None).rows
                    centers = [row for row in rows if ' lubrication transverse center ' in row[1]]
                    self.assertEqual(len(centers), 2)
                    self.assertTrue(all(row[0] == (offset == 0) for row in centers))

    def check_with(self, code, bodies, **opts):
        import importlib
        import types
        from unittest.mock import patch
        package = types.ModuleType('hiwin_body_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_body_test': package}):
            checker = importlib.import_module('hiwin_body_test.check')
            part = mg.parse(code, **opts)
            result = [dict(bodies=bodies)]+[dict(faces=[]) for _ in range(4)]
            with patch.object(checker, 'run_measure', return_value=result), \
                 patch.object(checker, 'insert_with_caps') as insert:
                rows = checker.check(part, None, None).rows
            self.assertEqual(insert.called, part.caps)
        return part, {row[1]: row for row in rows}

    def test_l_max_and_g_are_measured_for_every_block(self):
        def body(name, x0, x1):
            return dict(name=name, bbox=dict(min=[x0, -1, 0], max=[x1, 1, 1]))
        for size, block_type in mg.BLOCKS:
            code = 'MGN'+size+block_type+'1R200'
            L, L1 = mg.BLOCKS[(size, block_type)]['L'], mg.BLOCKS[(size, block_type)]['L1']
            look = mg.LOOK[(size, block_type)]
            for error in (0, .2):
                lip = (look['Lmax']-L)/2 + error
                bodies = [body('Block 1', -L1/2, L1/2),
                          body('End region 1 start', -L/2, -L1/2),
                          body('End region 1 end', L1/2, L/2),
                          body('Seal lip 1 start', -L/2-lip, -L/2),
                          body('Seal lip 1 end', L/2, L/2+(look['Lmax']-L)/2)]
                if look['G'] is not None:
                    bodies.append(body('Grease nipple 1', -L/2-look['G']-error, -L/2))
                _, rows = self.check_with(code, bodies)
                with self.subTest(code=code, error=error):
                    self.assertEqual(rows['Block 1 L Max'][0], error == 0)
                    self.assertEqual('Block 1 G' in rows, size == '15')
                    if size == '15':
                        self.assertEqual(rows['Block 1 G'][0], error == 0)

    def test_nipple_tip_projection_cannot_hide_a_detached_end(self):
        def body(name, x0, x1):
            return dict(name=name, bbox=dict(min=[x0, -1, 0], max=[x1, 1, 1]))
        for kind in ('C', 'H'):
            block = mg.BLOCKS[('15', kind)]
            length, central = block['L'], block['L1']
            projection = mg.LOOK[('15', kind)]['G']
            base = [body('Block 1', -central/2, central/2),
                    body('End region 1 start', -length/2, -central/2),
                    body('End region 1 end', central/2, length/2)]
            for error in (0, -.2, .2):
                bodies = base + [body('Grease nipple 1', -length/2-projection,
                                      -length/2+error)]
                _, rows = self.check_with('MGN15'+kind+'1R200', bodies)
                with self.subTest(kind=kind, error=error):
                    self.assertTrue(rows['Block 1 G'][0])
                    self.assertEqual(rows['Block 1 nipple join'][0], error == 0)
            _, rows = self.check_with('MGN15'+kind+'1R200', base)
            self.assertIs(rows['Block 1 nipple join'][0], False)

    def test_seal_lips_cannot_translate_with_correct_total_span(self):
        def body(name, x0, x1):
            return dict(name=name, bbox=dict(min=[x0, -1, 0], max=[x1, 1, 1]))
        for (size, kind), block in mg.BLOCKS.items():
            length, central = block['L'], block['L1']
            lip = (mg.LOOK[(size, kind)]['Lmax']-length)/2
            for shift in (0, .1, -.1):
                bodies = [body('Block 1', -central/2, central/2),
                          body('End region 1 start', -length/2, -central/2),
                          body('End region 1 end', central/2, length/2),
                          body('Seal lip 1 start', -length/2-lip+shift, -length/2+shift),
                          body('Seal lip 1 end', length/2+shift, length/2+lip+shift)]
                _, rows = self.check_with('MGN'+size+kind+'1R200', bodies)
                with self.subTest(size=size, kind=kind, shift=shift):
                    self.assertTrue(rows['Block 1 L Max'][0])
                    for side in ('start', 'end'):
                        self.assertTrue(rows['Block 1 seal lip '+side+' length'][0])
                        self.assertEqual(rows['Block 1 seal lip '+side+' join'][0], shift == 0)
            # Missing lips must produce failed rows, even without diagnostics.
            _, rows = self.check_with('MGN'+size+kind+'1R200', bodies[:3])
            for side in ('start', 'end'):
                for dimension in ('length', 'join'):
                    self.assertIs(rows['Block 1 seal lip '+side+' '+dimension][0], False)

    def test_bolt_caps_are_measured(self):
        for size in ('12', '15'):
            code = 'MGN'+size+'C1R100'
            part = mg.parse(code)
            for error in (0, .2):
                bodies = []
                for j in range(part.holes):
                    x = part.end_distance+j*part.rail['P']
                    r = (6.15+error)/2
                    bodies.append(dict(name='Rail cap' if not j else f'Rail cap ({j})', bbox=dict(
                        min=[x-r, -r, part.rail['HR']-1.2],
                        max=[x+r, r, part.rail['HR']])))
                _, rows = self.check_with(code, bodies, caps=True)
                self.assertTrue(rows['bolt cap count'][0])
                self.assertEqual(rows['bolt cap D 0'][0], error == 0)
                self.assertTrue(rows['bolt cap H 0'][0])
                self.assertTrue(rows['bolt cap position 0'][0])

    def test_missing_caps_retain_printed_dimensions(self):
        for size in ('12', '15'):
            part, rows = self.check_with('MGN'+size+'C1R200', [], caps=True)
            for index in range(part.holes):
                for label, expected in [('D', mg.CAP_SIZES[size]['D']),
                                        ('D across', mg.CAP_SIZES[size]['D']),
                                        ('H', mg.CAP_SIZES[size]['H'])]:
                    with self.subTest(size=size, index=index, label=label):
                        row = rows['bolt cap '+label+' '+str(index)]
                        self.assertIs(row[0], False)
                        self.assertEqual(float(row[2]), expected)
                        self.assertEqual(row[3], "-")
                        self.assertIn('p.82', row[5])

    def test_recipe_caps_lips_and_nipples(self):
        import json
        commands = json.loads((GEN/'parametric/mg-set/mg-set.recipe.json').read_text())['commands']
        named = {c['params']['name']: c for c in commands if 'name' in c['params']}
        rules = next(c['params']['rules'] for c in commands if c['command'] == 'config.rule')
        ruled = {r['effect']['feature'] for r in rules}
        for name in ['Cap', 'Caps']+[f'{stem}{n}' for n in range(1, 5)
                     for stem in ('Nipple', 'NippleSeat')]+[f'Lip{n}{s}' for n in range(1, 5)
                     for s in ('Start', 'End')]:
            self.assertIn(name, named)
            self.assertIn(name, ruled)
        for c in commands:
            if c['command'] == 'config.row':
                key = c['params']['name']
                look = mg.LOOK[(key[:-1], key[-1])]
                values = c['params']['values']
                self.assertEqual(float(values['param:max_length']), look['Lmax'])
                self.assertEqual(values['param:nipple_fitted'], '1' if look['G'] else '0')
        cap = mg.CAP_SIZES
        self.assertEqual({(v['D'], v['H']) for v in cap.values()}, {(6.15, 1.2)})
        reader = (GEN/'parametric/mg-set/generator.rhai').read_text()
        self.assertIn('fields.options', reader)
        self.assertIn('caps_fitted: caps_fitted', reader)

    def test_recipe_rows_carry_every_printed_dimension(self):
        import json
        commands = json.loads((GEN/'parametric/mg-set/mg-set.recipe.json').read_text())['commands']
        rows = {c['params']['name']: c['params']['values'] for c in commands if c['command'] == 'config.row'}
        self.assertEqual(set(rows), {s+b for s, b in mg.BLOCKS})
        for (size, kind), block in mg.BLOCKS.items():
            rail, look = mg.RAILS[size], mg.LOOK[(size, kind)]
            want = dict(rail_width=rail['WR'], rail_height=rail['HR'], hole_d=rail['d'],
                        cb_d=rail['D'], cb_depth=rail['h'], pitch=rail['P'],
                        block_length=block['L'], block_width=block['W'], top_height=block['H'],
                        bottom_height=block['H1'], spacing_b=block['B'], spacing_c=block['C'],
                        thread_d=float(block['M'][1:]), thread_depth=block['M_depth'],
                        lube_d=look['Gn'], lube_drop=look['H2'], central_length=block['L1'],
                        max_length=look['Lmax'])
            for name, value in want.items():
                with self.subTest(row=size+kind, parameter=name):
                    self.assertEqual(float(rows[size+kind]['param:'+name]), value)

    def test_printed_margins_agree_with_printed_widths(self):
        for (size, kind), block in mg.BLOCKS.items():
            with self.subTest(size=size, block=kind):
                self.assertAlmostEqual(block['B1'], (block['W']-block['B'])/2)
                self.assertAlmostEqual(block['N'], (block['W']-mg.RAILS[size]['WR'])/2)

    def test_block_count_refusal(self):
        with self.assertRaisesRegex(ValueError, 'one to four'):
            mg.parse('MGN12H5R600')

    def test_caps_must_share_the_rail_mounting_axis(self):
        for size in ('12', '15'):
            code = 'MGN'+size+'C1R100'
            part = mg.parse(code)
            for offset in (0, .2):
                bodies = []
                for j in range(part.holes):
                    x = part.end_distance+j*part.rail['P']
                    r = mg.CAP_SIZES[size]['D']/2
                    bodies.append(dict(name=f'Rail cap {j}', bbox=dict(
                        min=[x-r, offset-r, part.rail['HR']-1.2],
                        max=[x+r, offset+r, part.rail['HR']])))
                _, rows = self.check_with(code, bodies, caps=True)
                centers = [row for key, row in rows.items()
                           if key.startswith('bolt cap transverse center ')]
                self.assertEqual(len(centers), part.holes)
                self.assertTrue(all(row[0] == (offset == 0) for row in centers))


class PackageLimitTests(unittest.TestCase):
    """Host limits on a generator package."""

    def recipe(self):
        import json
        return json.loads((GEN/'parametric/mg-set/mg-set.recipe.json').read_text())['commands']

    def test_reader_expression_depth(self):
        spec = importlib.util.spec_from_file_location('hiwin_mg_depth', GEN/'src/reader_depth.py')
        depth = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(depth)
        source = (GEN/'parametric/mg-set/generator.rhai').read_text()
        for name, used, limit in depth.budgets(source):
            with self.subTest(function=name):
                self.assertLessEqual(used, limit)

    def test_package_file_sizes(self):
        for path in (GEN/'parametric').rglob('*'):  # the SolidCraft package; preview, shots and PROOF pages are not in it
            if path.is_file() and '__pycache__' not in path.parts:
                with self.subTest(path=path.name):
                    self.assertLess(path.stat().st_size, PREVIEW_BYTE_LIMIT)

    def test_parameters_are_declared_and_targets_exist(self):
        import re
        commands = self.recipe()
        declared = [c['params']['name'] for c in commands if c['command'] == 'parameters.add']
        self.assertLessEqual(len(declared), 64)
        def strings(value):
            if isinstance(value, dict):
                for key, item in value.items():
                    if key == 'expression' and isinstance(item, str):
                        yield item
                    yield from strings(item)
            elif isinstance(value, list):
                for item in value:
                    yield from strings(item)
        for command in commands:
            for text in strings(command['params']):
                for name in re.findall(r'(?<![\w.])[a-z]\w*(?!\w|\s*\()', text):
                    if name not in ('mm', 'deg'):
                        with self.subTest(expression=text, name=name):
                            self.assertIn(name, declared)
        named = {c['params']['name'] for c in commands if 'name' in c['params']}
        configure = next(c['params'] for c in commands if c['command'] == 'config.configure')
        self.assertLessEqual(set(configure['params']), set(declared))
        self.assertLessEqual(set(configure['features']), named)
        for command in commands:
            if command['command'] == 'config.row':
                for target in command['params']['values']:
                    kind, _, name = target.partition(':')
                    with self.subTest(row=command['params']['name'], target=target):
                        if kind == 'param':
                            self.assertIn(name, configure['params'])
        reader = (GEN/'parametric/mg-set/generator.rhai').read_text()
        passed = re.search(r'let params = #\{(.*?)\};', reader)[1]
        for name in re.findall(r'(\w+):', passed):
            self.assertIn(name, declared)

    def test_package_table_names_and_parameter_types(self):
        import re
        import tomllib
        design = GEN/'parametric/mg-set'
        manifest = tomllib.loads((design/'generator.toml').read_text())
        allowed = {'choice', 'map', 'int', 'decimal', 'text'}
        for name, parameter in manifest['parameters'].items():
            with self.subTest(parameter=name):
                self.assertIn(parameter['type'], allowed)
        for table in (design/'tables').glob('*.csv'):
            with self.subTest(table=table.name):
                self.assertRegex(table.stem, r'^[A-Za-z0-9_]+$')
        # In-place string methods return unit, so they cannot feed a chain.
        reader = (design/'generator.rhai').read_text()
        self.assertIsNone(re.search(
            r'\.(?:trim|make_upper|pad|truncate)\([^)]*\)\s*\.', reader))
        rows = set(manifest['rows'])
        for command in self.recipe():
            params = command['params']
            if command['command'] == 'config.activate':
                self.assertIn(params['row'], rows)

    def test_entry_modules_exist(self):
        import ast
        import tomllib
        entry = tomllib.loads((GEN/'generator.toml').read_text())['entry']
        for value in entry.values():
            with self.subTest(entry=value):
                self.assertTrue((GEN/'src'/(value.split(':')[0]+'.py')).is_file())
        checker = GEN/'src'/(entry['check'].split(':')[0]+'.py')
        tree = ast.parse(checker.read_text())
        self.assertTrue(any(
            isinstance(node, ast.ImportFrom) and node.module == 'runtime.check'
            and any(alias.name == 'run_measure' for alias in node.names)
            for node in tree.body), 'Check entry must import run_measure at top level')

    def test_configuration_column_targets_exist(self):
        commands = self.recipe()
        declared = {c['params']['name'] for c in commands
                    if c['command'] == 'parameters.add'}
        features = {c['params']['name'] for c in commands
                    if c['command'].startswith(('solid.', 'sketch.'))
                    and 'name' in c['params']}
        for command in commands:
            if command['command'] != 'config.column':
                continue
            target = command['params']['target']
            kind, separator, name = target.partition(':')
            with self.subTest(target=target):
                self.assertEqual(separator, ':')
                self.assertIn(kind, ('param', 'feature'))
                self.assertIn(name, declared if kind == 'param' else features)


class DeclaredGapTests(unittest.TestCase):
    def test_missing_diagnostics_do_not_turn_omissions_into_failures(self):
        import importlib
        import types
        from unittest.mock import patch
        from runtime.check import GAP
        package = types.ModuleType('hiwin_gap_test')
        package.__path__ = [str(GEN/'src')]
        with patch.dict(sys.modules, {'hiwin_gap_test': package}):
            checker = importlib.import_module('hiwin_gap_test.check')
            for size in mg.RAILS:
                part = mg.parse('MGN'+size+'C1R100', caps=size in ('12','15'))
                result = [dict(bodies=[])] + [dict(faces=[]) for _ in range(4)]
                with patch.object(checker, 'run_measure', return_value=result), \
                     patch.object(checker, 'insert_with_caps'):
                    rows = checker.check(part, None, None).rows
                gaps = [row for row in rows if row[-1].startswith('DECLARED GAP:')]
                self.assertTrue(gaps)
                self.assertTrue(all(row[0] == GAP for row in gaps))
                self.assertTrue(all(row[3] == '-' for row in gaps))
                self.assertTrue(any(row[0] is False for row in rows))


class DrawingNotes(unittest.TestCase):
    """Rows of sources.toml that were read from the drawings, not from a table."""
    def rows(self):
        import tomllib
        return {row['id']: row for row in tomllib.loads((GEN/'sources.toml').read_text())['dimension']}

    def test_rail_has_one_ball_groove_per_side(self):
        # p.76 construction view and both p.88 end views draw a single groove on each rail side.
        self.assertIn('one ball groove per rail side', self.rows()[36]['item'])

    def test_nipple_diameter_uses_the_scale_of_h_minus_h1(self):
        # p.88 MGN15 side view: 9.545 pt across the nipple; block top to underside 28.34 pt = 16 - 4 mm.
        block = mg.BLOCKS[('15', 'C')]
        scale = 28.34/(block['H'] - block['H1'])
        self.assertAlmostEqual(float(self.rows()[46]['value'].split()[0]), 9.545/scale, places=2)


class OmittedSideDetailTests(unittest.TestCase):
    def test_measured_omission_is_disclosed(self):
        import tomllib
        manifest = tomllib.loads((GEN / 'generator.toml').read_text())
        limits = ' '.join(manifest['guarantee']['not_guaranteed'])
        readme = (GEN / 'README.md').read_text()
        for term in ['p.88', 'left-side wall groove', '0.18 x 0.57', '0.21 x 0.66', '0.28 x 0.90', '0.20 x 0.80']:
            with self.subTest(term=term):
                self.assertIn(term, limits)
                self.assertIn(term, readme)
        self.assertIn('not printed dimensions', limits)
