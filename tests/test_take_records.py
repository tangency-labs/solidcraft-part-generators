"""Artifact imports validate the whole batch before replacing records."""
import tempfile
import unittest
from pathlib import Path

from toolrepo import copy_tools, run_tool, write


class TakeRecordsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        copy_tools(self.root, ['take-records'])
        for tool in ('provenance', 'build-index'):
            write(self.root, 'tools/' + tool,
                  "import sys\nfrom pathlib import Path\nPath('" + tool + ".ran').write_text('\\n'.join(sys.argv[1:]))\n")
        self.gen = 'vendors/t/s/g'
        write(self.root, self.gen + '/generator.toml', 'id = "t.s.g"\n')
        self.art = 'artifacts/spec-checks-sc-1.2.3/t/s/g/checks/1.2.3/'
        write(self.root, self.art + 'A.txt', 'PASS length\n')

    def run_import(self, *args):
        return run_tool(self.root, 'take-records', 'artifacts', *args)

    def test_mirror_and_regenerate(self):
        base = self.gen + '/checks/1.2.3/'
        write(self.root, base + 'OLD.txt', 'PASS\n')
        write(self.root, base + 'A.txt', 'PASS old\n')
        write(self.root, self.art + 'B.txt', 'PASS new\n')
        write(self.root, self.art + '_invalid.txt', 'BAD\trefused\n')
        write(self.root, self.gen + '/checks/1.0.0/KEEP.txt', 'PASS\n')
        result = self.run_import()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('codes added 1, removed 1, changed 1', result.stdout)
        self.assertEqual({p.name for p in (self.root / base).iterdir()}, {'A.txt', 'B.txt', '_invalid.txt'})
        self.assertEqual((self.root / base / 'A.txt').read_text(), 'PASS length\n')
        for tool in ('provenance', 'build-index'):
            self.assertTrue((self.root / (tool + '.ran')).exists())
        self.assertTrue((self.root / self.gen / 'checks/1.0.0/KEEP.txt').exists())

    def test_multiple_generators_versions_and_empty_mirror(self):
        write(self.root, 'vendors/u/s/g/generator.toml', 'id = "u.s.g"\n')
        write(self.root, 'artifacts/spec-checks-sc-2.0.0/u/s/g/checks/2.0.0/B.txt', 'PASS\n')
        (self.root / 'artifacts/spec-checks-sc-2.0.0/t/s/g/checks/2.0.0').mkdir(parents=True)
        write(self.root, self.gen + '/checks/2.0.0/STALE.txt', 'PASS\n')
        result = self.run_import()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list((self.root / self.gen / 'checks/2.0.0').iterdir()), [])
        self.assertTrue((self.root / 'vendors/u/s/g/checks/2.0.0/B.txt').exists())
        self.assertTrue((self.root / self.gen / 'checks/1.2.3/A.txt').exists())

    def test_fail_requires_override(self):
        write(self.root, self.art + 'A.txt', '  FAIL length\n')
        self.assertNotEqual(self.run_import().returncode, 0)
        self.assertFalse((self.root / self.gen / 'checks').exists())
        self.assertEqual(self.run_import('--allow-fail').returncode, 0)

    def test_reject_unsafe_batch(self):
        for rel, content in [
            ('t/s/unknown/checks/1.2.3/B.txt', 'PASS'),
            ('t/s/g/data/B.txt', 'PASS'),
            ('t/s/g/checks/1.2.3/model.sc', 'model'),
            ('t/s/g/checks/9.0.0/B.txt', 'PASS'),
        ]:
            with self.subTest(rel=rel):
                # Separate artifact roots keep each rejection independent.
                artifact = self.root / ('batch' + str(len(rel))) / 'spec-checks-sc-1.2.3'
                write(artifact, rel, content)
                result = run_tool(self.root, 'take-records', str(artifact.parent))
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((self.root / self.gen / 'checks').exists())

    def test_source_and_destination_symlinks(self):
        source = self.root / self.art / 'link.txt'
        source.symlink_to(self.root / self.art / 'A.txt')
        self.assertNotEqual(self.run_import().returncode, 0)
        # An independent clean artifact also refuses a linked destination ancestor.
        clean = self.root / 'clean/spec-checks-sc-1.2.3'
        write(clean, 't/s/g/checks/1.2.3/A.txt', 'PASS\n')
        (self.root / 'elsewhere').mkdir()
        (self.root / self.gen / 'checks').symlink_to(self.root / 'elsewhere', target_is_directory=True)
        self.assertNotEqual(run_tool(self.root, 'take-records', str(clean)).returncode, 0)
        self.assertEqual(list((self.root / 'elsewhere').iterdir()), [])

    def test_all_validated_before_writes(self):
        write(self.root, 'artifacts/spec-checks-sc-2.0.0/t/s/unknown/checks/2.0.0/A.txt', 'PASS\n')
        self.assertNotEqual(self.run_import().returncode, 0)
        self.assertFalse((self.root / self.gen / 'checks').exists())

    def test_only_id_or_path_preserves_other_generator(self):
        for selector in ('t.s.g', self.gen):
            with self.subTest(selector=selector):
                write(self.root, 'vendors/u/s/g/generator.toml', 'id = "u.s.g"\n')
                write(self.root, 'artifacts/spec-checks-sc-1.2.3/u/s/g/checks/1.2.3/B.txt',
                      'FAIL skipped\n')
                preserved = {
                    'vendors/u/s/g/checks/1.2.3/B.txt': 'PASS old\n',
                    'vendors/u/s/g/PROVENANCE.md': 'old provenance\n',
                }
                for name, content in preserved.items():
                    write(self.root, name, content)
                result = self.run_import('--only', selector)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('skipped u.s.g / 1.2.3', result.stdout)
                self.assertEqual((self.root / 'provenance.ran').read_text(),
                                 str(self.root / self.gen))
                self.assertEqual((self.root / 'build-index.ran').read_text(),
                                 '--only\nt.s.g')
                self.assertEqual((self.root / self.gen / 'checks/1.2.3/A.txt').read_text(),
                                 'PASS length\n')
                for name, content in preserved.items():
                    self.assertEqual((self.root / name).read_bytes(), content.encode())

    def test_unknown_selector_refuses_before_writes(self):
        result = self.run_import('--only', 't.s.g', '--only', 'unknown.id')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unknown generator for --only: unknown.id', result.stderr)
        self.assertFalse((self.root / self.gen / 'checks').exists())
        self.assertFalse((self.root / 'provenance.ran').exists())

    def test_repeated_only_imports_both(self):
        write(self.root, 'vendors/u/s/g/generator.toml', 'id = "u.s.g"\n')
        write(self.root, 'artifacts/spec-checks-sc-1.2.3/u/s/g/checks/1.2.3/B.txt', 'PASS\n')
        result = self.run_import('--only', 't.s.g', '--only', 'vendors/u/s/g')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / 'vendors/u/s/g/checks/1.2.3/B.txt').exists())

    def test_parts_of_one_version_are_imported_together(self):
        write(self.root, 'vendors/u/s/g/generator.toml', 'id = "u.s.g"\n')
        write(self.root, 'parts/spec-checks-sc-1.2.3-part1/t/s/g/checks/1.2.3/A.txt', 'PASS\n')
        write(self.root, 'parts/spec-checks-sc-1.2.3-part2/u/s/g/checks/1.2.3/B.txt', 'PASS\n')
        result = run_tool(self.root, 'take-records', 'parts')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / self.gen / 'checks/1.2.3/A.txt').exists())
        self.assertTrue((self.root / 'vendors/u/s/g/checks/1.2.3/B.txt').exists())

    def test_a_generator_in_two_parts_is_refused(self):
        for part in ('part1', 'part2'):
            write(self.root, f'parts/spec-checks-sc-1.2.3-{part}/t/s/g/checks/1.2.3/A.txt', 'PASS\n')
        result = run_tool(self.root, 'take-records', 'parts')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('duplicate generator/version', result.stderr)

    def test_only_with_nothing_to_import_refuses_without_regenerating(self):
        write(self.root, 'vendors/u/s/g/generator.toml', 'id = "u.s.g"\n')
        result = self.run_import('--only', 'u.s.g')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('no generator records found', result.stderr)
        self.assertFalse((self.root / 'provenance.ran').exists())
        self.assertFalse((self.root / 'build-index.ran').exists())
        self.assertFalse((self.root / self.gen / 'checks').exists())

