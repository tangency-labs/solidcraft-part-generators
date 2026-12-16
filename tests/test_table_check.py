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

    def test_missing_header_fails(self):
        with self.assertRaises(ValueError):
            table_rows(self.cells()[1:],self.spec())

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
