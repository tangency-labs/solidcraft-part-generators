"""Offline positional parser tests. Synthetic layouts are not catalog recordings."""
import unittest
from runtime.table_check import table_rows, compare, normalize


class TableCheckTests(unittest.TestCase):
    def spec(self):
        return dict(csv='data/blocks.csv', page=58, columns={'H2':'H2'},
                    row_pattern=r'EGW15[SC]A', header_y=[99,101],
                    key_template='{model}', shared_distance=6)

    def cells(self):
        # Synthetic shared cell between SA and CA, using the reported catalog value.
        return [(10,100,'Model No.'),(50,100,'H2'),(10,90,'EGW15SA'),
                (10,80,'EGW15CA'),(50,85,'5.5')]

    def test_shared_cell(self):
        printed = table_rows(self.cells(), self.spec())
        self.assertEqual(printed['EGW15CA']['H2'], '5.5')
        self.assertEqual(printed['EGW15SA']['H2'], '5.5')

    def test_known_wrong_value_fails(self):
        spec = self.spec()
        errors = compare([{'model':'EGW15SA','H2':'7.5'}],
                         table_rows(self.cells(),spec),spec,'hiwin.eg.guideway')
        self.assertEqual(errors, ['hiwin.eg.guideway, data/blocks.csv, EGW15SA, H2, 7.5, 5.5, page 58'])

    def test_explicit_key_band_excludes_drawing_label(self):
        spec = self.spec()
        spec['header_bands'] = {'Model No.': [99, 101]}
        cells = self.cells() + [(10, 150, 'Model No.')]
        self.assertEqual(table_rows(cells, spec)['EGW15CA']['H2'], '5.5')

    def test_parenthetical_maximum_keeps_base_dimension(self):
        from runtime.table_check import printed_value
        rule = {'parenthetical_maximum': True}
        self.assertEqual(printed_value('68.0 (70.4)', rule), normalize('68'))
        self.assertNotEqual(printed_value('69.0 (70.4)', rule), normalize('68'))
        self.assertNotEqual(printed_value('68.0 (70.4)', rule), normalize('70.4'))
        for malformed in ['68', '68 (unknown)', '68 (70) extra']:
            self.assertIsInstance(printed_value(malformed, rule), tuple)

    def test_missing_header_fails(self):
        with self.assertRaises(ValueError):
            table_rows(self.cells()[1:],self.spec())

    def test_key_header_explicit_band(self):
        spec = self.spec()
        cells = self.cells() + [(10, 200, 'Model No.')]
        with self.assertRaises(ValueError):
            table_rows(cells, spec)
        spec['header_bands'] = {'Model No.': [99, 101]}
        self.assertEqual(table_rows(cells, spec)['EGW15SA']['H2'], '5.5')

    def test_exact_values(self):
        self.assertEqual(normalize('5.50'),normalize('5.5'))
        self.assertNotEqual(normalize('M5'),normalize('5'))
        self.assertEqual(normalize('-'), '-')

    def test_only_matching_cited_conflict_exempts(self):
        spec = self.spec()
        row = {'model':'EGW15SA','H2':'7.5'}
        printed = table_rows(self.cells(),spec)
        conflict = dict(model='EGW15SA',item='H2',printed='5.5',other='7.5',source='S58',page='58')
        self.assertFalse(compare([row],printed,spec,'eg',[conflict]))
        conflict.pop('source')
        self.assertTrue(compare([row],printed,spec,'eg',[conflict]))

    def test_recorded_egw15_cells(self):
        import json
        from pathlib import Path
        cells = json.loads((Path(__file__).parent/'fixtures/egw15_table_cells.json').read_text())
        spec = self.spec()
        spec['header_y'] = [272,274]
        spec['shared_distance'] = 9
        printed = table_rows(cells, spec)
        self.assertEqual(printed['EGW15SA']['H2'], '5.5')
        self.assertEqual(printed['EGW15CA']['H2'], '5.5')
        self.assertTrue(compare([{'model':'EGW15SA','H2':'7.5'}], printed, spec, 'hiwin.eg.guideway'))

