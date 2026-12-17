"""Coverage is offline and never alters committed pass records."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from runtime.table_check import main, TOOL_VERSION
from runtime.table_check_coverage import column_coverage


class CoverageTests(unittest.TestCase):
    def test_offline_cli_and_strict(self):
        root = Path(__file__).resolve().parents[1]
        before = {p: p.read_bytes() for p in root.glob('vendors/*/*/*/table-check.pass')}
        with tempfile.TemporaryDirectory(dir=root / '.lane') as directory:
            gen = Path(directory)
            (gen / 'data').mkdir()
            (gen / 'data/fixture.csv').write_text('width,source,extra\n10,S1,20\n')
            (gen / 'table-check.toml').write_text('''[[table]]
csv = "data/fixture.csv"
[table.columns]
width = "W"
[[unchecked]]
csv = "data/fixture.csv"
column = "source"
reason = "Citation metadata."
''')
            with patch('runtime.table_check.cached_pdf', side_effect=AssertionError('PDF access')):
                out = io.StringIO()
                with redirect_stdout(out):
                    self.assertEqual(main(['--coverage', str(gen)]), 0)
                    self.assertEqual(main(['--coverage', '--strict', str(gen)]), 1)
                    self.assertEqual(main(['--coverage']), 0)
                for fragment in ('width: checked', 'source: unchecked (Citation metadata.)', 'extra: unmapped'):
                    self.assertIn(fragment, out.getvalue())
            (gen / 'table-check.toml').write_text('''[[table]]
csv = "data/fixture.csv"
value_templates = {combined = "{width}x{extra}"}
columns = {combined = "W"}
''')
            self.assertEqual([r[2] for r in column_coverage(gen)], ['checked', 'unmapped', 'checked'])
            (gen / 'table-check.toml').write_text('')
            self.assertTrue(all(r[2] == 'unmapped' for r in column_coverage(gen)))
            (gen / 'table-check.toml').write_text('''[[unchecked]]
csv = "data/fixture.csv"
column = "source"
reason = " "
''')
            with self.assertRaisesRegex(ValueError, 'nonempty reason'):
                list(column_coverage(gen))
        self.assertEqual(TOOL_VERSION, '2')
        self.assertTrue(before)
        self.assertEqual(before, {p: p.read_bytes() for p in before})
