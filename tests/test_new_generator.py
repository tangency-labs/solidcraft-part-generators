"""The contributor scaffold parses, refuses unsafe paths, and has predictable lint failures."""
import json
from pathlib import Path
import tempfile
import tomllib
import unittest

from toolrepo import REPO, copy_tools, run_tool, write
from runtime.schema import validate


class NewGenerator(unittest.TestCase):
    def setUp(self):
        scratch = REPO / '.lane'
        scratch.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        copy_tools(self.root, ['new-generator', 'lint'], runtime=True)
        write(self.root, 'vendors/example/vendor.toml', 'name = "Example"\n')

    def test_scaffold(self):
        result = run_tool(self.root, 'new-generator', 'example/series/family')
        self.assertEqual(result.returncode, 0, result.stderr)
        folder = self.root / 'vendors/example/series/family'
        manifest = tomllib.loads((folder / 'generator.toml').read_text())
        schema = json.loads((REPO / 'schema/generator.schema.json').read_text())
        self.assertEqual(validate(manifest, schema), [])
        self.assertEqual(manifest['id'], 'example.series.family')
        for path in folder.rglob('*.toml'):
            tomllib.loads(path.read_text())
        for path in folder.rglob('*.py'):
            compile(path.read_text(), str(path), 'exec')
        self.assertTrue((folder / 'parametric/example.series.family/tables').is_dir())
        lint = run_tool(self.root, 'lint', GIT_CEILING_DIRECTORIES=str(self.root.parent))
        self.assertEqual(lint.returncode, 1, lint.stderr)
        problems = [line.removeprefix('LINT  ') for line in lint.stdout.splitlines() if line.startswith('LINT  ')]
        base = 'vendors/example/series/family'
        self.assertEqual(problems, [
            f'{base}/codes.txt: cannot compare codes: a design has no [[template]] entry',
            f'{base}: missing PROVENANCE.md',
            f'{base}: missing preview.png',
            f'{base}: missing checks/',
            f'{base}: review.toml has no [[holes]]: the second reader counts the holes on the page (runtime/holes.py says how)',
            f'{base}/parametric/example.series.family: no recipe example.series.family.recipe.json (the source the model is built from)',
        ])
        import subprocess
        result = subprocess.run(['python3', '-m', 'unittest', 'discover', '-s', str(folder), '-p', 'test_*.py'],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        again = run_tool(self.root, 'new-generator', 'example/series/family')
        self.assertNotEqual(again.returncode, 0)
        self.assertIn('already exists', again.stderr)
        self.assertEqual(tomllib.loads((folder / 'generator.toml').read_text()), manifest)

    def test_invalid_ids_and_unknown_vendor(self):
        for identifier in ['example/s', '../s/f', 'example/../f', '/example/s/f',
                           'Example/s/f', 'example/s/f/x', 'example/s/f.sc',
                           'example//f', 'example/s/f\\x', 'example/-s/f']:
            with self.subTest(identifier=identifier):
                result = run_tool(self.root, 'new-generator', identifier)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('expected a lowercase', result.stderr)
        result = run_tool(self.root, 'new-generator', 'unknown/s/f')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('vendor.toml first', result.stderr)
        self.assertFalse((self.root / 'vendors/unknown').exists())

    def test_existing_folder_even_without_manifest(self):
        folder = self.root / 'vendors/example/s/f'
        folder.mkdir(parents=True)
        write(folder, 'keep.txt', 'keep\n')
        result = run_tool(self.root, 'new-generator', 'example/s/f')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(list(folder.iterdir()), [folder / 'keep.txt'])