class GateTests(unittest.TestCase):
    def test_notation(self):
        from runtime.table_check import printed_value
        for rule, printed in [({'strip_prefix':['Ø']}, 'Ø2'), ({'thread':'M'}, 'M2')]:
            self.assertEqual(normalize('2.0'), printed_value(printed, rule))
            self.assertNotEqual(normalize('3'), printed_value(printed, rule))
        self.assertNotEqual(normalize('2'), printed_value('M2', {'strip_prefix':['Ø']}))
        self.assertNotEqual(normalize('2'), printed_value('Ø2', {'thread':'M'}))
        self.assertNotEqual(normalize('2'), printed_value('2', {'thread':'M'}))
        with self.assertRaises(ValueError):
            printed_value('M2', {'strip_prefix':['Ø','M']})

    def test_coarse_pitch_and_thousands(self):
        from runtime.table_check import printed_value
        coarse = {'coarse_pitch': True}
        for ours, printed in [('M5', 'M5 x 0.8P'), ('M8', 'M8x1.25P'), ('M20', 'M20 × 2.5P'), ('M6', 'M6 x 1P')]:
            self.assertEqual(normalize(ours), printed_value(printed, coarse))
        self.assertNotEqual(normalize('M8'), printed_value('M8 x 1P', coarse))     # fine pitch
        self.assertNotEqual(normalize('M8'), printed_value('M10 x 1.5P', coarse))
        self.assertNotEqual(normalize('M8'), printed_value('M8', coarse))          # pitch required
        self.assertEqual(normalize('4000.0'), printed_value('4,000', {'thousands': True}))
        self.assertEqual(normalize('4000'), printed_value('4000', {'thousands': True}))
        self.assertNotEqual(normalize('4000'), printed_value('4,00', {'thousands': True}))
        self.assertNotEqual(normalize('4000'), printed_value('4,000', {}))

    def test_pass_record(self):
        import tempfile
        from pathlib import Path
        from runtime.table_check import data_hash, write_pass, verify, check_edition
        import hashlib
        with tempfile.TemporaryDirectory() as directory:
            gen = Path(directory)
            (gen/'data').mkdir()
            (gen/'data/a.csv').write_text('a\n2\n')
            (gen/'table-check.toml').write_text('[[table]]\nsource="S1"\n')
            (gen/'sources.toml').write_text('[[source]]\nid="S1"\nsha256="'+'a'*64+'"\n')
            self.assertFalse(verify(gen))
            first = data_hash(gen)
            (gen/'data/a.csv').touch()
            self.assertEqual(first, data_hash(gen))
            write_pass(gen)
            self.assertTrue(verify(gen))
            record = (gen/'table-check.pass').read_text()
            self.assertNotIn(str(gen), record)
            self.assertNotIn('date', record)
            (gen/'data/a.csv').write_text('a\n3\n')
            self.assertFalse(verify(gen))
            from runtime.table_check import main
            import contextlib, io
            message = io.StringIO()
            with contextlib.redirect_stderr(message):
                self.assertEqual(main(['--verify', str(gen)]), 1)
            self.assertIn('run tools/table-check with the catalog', message.getvalue())
            pdf = gen/'sample.pdf'
            pdf.write_bytes(b'catalog')
            check_edition(pdf, hashlib.sha256(b'catalog').hexdigest())
            with self.assertRaisesRegex(ValueError, 'edition mismatch'):
                check_edition(pdf, 'a'*64)

    def test_http_403_and_mismatch_exit_codes(self):
        from unittest.mock import patch
        from urllib.error import HTTPError
        import sys
        from types import SimpleNamespace
        from runtime.table_check import main
        from pathlib import Path
        import contextlib, io
        gen = 'vendors/hiwin/mg/rail-set'
        url = 'https://example.invalid/catalog.pdf'
        unavailable = HTTPError(url, 403, 'Forbidden', {}, None)
        with patch.dict(sys.modules, {'pypdf': SimpleNamespace(PdfReader=lambda p: None)}):
            with patch('runtime.table_check.cached_pdf', side_effect=unavailable):
                output = io.StringIO()
                with contextlib.redirect_stderr(output):
                    self.assertEqual(main([gen]), 3)
                self.assertIn('catalog not available:', output.getvalue())
                self.assertIn('(HTTP 403)', output.getvalue())
            with patch('runtime.table_check.cached_pdf', return_value=Path('unused')):
                with patch('runtime.table_check.check_edition', side_effect=ValueError('edition mismatch')):
                    with contextlib.redirect_stderr(io.StringIO()):
                        self.assertEqual(main([gen]), 1)

    def test_rules_are_column_and_model_scoped(self):
        spec = dict(csv='data/example.csv', page=1, key_template='{model}',
                    columns={'Gn':'Gn', 'D':'D'},
                    rules={'Gn': {'strip_prefix':['Ø'], 'by_key': {'B': {'thread':'M'}}}})
        rows = [{'model':'A','Gn':'2','D':'2'}, {'model':'B','Gn':'2','D':'2'}]
        printed = {'A': {'Gn':'Ø2','D':'2'}, 'B': {'Gn':'M2','D':'2'}}
        self.assertFalse(compare(rows, printed, spec, 'example'))
        printed['B']['Gn'] = 'Ø2'
        self.assertEqual(len(compare(rows, printed, spec, 'example')), 1)
        printed['A']['D'] = 'Ø2'
        self.assertEqual(len(compare(rows, printed, spec, 'example')), 2)

