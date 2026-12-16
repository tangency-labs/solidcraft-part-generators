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
                  "from pathlib import Path\nPath('" + tool + ".ran').write_text('yes')\n")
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
