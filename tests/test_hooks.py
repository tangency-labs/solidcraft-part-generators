"""Exercise the push hook as a script and through Git, using only local repositories."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import toolrepo
from toolrepo import git, write

ZERO = '0' * 40
FOLDER = 'vendors/maker/series/part'


class PrePush(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'work'
        self.root.mkdir()
        self.remote = Path(tmp.name) / 'remote.git'
        git(self.root, 'init', '-q', '-b', 'main')
        git(self.root, 'init', '-q', '--bare', str(self.remote))
        toolrepo.copy_tools(self.root, ['lint', 'privacy', 'commit-scope'], runtime=True)
        hook = self.root / 'tools/hooks/pre-push'
        hook.parent.mkdir()
        shutil.copy2(toolrepo.REPO / 'tools/hooks/pre-push', hook)
        git(self.root, 'config', 'core.hooksPath', 'tools/hooks')
        git(self.root, 'remote', 'add', 'origin', str(self.remote))
        self.base = self.commit('Initial shared files', 'README.md', 'Catalogue\n')

    def commit(self, subject, path='README.md', content='Updated catalogue\n', **extra):
        write(self.root, path, content)
        git(self.root, 'add', '.')
        git(self.root, 'commit', '-q', '-m', subject, **extra)
        return git(self.root, 'rev-parse', 'HEAD').stdout.strip()

    def push(self, *refs):
        return git(self.root, 'push', 'origin', *(refs or ('main',)), check=False)

    def remote_sha(self, ref='main'):
        return git(self.remote, 'rev-parse', '--verify', 'refs/heads/' + ref, check=False)

    def rejected(self, result, message):
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(message, result.stdout + result.stderr)

    def script(self, records):
        return subprocess.run([str(self.root / 'tools/hooks/pre-push'), 'origin', str(self.remote)],
                              input=records, text=True, capture_output=True, cwd=self.root, env=toolrepo.env())

    def test_clean_new_branch_update_and_deletion(self):
        r = self.push()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.remote_sha().stdout.strip(), self.base)
        head = self.commit('Update shared documentation')
        r = self.push()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.remote_sha().stdout.strip(), head)
        git(self.remote, 'config', 'receive.denyDeleteCurrent', 'ignore')
        r = self.push(':main')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotEqual(self.remote_sha().returncode, 0)

    def test_lint_blocks_even_uncommitted_files(self):
        write(self.root, 'drawing.step', 'forbidden geometry\n')
        self.rejected(self.push(), 'pre-push: tools/lint refused')
        self.assertIn('drawing.step: vendor CAD / geometry file', self.push().stdout)
        self.assertNotEqual(self.remote_sha().returncode, 0)

    def test_private_message_and_author_block_committed_history(self):
        for extra, subject, message in (
            ({}, 'Document ' + '/ho' + 'me/alice/work', 'commit message has personal path or address'),
            ({'GIT_AUTHOR_EMAIL': 'person@example.org'}, 'Update docs', 'not a GitHub noreply address'),
        ):
            with self.subTest(message=message):
                git(self.root, 'reset', '--hard', self.base)
                self.commit(subject, **extra)
                r = self.push()
                self.rejected(r, message)
                self.assertIn('pre-push: refused', r.stdout)
                self.assertNotEqual(self.remote_sha().returncode, 0)

    def test_generator_subject_blocked_then_accepted(self):
        self.commit('Wrong subject', FOLDER + '/notes.txt', 'Catalogue\n')
        r = self.push()
        self.rejected(r, 'must start with `maker.series.part:`')
        self.assertIn("got: 'Wrong subject'", r.stdout)
        git(self.root, 'commit', '--amend', '-q', '-m', 'maker.series: update')
        r = self.push()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_update_checks_only_new_commits(self):
        self.commit('Historical ' + '/ho' + 'me/alice/work')
        r = git(self.root, '-c', 'core.hooksPath=/dev/null', 'push', 'origin', 'main')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.commit('Clean update', content='Clean revision\n')
        r = self.push()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_multiple_refs_rejects_bad_second_branch(self):
        git(self.root, 'branch', 'clean')
        self.commit('Wrong subject', FOLDER + '/notes.txt', 'Catalogue\n')
        self.rejected(self.push('clean', 'main'), 'pre-push: refused')
        self.assertNotEqual(self.remote_sha('clean').returncode, 0)
        self.assertNotEqual(self.remote_sha().returncode, 0)

    def stub(self, name, body):
        p = write(self.root, 'tools/' + name, '#!/bin/sh\n' + body)
        p.chmod(0o755)

    def test_script_ranges_deletions_and_silent_success(self):
        self.stub('lint', 'exit 0\n')
        for name in ('privacy', 'commit-scope'):
            self.stub(name, 'printf "%s\\n" "$*" >> calls\n')
        records = (f'refs/heads/main {self.base} refs/heads/main {ZERO}\n'
                   f'refs/heads/old {ZERO} refs/heads/old {self.base}\n'
                   f'refs/heads/topic {self.base} refs/heads/topic {"1" * 40}\n')
        r = self.script(records)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, '', ''))
        self.assertEqual((self.root / 'calls').read_text().splitlines(), [
            f'-- {self.base} --not --remotes', f'-- {self.base} --not --remotes',
            f'-- {"1" * 40}..{self.base}', f'-- {"1" * 40}..{self.base}'])

    def test_script_empty_input_still_runs_lint(self):
        self.stub('lint', 'echo lint-diagnostic\nexit 1\n')
        self.stub('privacy', 'echo unexpected\nexit 1\n')
        r = self.script('')
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout, 'lint-diagnostic\npre-push: tools/lint refused\n')

    def test_script_reports_failures_and_stops_before_next_tool(self):
        for failing in ('privacy', 'commit-scope'):
            with self.subTest(failing=failing):
                self.stub('lint', 'exit 0\n')
                self.stub('privacy', 'exit 0\n')
                self.stub('commit-scope', 'echo unexpected\nexit 1\n')
                self.stub(failing, 'echo diagnostic\nexit 1\n')
                r = self.script(f'refs/heads/main {self.base} refs/heads/main {ZERO}\n')
                self.assertEqual(r.returncode, 1)
                self.assertEqual(r.stdout, 'diagnostic\npre-push: refused\n')
                self.assertEqual(r.stderr, '')


if __name__ == '__main__':
    unittest.main()
