"""Exercise table generation and drift diagnostics without SolidCraft."""
import tempfile
import unittest
from pathlib import Path
import toolrepo
from toolrepo import run_tool, write


class Tables(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        toolrepo.copy_tools(self.root, ['tables'], runtime=True)
        self.gen = 'vendors/t/s/g'
        write(self.root, self.gen + '/generator.toml', 'id = "t.s.g"\n')

    def package(self, name='one'):
        return write(self.root, f'{self.gen}/parametric/{name}/generator.toml',
                     'format = "solidcraft-generator/2"\n').parent

    def hook(self):
        write(self.root, self.gen + '/data/values.csv', 'code,value\nA,12\n')
        write(self.root, self.gen + '/src/tables.py', '''import csv
from pathlib import Path
def tables(design):
    with (Path(__file__).parents[1] / 'data/values.csv').open() as f:
        return {'values.csv': list(csv.reader(f)) + [[design, 'a,b']]}
''')

    def test_write_and_check_multiple_designs_and_changed_data(self):
        self.hook()
        for name in ('one', 'two'):
            self.package(name)
        r = run_tool(self.root, 'tables')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('tables written', r.stdout)
        for name in ('one', 'two'):
            p = self.root / self.gen / 'parametric' / name / 'tables/values.csv'
            self.assertEqual(p.read_text(), f'code,value\nA,12\n{name},"a,b"\n')
        self.assertEqual(run_tool(self.root, 'tables', '--check').stdout, 'tables match data/\n')
        write(self.root, self.gen + '/data/values.csv', 'code,value\nA,15\n')
        r = run_tool(self.root, 'tables', '--check')
        self.assertEqual(r.returncode, 1)
        self.assertIn('not what data/ gives (run tools/tables)', r.stdout)
        self.assertTrue(r.stdout.endswith('2 problem(s)\n'))

    def test_missing_and_obsolete_tables_are_not_modified_by_check(self):
        p = self.package()
        self.hook()
        old = write(p, 'tables/old.csv', 'id\nold\n')
        r = run_tool(self.root, 'tables', '--check')
        self.assertEqual(r.returncode, 1)
        self.assertIn('values.csv: not what data/ gives', r.stdout)
        self.assertIn('old.csv: no longer made from data/ (delete it)', r.stdout)
        self.assertEqual(old.read_text(), 'id\nold\n')
        self.assertFalse((p / 'tables/values.csv').exists())
        r = run_tool(self.root, 'tables')
        self.assertEqual(r.returncode, 1)
        self.assertTrue(old.exists())

    def test_no_hook_accepts_no_tables_but_refuses_existing_tables(self):
        p = self.package()
        self.assertEqual(run_tool(self.root, 'tables', '--check').returncode, 0)
        write(p, 'tables/a.csv', 'id\nA\n')
        r = run_tool(self.root, 'tables', '--check')
        self.assertEqual(r.returncode, 1)
        self.assertIn('t.s.g/one: has tables/ but no src/tables.py', r.stdout)

    def test_missing_design_and_directory_selection(self):
        r = run_tool(self.root, 'tables')
        self.assertEqual(r.returncode, 1)
        self.assertIn('t.s.g: no design: expected parametric/<design>/generator.toml', r.stdout)
        self.assertEqual(run_tool(self.root, 'tables', 'vendors/absent', '--check').stdout,
                         'tables match data/\n')
        self.package()
        self.assertEqual(run_tool(self.root, 'tables', str(self.root / self.gen), '--check').returncode, 0)