class CoverageTests(unittest.TestCase):
    def test_hiwin_missing_map_exemption_and_misumi(self):
        import contextlib
        import io
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from runtime.table_check import main
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'runtime').mkdir()
            (root/'tools').mkdir()
            allow = root/'tools/table-check-exempt.toml'
            allow.write_text('exempt = []\n')
            for vendor in ('hiwin', 'misumi'):
                gen = root/f'vendors/{vendor}/eg/guideway'
                gen.mkdir(parents=True)
                (gen/'generator.toml').write_text('')
                (gen/'sources.toml').write_text('[[source]]\nid="S1"\n')
            with patch('runtime.table_check.__file__', str(root/'runtime/table_check.py')):
                output = io.StringIO()
                with contextlib.redirect_stderr(output):
                    self.assertEqual(main(['--verify']), 1)
                self.assertEqual(output.getvalue().strip(),
                    'hiwin.eg.guideway has no table-check map: add one and run tools/table-check with the catalog')
                allow.write_text('[[exempt]]\ngenerator="hiwin.eg.guideway"\nsource="S1"\nreason="Catalog PDF has no text layer"\n')
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(main(['--verify']), 0)
                self.assertIn('hiwin.eg.guideway: exempt (S1)', output.getvalue())
                allow.write_text('[[exempt]]\ngenerator="hiwin.eg.guideway"\nsource="unknown"\nreason="No text layer"\n')
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(main(['--verify']), 1)

    def test_reviewed_exemption_ends_when_the_data_changes(self):
        import contextlib
        import io
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        from runtime.provenance import sources_hash
        from runtime.table_check import main
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'runtime').mkdir()
            (root/'tools').mkdir()
            entry = '[[exempt]]\ngenerator="hiwin.fsi.ball-screw"\nsource="S1"\nreason="see review.toml"\n'
            allow = root/'tools/table-check-exempt.toml'
            allow.write_text(entry + 'reviewed=true\n')
            gen = root/'vendors/hiwin/fsi/ball-screw'
            (gen/'data').mkdir(parents=True)
            (gen/'generator.toml').write_text('')
            sources, sizes, review = gen/'sources.toml', gen/'data/sizes.csv', gen/'review.toml'
            sources.write_text('[[source]]\nid="S1"\nurl="https://example.invalid/a.pdf"\n'
                               '[[dimension]]\nid=1\n[[dimension]]\nid=2\n')
            sizes.write_text('model,D\nA,30\nB,34\n')
            # A map is present on purpose: only the exemption keeps the tool from fetching the catalog.
            (gen/'table-check.toml').write_text('[[table]]\ncsv="data/sizes.csv"\nsource="S1"\npage="1"\npdf_page=1\n')
            rows = '[[row]]\nid=1\nverdict="agree"\n[[row]]\nid=2\nverdict="agree"\n'

            def write_review(rows=rows, reviewer='reviewer="Reader"', author='author="Author"', kind='ai'):
                stamp = sources_hash(SimpleNamespace(dir=gen))
                review.write_text(f'reviewer_kind="{kind}"\n{reviewer}\n{author}\nsources_hash="{stamp}"\n{rows}')

            def run(*args):
                out, err = io.StringIO(), io.StringIO()
                with patch('runtime.table_check.__file__', str(root/'runtime/table_check.py')), \
                        patch('runtime.table_check.urlopen', side_effect=AssertionError('downloaded a catalog')), \
                        patch.dict('sys.modules', pypdf=SimpleNamespace(PdfReader=None)), \
                        contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    return int(main([*args, '--cache', str(root/'cache')])), out.getvalue(), err.getvalue()

            def refused(reason):
                code, _, err = run('--verify')
                self.assertEqual(code, 1, reason)
                self.assertIn('hiwin.fsi.ball-screw: table-check exemption refused: ', err)
                self.assertIn(reason, err)

            refused('no review.toml')
            write_review()
            code, out, _ = run('--verify')
            self.assertEqual(code, 0)
            self.assertIn('hiwin.fsi.ball-screw: exempt (S1)', out)
            self.assertEqual(run()[0], 0)  # the comparison skips it and fetches nothing

            changed = 'changed after the review'
            good = sizes.read_text()
            for data in (good.replace('34', '35'), good + 'C,40\n'):  # one changed cell, one more row
                sizes.write_text(data)
                refused(changed)
            sizes.write_text(good)
            (gen/'data/extra.csv').write_text('a\n1\n')  # one more table
            refused(changed)
            (gen/'data/extra.csv').unlink()
            self.assertEqual(run('--verify')[0], 0)

            for wrong, reason in (
                    (dict(rows=rows.replace('id=2\nverdict="agree"', 'id=2\nverdict="corrected"')), 'does not agree with every row'),
                    (dict(rows='[[row]]\nid=1\nverdict="agree"\n'), 'not reviewed: 2'),
                    (dict(rows=''), 'does not agree with every row'),
                    (dict(rows='row=1\n'), 'cannot be read'),
                    (dict(rows='[row]\nid=1\n'), 'cannot be read'),
                    (dict(rows='broken\n'), 'cannot be read'),
                    (dict(author=''), 'must name the reviewer and the author'),
                    (dict(reviewer=''), 'must name the reviewer and the author'),
                    (dict(reviewer='reviewer="author "'), 'the reviewer is the author'),
                    (dict(kind='other'), 'reviewer_kind')):
                write_review(**wrong)
                refused(reason)

            write_review()
            allow.write_text('exempt = []\n')  # without the entry the tool goes for the catalog
            with self.assertRaisesRegex(AssertionError, 'downloaded a catalog'):
                run()

    def test_reviewed_exemptions_are_the_13_ball_screws(self):
        import tomllib
        from pathlib import Path
        path = Path(__file__).resolve().parents[1]/'tools/table-check-exempt.toml'
        entries = [e for e in tomllib.loads(path.read_text())['exempt'] if e.get('reviewed')]
        self.assertEqual(sorted(e['generator'] for e in entries), [
            'hiwin.dfsv.ball-screw',
            'hiwin.fdi.ball-screw',
            'hiwin.fdv.ball-screw',
            'hiwin.fdw.ball-screw',
            'hiwin.fsh.ball-screw',
            'hiwin.fsi.ball-screw',
            'hiwin.fsi.miniature-ball-screw',
            'hiwin.fsv.ball-screw',
            'hiwin.fsw.ball-screw',
            'hiwin.ofsi.ball-screw',
            'hiwin.ofsw.ball-screw',
            'hiwin.rdi.ball-screw',
            'hiwin.rsi.ball-screw',
        ])
        self.assertEqual({e['reason'] for e in entries},
                         {"this catalog file isn't read by machine; another reader compared the rows, see review.toml"})


