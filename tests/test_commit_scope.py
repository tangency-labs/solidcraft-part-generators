"""Commit subjects are checked against the files and manifest in each revision."""
import tempfile
import unittest
from pathlib import Path
import toolrepo
from toolrepo import git, run_tool, write


class CommitScope(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        toolrepo.copy_tools(self.root, ['commit-scope'])
        git(self.root, 'init', '-b', 'main')
        self.folder = 'vendors/t/s/g'
        write(self.root, self.folder + '/generator.toml', 'id = "maker.series.part"\n')
        self.commit('Initial shared files')

    def commit(self, subject):
        git(self.root, 'add', '.')
        git(self.root, 'commit', '-m', subject)
        return git(self.root, 'rev-parse', 'HEAD').stdout.strip()

    def run_head(self):
        return run_tool(self.root, 'commit-scope', '--', 'HEAD^..HEAD')

    def test_all_dotted_prefixes_are_accepted(self):
        for n, prefix in enumerate(('maker', 'maker.series', 'maker.series.part')):
            write(self.root, self.folder + '/data.csv', str(n))
            self.commit(prefix + ': update')
            r = self.run_head()
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout, 'commit-scope: 1 single-generator commit(s) checked, 0 problem(s)\n')

    def test_wrong_prefix_and_missing_colon_report_subject_and_revision(self):
        for subject in ('makers: change', 'maker change', 't.s.g: change'):
            write(self.root, self.folder + '/data.csv', subject)
            sha = self.commit(subject)
            r = self.run_head()
            self.assertEqual(r.returncode, 1)
            self.assertIn(sha[:10] + ': touches only ' + self.folder + '/', r.stdout)
            self.assertIn('must start with `maker.series.part:`', r.stdout)
            self.assertIn('got: ' + repr(subject), r.stdout)

    def test_shared_files_and_multiple_generators_are_free_form(self):
        for extra in ('README.md', 'vendors/t/s/other/data.csv'):
            write(self.root, self.folder + '/data.csv', extra)
            write(self.root, extra, 'shared')
            self.commit('Free form')
            self.assertEqual(self.run_head().stdout,
                             'commit-scope: 0 single-generator commit(s) checked, 0 problem(s)\n')

    def test_deleted_generator_uses_parent_manifest(self):
        (self.root / self.folder / 'generator.toml').unlink()
        self.commit('maker: remove')
        self.assertEqual(self.run_head().returncode, 0)

    def test_missing_manifest_falls_back_to_path(self):
        write(self.root, 'vendors/new/series/part/file', 'x')
        self.commit('new.series: add')
        self.assertEqual(self.run_head().returncode, 0)
        # The initial commit also contains tools/, so only this later commit counts.
        self.assertIn('1 single-generator commit(s)', run_tool(self.root, 'commit-scope', 'HEAD').stdout)

    def test_root_commit_and_merge_commits(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        other = Path(tmp.name)
        toolrepo.copy_tools(other, ['commit-scope'])
        git(other, 'init', '-b', 'main')
        # Keep the copied tool untracked so the root commit touches one generator.
        write(other, 'vendors/t/s/g/generator.toml', 'id = "t.s.g"\n')
        git(other, 'add', 'vendors')
        git(other, 'commit', '-m', 'Wrong root subject')
        r = run_tool(other, 'commit-scope', 'HEAD')
        self.assertEqual(r.returncode, 1)
        self.assertIn('1 single-generator commit(s) checked, 1 problem(s)', r.stdout)
        git(self.root, 'checkout', '-b', 'side')
        write(self.root, self.folder + '/side', 'side')
        self.commit('maker: side')
        git(self.root, 'checkout', 'main')
        write(self.root, self.folder + '/main', 'main')
        self.commit('maker: main')
        git(self.root, 'merge', '--no-ff', 'side', '-m', 'Free merge subject')
        r = self.run_head()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('1 single-generator commit(s) checked, 0 problem(s)', r.stdout)

    def test_help_and_missing_revisions(self):
        for args in ((), ('--help',)):
            r = run_tool(self.root, 'commit-scope', *args)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('tools/commit-scope [--] REVS...', r.stderr)
