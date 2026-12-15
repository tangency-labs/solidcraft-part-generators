"""Workshop source validation via --check never builds models or writes assets."""
import tempfile
import unittest
from pathlib import Path
import toolrepo
from toolrepo import run_tool, write


MANIFEST = '''format = "solidcraft-generator/2"
id = "test-part"
name = "Test part"
model = "part.sc"
[[template]]
pattern = "AB{n: int 1..9}"
'''


class Workshop(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        toolrepo.copy_tools(self.root, ['workshop'], runtime=True)
        write(self.root, 'library.toml', 'version = "1.2.3"\n')
        self.gen = 'vendors/t/s/g'
        write(self.root, self.gen + '/generator.toml', 'id = "t.s.g"\n')
        write(self.root, self.gen + '/codes.txt', 'AB1\n')
        write(self.root, self.gen + '/checks/0.57.0/AB1.txt', '1/1 passed\n')
        self.pkg = self.root / self.gen / 'parametric/part'
        write(self.pkg, 'generator.toml', MANIFEST)
        write(self.pkg, 'part.recipe.json', '{"commands": []}\n')

    def run_(self, *args):
        return run_tool(self.root, 'workshop', '--check', *args, SOURCE_DATE_EPOCH='315532800')

    def refused(self, message):
        r = self.run_()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn('workshop: ' + message, r.stderr)
        self.assertNotIn('Traceback', r.stderr)

    def test_source_without_model_is_valid_and_writes_nothing(self):
        r = self.run_('--tag', 'v1.2.3')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, '1 Workshop packages validated (1 models are built from their recipes when a release is packed)\n')
        self.assertFalse((self.pkg / 'part.sc').exists())
        self.assertFalse((self.root / 'dist').exists())

    def test_empty_or_ineligible_repository_checks_clean(self):
        (self.root / self.gen / 'checks/0.57.0/AB1.txt').unlink()
        # Even an invalid package is skipped below Checked.
        write(self.pkg, 'generator.toml', 'invalid')
        r = self.run_()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith('0 Workshop packages validated'))

    def test_tag_mismatch(self):
        r = self.run_('--tag', 'v9.0.0')
        self.assertEqual(r.returncode, 1)
        self.assertIn('workshop: tag does not match library version', r.stderr)

    def test_recipe_is_required(self):
        (self.pkg / 'part.recipe.json').unlink()
        self.refused('missing or escaping package file: part.recipe.json')

    def test_manifest_errors(self):
        for old, new, message in (
            ('solidcraft-generator/2', 'solidcraft-generator/1', 'wrong format'),
            ('test-part', 'Bad ID', 'invalid id'),
            ('part.sc', '../part.sc', 'unsafe package path'),
            ('part.sc', 'part.json', 'the model is a SolidCraft design'),
        ):
            with self.subTest(message=message):
                write(self.pkg, 'generator.toml', MANIFEST.replace(old, new))
                self.refused(message)
        write(self.pkg, 'generator.toml', 'unknown = true\n' + MANIFEST)
        self.refused('unknown manifest field')

    def test_table_validation(self):
        for data, message in (
            ('id,id\nA,1\n', 'invalid table header'),
            ('id,value\nA\n', 'table width'),
            ('id\nA\na\n', 'duplicate or empty table key'),
            ('id\n \n', 'duplicate or empty table key'),
            ('', 'table row limit'),
        ):
            with self.subTest(message=message, data=data):
                write(self.pkg, 'tables/parts.csv', data)
                self.refused(message)
        write(self.pkg, 'tables/parts.csv', 'id,value\nA,"a,b"\n')
        self.assertEqual(self.run_().returncode, 0)

    def test_duplicate_package_id(self):
        other = self.pkg.parent / 'other'
        write(other, 'generator.toml', MANIFEST)
        write(other, 'part.recipe.json', '{}')
        self.refused('duplicate package id')

    def test_parameter_range_and_extension_fields(self):
        write(self.pkg, 'generator.toml', 'x-note = "allowed"\n' + MANIFEST)
        self.assertEqual(self.run_().returncode, 0)
        write(self.pkg, 'generator.toml', MANIFEST + '\n[parameters.n]\ntype = "int"\nmin = 9\nmax = 1\n')
        self.refused('invalid range')

    def test_template_without_ordering_code_prefix_is_refused(self):
        for pattern in ("{n: int 1..9}", "[-AB]{n: int 1..9}"):
            with self.subTest(pattern=pattern):
                write(self.pkg, 'generator.toml', MANIFEST + '\n[[template]]\npattern = "' + pattern + '"\n')
                self.refused(f"package test-part template 2 {pattern!r}: "
                             "must yield non-empty ordering-code prefixes")
                self.assertFalse((self.root / 'dist').exists())
                self.assertFalse((self.pkg / 'part.sc').exists())