class RegionTests(unittest.TestCase):
    def test_side_by_side_tables_and_row_filters(self):
        spec = dict(columns={'H': 'H'}, key_header='Size', header_y=[99, 101],
                    row_pattern='A', region=[0, 0, 60, 110], csv='data/a.csv',
                    page=1, key_template='{model}', row_filter={'model': ['A']})
        cells = [(10, 100, 'Size'), (50, 100, 'H'), (10, 90, 'A'), (50, 90, '5'),
                 (110, 100, 'Size'), (150, 100, 'H'), (110, 90, 'A'), (150, 90, '7')]
        printed = table_rows(cells, spec)
        self.assertEqual(printed, {'A': {'H': '5'}})
        self.assertFalse(compare([dict(model='A', H='5'), dict(model='B', H='7')],
                                 printed, spec, 'example'))
        self.assertTrue(compare([dict(model='A', H='7')], printed, spec, 'example'))

    def test_transposed_table_ignores_standard_length_rows(self):
        spec = dict(columns={'P': 'Pitch'}, key_header='Item', transpose=True,
                    region=[0, 0, 100, 100], header_y=[-11, -9],
                    body_y=[-100, -20], body_x=[0, 40], row_pattern='CG15')
        cells = [(10, 90, 'Item'), (50, 90, 'CG15'), (10, 20, 'Pitch'),
                 (50, 20, '60'), (50, 70, '220(4)')]
        self.assertEqual(table_rows(cells, spec), {'CG15': {'P': '60'}})

    def test_thousands_notation_preserves_value_and_rejects_bad_groups(self):
        from runtime.table_check import printed_value
        self.assertEqual(printed_value('4,000', {'thousands': True}), normalize('4000'))
        self.assertNotEqual(printed_value('4,001', {'thousands': True}), normalize('4000'))
        for value in ['40,00', '4,00,0', '4.000']:
            self.assertNotEqual(printed_value(value, {'thousands': True}), normalize('4000'))


    def test_power_of_ten_notation_is_exact(self):
        from runtime.table_check import printed_value
        rule = {'power_of_ten': True}
        self.assertEqual(printed_value('0.742x10^4', rule), normalize('7420.0'))
        self.assertEqual(printed_value('1.358 x10^4', rule), normalize('13580'))
        self.assertEqual(printed_value('5x10^-2', rule), normalize('0.05'))
        self.assertEqual(printed_value('27.3 X 10^4', rule), normalize('273000'))
        self.assertNotEqual(printed_value('0.742x10^4', rule), normalize('7421'))
        self.assertNotEqual(printed_value('0.742x10^3', rule), normalize('7420'))
        for value in ['7420', '0.742x10', '0.742x10^', 'x10^4']:
            self.assertIsInstance(printed_value(value, rule), tuple)


