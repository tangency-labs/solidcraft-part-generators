"""Keep the in-process tool harness consistent with script execution."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import toolrepo


class ToolHarness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        # Both tests only read this repository; build it once for the class.
        toolrepo.write(cls.root, 'tools/probe', '''import os, sys
print(sys.argv[1:])
print(os.environ.get('PROBE_VALUE'))
if '--error' in sys.argv:
    raise ValueError('probe failure')
sys.exit(3)
''')

    def compare(self, *args):
        direct = toolrepo.run_tool(self.root, 'probe', *args, PROBE_VALUE='value')
        process = subprocess.run([sys.executable, str(self.root / 'tools/probe'), *args],
                                 cwd=self.root, env=toolrepo.env(PROBE_VALUE='value'),
                                 capture_output=True, text=True)
        self.assertEqual(direct.returncode, process.returncode)
        self.assertEqual(direct.stdout, process.stdout)
        return direct, process

    def test_arguments_environment_and_exit(self):
        direct, process = self.compare('one', 'two words')
        self.assertEqual(direct.stderr, process.stderr)

    def test_unhandled_exception(self):
        direct, process = self.compare('--error')
        self.assertIn('ValueError: probe failure', direct.stderr)
        self.assertIn('ValueError: probe failure', process.stderr)
