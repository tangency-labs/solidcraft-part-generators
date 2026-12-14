"""Enforce the lane's package limits without native model execution."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from vendors.hiwin.ag.guideway.src.package_audit import BASE, audit


class PackageLimitsTests(unittest.TestCase):
    def test_package_limits(self):
        self.assertEqual(audit(), [])

    def test_broken_references_and_limits_are_reported(self):
        scratch = Path(__file__).resolve().parents[1] / '.lane'
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as directory:
            base = Path(directory) / 'guideway'
            shutil.copytree(BASE, base, ignore=shutil.ignore_patterns('__pycache__'))
            recipe = next(base.glob('parametric/*/*.recipe.json'))
            content = json.loads(recipe.read_text())
            content['commands'].extend([
                {'command': 'solid.extrude', 'params': {'distance': 'missing_length'}},
                {'command': 'config.activate', 'params': {'row': 'missing_row'}},
                {'command': 'config.column', 'params': {'parameter': 'missing_column'}},
            ])
            recipe.write_text(json.dumps(content))
            (recipe.parent / 'oversized.txt').write_text('x' * (200 * 1024))
            (base / 'deep.rhai').write_text('fn f() {\n let a = ' + '(' * 9 + '1' + ')' * 9 + ';\n}')
            manifest = base / 'generator.toml'
            manifest.write_text(manifest.read_text().replace('shots = "shots"', 'shots = "absent"'))
            issues = '\n'.join(audit(base))
            for expected in ('missing_length', 'missing_row', 'missing_column',
                             '200 KiB', 'depth', 'missing module absent'):
                self.assertIn(expected, issues)


    def test_reserved_reader_names_and_inline_loops_are_rejected(self):
        scratch = Path(__file__).resolve().parents[1] / '.lane'
        with tempfile.TemporaryDirectory(dir=scratch) as directory:
            base = Path(directory) / 'guideway'
            shutil.copytree(BASE, base, ignore=shutil.ignore_patterns('__pycache__'))
            reader = base / 'invalid.rhai'
            reader.write_text('let thread = 1;\nlet row = #{default: 2};\n'
                              'if true { for i in 0..2 { } }\n')
            issues = '\n'.join(audit(base))
            for expected in ('reserved Rhai identifier thread',
                             'reserved Rhai identifier default',
                             'loop must start a line'):
                self.assertIn(expected, issues)
            reader.write_text('let thread_d = 1;\nlet row = #{flange: 2};\n'
                              'for i in 0..2 { }\n')
            self.assertEqual(audit(base), [])

    def test_check_entry_requires_top_level_measure_import(self):
        scratch = Path(__file__).resolve().parents[1] / '.lane'
        with tempfile.TemporaryDirectory(dir=scratch) as directory:
            base = Path(directory) / 'guideway'
            shutil.copytree(BASE, base, ignore=shutil.ignore_patterns('__pycache__'))
            checker = base / 'src/check.py'
            for source in ('from other import run_measure',
                           'def check():\n    from runtime.check import run_measure'):
                checker.write_text(source)
                self.assertIn('entry check: top-level run_measure import missing', audit(base))
            checker.write_text('from runtime.check import run_measure')
            self.assertEqual(audit(base), [])