class LooseningRulesStillFail(unittest.TestCase):
    """Every normalizing option must still fail a real misread, end to end through compare()."""

    def check(self, ours, printed, rule, column='X'):
        spec = dict(csv='data/a.csv', page=1, key_template='{model}', columns={column: column},
                    rules={column: rule} if rule else {})
        return compare([{'model': 'A', column: ours}], {'A': {column: printed}}, spec, 'example')

    def test_range_endpoints(self):
        for separator in ('~', '-', 'Œ'):
            printed = '100' + separator + '3000'
            self.assertFalse(self.check('100', printed, {'range_part': 'min'}))
            self.assertFalse(self.check('3000', printed, {'range_part': 'max'}))
            self.assertTrue(self.check('101', printed, {'range_part': 'min'}))
            self.assertTrue(self.check('3001', printed, {'range_part': 'max'}))
            spec = dict(csv='data/a.csv', page=1, key_template='{model}',
                        columns={'lo': 'L', 'hi': 'L'},
                        rules={'lo': {'range_part': 'min'}, 'hi': {'range_part': 'max'}})
            self.assertEqual(len(compare([dict(model='A', lo='3000', hi='100')],
                {'A': {'lo': printed, 'hi': printed}}, spec, 'example')), 2)
        for printed in ('100', '~3000', '100~', '100~~3000', '100–3000',
                        '100～3000', '3000~100', '100~3000 extra'):
            self.assertTrue(self.check('100', printed, {'range_part': 'min'}))
            self.assertTrue(self.check('3000', printed, {'range_part': 'max'}))
        self.assertTrue(self.check('100', '100~3000', {}))

    def test_csv_range(self):
        rule = {'csv_range': ':'}
        for separator in ('~', '-', 'Œ'):
            self.assertFalse(self.check('3.5:6', f'3.5{separator}6', rule))
        for ours in ('3.6:6', '3.5:7', '6:3.5', '3.5', '6', '',
                     '3.5::6', ':6', '3.5:', '3.5:6:7', 'NaN:6'):
            with self.subTest(ours=ours):
                self.assertTrue(self.check(ours, '3.5Œ6', rule))
        for printed in ('3.6Œ6', '3.5Œ7', '6Œ3.5', '3.5', '6', '',
                        '3.5Œ', 'Œ6', '3.5ŒŒ6', '3.5–6', '3.5:6', '<missing>'):
            with self.subTest(printed=printed):
                self.assertTrue(self.check('3.5:6', printed, rule))
        self.assertTrue(self.check('3.5:6', '3.5Œ6', {}))
        self.assertFalse(self.check('3.5|6', '3.5Œ6', {'csv_range': '|'}))
        self.assertTrue(self.check('3.5:6', '3.5Œ6', {'csv_range': '|'}))
        for separator in ('', True, 1, ' '):
            with self.assertRaises(ValueError):
                self.check('3.5:6', '3.5Œ6', {'csv_range': separator})
        with self.assertRaises(ValueError):
            self.check('3.5:6', '3.5Œ6', dict(rule, range_part='min'))

    def test_length_sets(self):
        rule = {'list_values': True, 'list_separator': ','}
        self.assertFalse(self.check('1000|4000', '4000, 1000', rule))
        for ours in ('1000', '1000|4000|5000', '1001|4000', '1000||4000',
                     '1000|4000|4000', ''):
            self.assertTrue(self.check(ours, '1000,4000', rule))
        for printed in ('1000', '1000,4000,5000', '1000,,4000',
                        '1000,4000,4000', '1000|4000', '<missing>'):
            self.assertTrue(self.check('1000|4000', printed, rule))
        spec = dict(csv='data/a.csv', page=1, key_template='{model}', columns={'X': 'X'},
                    rules={'X': rule})
        self.assertTrue(compare([dict(model='A', X='1000|4000')],
            {'A': {'X': '1000'}, 'B': {'X': '4000'}}, spec, 'example'))
        self.assertFalse(self.check('4000|1000', '1000|4000', {'list_values': True}))
        self.assertTrue(self.check('1000|4000', '1000,4000', {}))

    def test_power_of_ten(self):
        rule = {'power_of_ten': True}
        self.assertFalse(self.check('7420.0', '0.742x10^4', rule))
        self.assertTrue(self.check('7420.0', '0.743x10^4', rule))   # different printed digits
        self.assertTrue(self.check('7420.0', '0.742x10^5', rule))   # different exponent
        self.assertTrue(self.check('7420.0', '7420', rule))         # undeclared notation

    def test_coarse_pitch(self):
        rule = {'coarse_pitch': True}
        self.assertFalse(self.check('M5', 'M5 x 0.8P', rule))
        self.assertTrue(self.check('M5', 'M5 x 0.5P', rule))     # printed pitch is not M5 coarse
        self.assertTrue(self.check('M6', 'M5 x 0.8P', rule))     # wrong size, right pitch for M5
        self.assertTrue(self.check('M5', 'M6 x 1P', rule))
        self.assertTrue(self.check('5', 'M5 x 0.8P', rule))      # bare number is not a thread

    def test_thousands(self):
        rule = {'thousands': True}
        self.assertFalse(self.check('4000', '4,000', rule))
        self.assertTrue(self.check('4000', '4,100', rule))
        self.assertTrue(self.check('4100', '4,000', rule))
        self.assertTrue(self.check('4000', '40,00', rule))
        self.assertTrue(self.check('4', '4,000', rule))          # the comma is never a decimal point

    def test_parenthetical_maximum(self):
        rule = {'parenthetical_maximum': True}
        self.assertFalse(self.check('68', '68.0 (70.4)', rule))
        self.assertTrue(self.check('68', '69.0 (70.4)', rule))
        self.assertTrue(self.check('70.4', '68.0 (70.4)', rule))  # the bracketed maximum is not the value
        self.assertTrue(self.check('68', '68', rule))             # notation required where declared

    def test_transposed_table_mismatch(self):
        spec = dict(columns={'P': 'Pitch'}, key_header='Item', transpose=True,
                    region=[0, 0, 100, 100], header_y=[-11, -9], body_y=[-100, -20], body_x=[0, 40],
                    row_pattern='CG15', csv='data/a.csv', page=1, key_template='{model}')
        cells = [(10, 90, 'Item'), (50, 90, 'CG15'), (10, 20, 'Pitch'), (50, 20, '60')]
        printed = table_rows(cells, spec)
        self.assertFalse(compare([{'model': 'CG15', 'P': '60'}], printed, spec, 'example'))
        self.assertTrue(compare([{'model': 'CG15', 'P': '61'}], printed, spec, 'example'))

    def test_region_and_row_filter_mismatch(self):
        spec = dict(columns={'H': 'H'}, key_header='Size', header_y=[99, 101], row_pattern='A',
                    region=[0, 0, 60, 110], csv='data/a.csv', page=1, key_template='{model}',
                    row_filter={'model': ['A']})
        cells = [(10, 100, 'Size'), (50, 100, 'H'), (10, 90, 'A'), (50, 90, '5'),
                 (110, 100, 'Size'), (150, 100, 'H'), (110, 90, 'A'), (150, 90, '7')]
        printed = table_rows(cells, spec)
        # The neighboring table's 7 is outside the region: ours 7 fails against the 5 in it.
        self.assertTrue(compare([{'model': 'A', 'H': '7'}], printed, spec, 'example'))
        # A filtered-in row with no printed cell fails as <missing>, not skipped.
        self.assertTrue(compare([{'model': 'A', 'H': '5'}], {}, spec, 'example'))

class GlyphStreamTests(unittest.TestCase):
    def need_pypdf(self):
        # pypdf is optional (the quick CI job runs without it); patching pypdf._cmap needs it importable.
        try:
            import pypdf._cmap  # noqa: F401
        except ImportError:
            self.skipTest('pypdf is optional')

    def extract_stream(self, stream):
        try:
            from pypdf import PageObject
            from pypdf.generic import (DictionaryObject, NameObject, NumberObject,
                                       ArrayObject, DecodedStreamObject)
        except ImportError:
            self.skipTest('pypdf is optional')
        from runtime.table_check import extract
        page = PageObject.create_blank_page(width=300, height=200)
        font = DictionaryObject({NameObject('/Type'): NameObject('/Font'),
            NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica'),
            NameObject('/FirstChar'): NumberObject(0),
            NameObject('/Widths'): ArrayObject([NumberObject(500)]*256)})
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'):
            DictionaryObject({NameObject('/F1'): font})})
        content = DecodedStreamObject()
        content.set_data(stream)
        page[NameObject('/Contents')] = content
        return extract(page)

    def test_joined_and_kerned(self):
        cells = self.extract_stream(b'BT /F1 10 Tf 1 0 0 1 10 90 Tm [(1000) -2000 (183)] TJ ET')
        self.assertEqual(cells, [(10, 90, '1000'), (50, 90, '183')])
        cells = self.extract_stream(b'BT /F1 10 Tf 1 0 0 1 10 90 Tm [(18) 50 (3)] TJ ET')
        self.assertEqual(cells, [(10, 90, '183')])

    def test_spacing_and_scale(self):
        cells = self.extract_stream(b'BT /F1 10 Tf 50 Tz 8 Tc 1 0 0 1 10 90 Tm (12) Tj ET')
        self.assertEqual(cells, [(10, 90, '1'), (16.5, 90, '2')])
        cells = self.extract_stream(b'BT /F1 10 Tf 20 Tw 1 0 0 1 10 90 Tm (1 2) Tj ET')
        self.assertEqual(cells, [(10, 90, '1'), (40, 90, '2')])

    def test_exponent(self):
        cells = self.extract_stream(b'BT /F1 10 Tf 1 0 0 1 10 90 Tm (0.742x10) Tj /F1 6 Tf 1 0 0 1 50 94 Tm (4) Tj ET')
        self.assertEqual(cells, [(10, 90, '0.742x10^4')])

    def test_split_wrong_value_fails(self):
        cells = [(10,100,'Model No.'),(50,100,'Area')]
        cells += self.extract_stream(b'BT /F1 10 Tf 1 0 0 1 10 90 Tm [(A) -3500 (183)] TJ ET')
        spec = dict(csv='data/a.csv',page=1,columns={'area':'Area'},
                    row_pattern='A',header_y=[99,101],key_template='{model}')
        printed = table_rows(cells, spec)
        self.assertFalse(compare([dict(model='A',area='183')],printed,spec,'example'))
        self.assertTrue(compare([dict(model='A',area='184')],printed,spec,'example'))

    def test_scaled_text_matrix_exponent(self):
        cells = self.extract_stream(b'BT /F1 1 Tf 10 0 0 10 10 90 Tm (0.742x10) Tj 6 0 0 6 50 94 Tm (4) Tj ET')
        self.assertEqual(cells, [(10, 90, '0.742x10^4')])

    def test_overprinted_origin(self):
        # A short Tj and a joined TJ use exactly the same text matrix.
        cells = self.extract_stream(
            b'BT /F1 10 Tf 1 0 0 1 10 90 Tm (9) Tj ET '
            b'BT /F1 10 Tf 1 0 0 1 10 90 Tm [(A) -3500 (183)] TJ ET')
        self.assertEqual(cells, [(10, 90, '9'), (10, 90, 'A'), (50, 90, '183')])
        spec = dict(csv='data/a.csv', page=1, columns={'area': 'Area'},
                    row_pattern='A', header_y=[99, 101], key_template='{model}')
        printed = table_rows([(10, 100, 'Model No.'), (50, 100, 'Area')] + cells, spec)
        self.assertFalse(compare([dict(model='A', area='183')], printed, spec, 'example'))
        self.assertTrue(compare([dict(model='A', area='184')], printed, spec, 'example'))

    def test_blank_spaced_run_places_no_cell(self):
        # Two spaces with a wide kern between them: nothing to place.
        cells = self.extract_stream(
            b'BT /F1 10 Tf 1 0 0 1 60 50 Tm [( ) -3500 ( )] TJ ET '
            b'BT /F1 10 Tf 1 0 0 1 10 90 Tm [(A) -3500 (183)] TJ ET')
        self.assertEqual(cells, [(10, 90, 'A'), (50, 90, '183')])
        spec = dict(csv='data/a.csv', page=1, columns={'area': 'Area'},
                    row_pattern='A', header_y=[99, 101], key_template='{model}')
        printed = table_rows([(10, 100, 'Model No.'), (50, 100, 'Area')] + cells, spec)
        self.assertFalse(compare([dict(model='A', area='183')], printed, spec, 'example'))
        self.assertTrue(compare([dict(model='A', area='184')], printed, spec, 'example'))

    def test_identical_overprints_remain_ambiguous(self):
        with self.assertRaisesRegex(ValueError, 'cannot locate joined text run'):
            self.extract_stream(
                b'BT /F1 10 Tf 1 0 0 1 10 90 Tm [(A) -3500 (183)] TJ ET '
                b'BT /F1 10 Tf 1 0 0 1 10 90 Tm [(A) -3500 (183)] TJ ET')

    def test_consecutive_shows_advance_product_key(self):
        cells = self.extract_stream(
            b'BT /F1 10 Tf 1 0 0 1 10 90 Tm (H) Tj (F) Tj (S) Tj (6) Tj ET')
        self.assertEqual(cells, [(10, 90, 'HFS6')])
        spec = dict(csv='data/a.csv',page=1,columns={'area':'Area'},
                    row_pattern='HFS6',header_y=[99,101],key_template='{model}')
        printed = table_rows([(10,100,'Model No.'),(50,100,'Area'),(50,90,'5')]+cells, spec)
        self.assertTrue(compare([dict(model='HFS6',area='6')],printed,spec,'example'))

    def test_consecutive_length_and_negative_advances(self):
        cells = self.extract_stream(
            b'BT /F1 10 Tf 1 0 0 1 10 90 Tm (4) Tj (0) Tj (0) Tj (0) Tj ET')
        self.assertEqual(cells, [(10, 90, '4000')])
        cells = self.extract_stream(
            b'BT /F1 10 Tf 1 0 0 1 25 90 Tm [(0) 1000 (0) 1000 (0) 1000 (4)] TJ ET')
        self.assertEqual(cells, [(10, 90, '4000')])
        spec = dict(csv='data/a.csv',page=1,columns={'length':'Length'},
                    row_pattern='A',header_y=[99,101],key_template='{model}')
        printed = table_rows([(0,100,'Model No.'),(10,100,'Length'),(0,90,'A')]+cells, spec)
        self.assertTrue(compare([dict(model='A',length='4001')],printed,spec,'example'))

    def test_reordered_range_fragments_and_wrong_value(self):
        # Endpoints are shown first; TJ moves the cursor back to the separator.
        cells = self.extract_stream(
            b'BT /F1 10 Tf 1 0 0 1 50 90 Tm (15) Tj '
            b'[-500 (900)] TJ [2000 (~)] TJ ET')
        self.assertEqual(cells, [(50, 90, '15~900')])
        spec = dict(csv='data/a.csv', page=1, columns={'length': 'Length'},
                    row_pattern='A', header_y=[99, 101], key_template='{model}',
                    rules={'length': {'range_part': 'max'}})
        printed = table_rows([(10, 100, 'Model No.'), (50, 100, 'Length'),
                              (10, 90, 'A')] + cells, spec)
        self.assertFalse(compare([dict(model='A', length='900')], printed, spec, 'example'))
        self.assertTrue(compare([dict(model='A', length='901')], printed, spec, 'example'))
        spec['rules']['length']['range_part'] = 'min'
        self.assertTrue(compare([dict(model='A', length='16')], printed, spec, 'example'))

    def test_reordered_split_run_keeps_lookup_origin(self):
        cells = self.extract_stream(
            b'BT /F1 10 Tf 1 0 0 1 50 90 Tm '
            b'(12) Tj [-2000 (90) 3500 (~)] TJ ET')
        self.assertEqual(cells, [(50, 90, '12~'), (80, 90, '90')])

    def test_reordered_labels_keep_separate_runs(self):
        # A shared origin and a backward cursor do not prove labels are one cell.
        cells = self.extract_stream(
            b'BT /F1 10 Tf 1 0 0 1 50 90 Tm (AB) Tj '
            b'[-500 (CDE)] TJ [2000 (FG)] TJ ET')
        self.assertEqual(cells, [(50, 90, 'AB'), (50, 90, 'CDE'), (50, 90, 'FG')])

    def test_in_order_fragments_keep_single_glyph_header(self):
        # Joining every show would absorb the standalone header at this origin.
        cells = self.extract_stream(
            b'BT /F1 10 Tf 1 0 0 1 50 90 Tm (x) Tj (Description) Tj ET')
        self.assertEqual(cells, [(50, 90, 'x'), (50, 90, 'Description')])

    def test_in_order_header_keeps_visitor_decoding(self):
        self.need_pypdf()
        from unittest.mock import patch
        encoding = {i: chr(i) for i in range(256)}
        with patch('pypdf._cmap.get_encoding', return_value=(encoding, {'a': 'ℓ'})):
            cells = self.extract_stream(
                b'BT /F1 10 Tf 1 0 0 1 50 90 Tm (a) Tj (x) Tj ET')
        self.assertEqual(cells, [(50, 90, 'a'), (50, 90, 'x')])

    def test_in_order_fragments_keep_joined_run_origin(self):
        # The second show starts at an advanced cursor, while the legacy
        # visitor retains the text matrix origin for its joined cell.
        cells = self.extract_stream(
            b'BT /F1 10 Tf 1 0 0 1 50 90 Tm (AB) Tj '
            b'[(CD) -2000 (EF)] TJ ET')
        self.assertEqual(cells, [(50, 90, 'AB'), (60, 90, 'CD'), (90, 90, 'EF')])

    def test_fragment_positions_preserve_visitor_decoding(self):
        self.need_pypdf()
        from unittest.mock import patch
        # A font's glyph mapping can differ from the visitor's string decoding.
        # Positions must use raw widths while text keeps the visitor's spelling.
        encoding = {i: chr(i) for i in range(256)}
        with patch('pypdf._cmap.get_encoding', return_value=(encoding, {'~': '–'})):
            cells = self.extract_stream(
                b'BT /F1 10 Tf 1 0 0 1 50 90 Tm (15) Tj '
                b'[-500 (900)] TJ [2000 (~)] TJ ET')
        self.assertEqual(cells, [(50, 90, '15~900')])

    def test_split_scientific_notation_and_wrong_value(self):
        stream = (b'BT /F1 10 Tf 1 0 0 1 50 90 Tm (27.3 x ) Tj (10) Tj '
                  b'/F1 6 Tf 1 0 0 1 95 94 Tm (4) Tj ET')
        cells = self.extract_stream(stream)
        self.assertEqual(cells, [(50, 90, '27.3 x 10^4')])
        spec = dict(csv='data/a.csv', page=1, columns={'area':'Area'},
                    row_pattern='A', header_y=[99,101], key_template='{model}',
                    rules={'area': {'power_of_ten':True}})
        printed = table_rows([(10,100,'Model No.'),(50,100,'Area'),(10,90,'A')]+cells, spec)
        self.assertFalse(compare([dict(model='A',area='273000')],printed,spec,'example'))
        self.assertTrue(compare([dict(model='A',area='273001')],printed,spec,'example'))
        self.assertNotIn('^', str(self.extract_stream(stream.replace(b'95 94', b'130 94'))))

    def test_separate_description_retains_legacy_origin(self):
        cells = self.extract_stream(
            rb'BT /F1 10 Tf 1 0 0 1 10 90 Tm (HFS6) Tj ( \(Black\)) Tj ET')
        self.assertEqual(cells, [(10,90,'HFS6'), (10,90,'(Black)')])
