"""Workshop source validation via --check never builds models or writes assets."""
import tempfile
import tomllib
import unittest
import zipfile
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

    def test_design_ids_are_unique_in_the_library(self):
        """Two families once shared "support-unit"; the clash showed only when both were in one tree. New ids start with the series."""
        where = {}
        for path in sorted(Path(__file__).resolve().parents[1].glob('vendors/*/*/*/parametric/*/generator.toml')):
            where.setdefault(tomllib.loads(path.read_text())['id'], []).append(path.parts[-5])
        self.assertEqual({k: v for k, v in where.items() if len(v) > 1}, {})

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

    def test_parameter_count(self):
        for count in (64, 65):
            write(self.pkg, 'generator.toml', MANIFEST + ''.join(
                f'\n[parameters.p{i}]\ntype = "text"\n' for i in range(count)))
            if count == 64:
                self.assertEqual(self.run_().returncode, 0)
            else:
                self.refused('parameter count')

    def test_package_extensions(self):
        for name in ('unexpected.exe', 'notes/file.py'):
            with self.subTest(name=name):
                p = write(self.pkg, name, 'unexpected')
                self.refused('invalid package extension: ' + name)
                p.unlink()

    def test_build_stamp_is_allowed(self):
        # runtime/model.py leaves it beside a built model; only there, and package_files() never lists it
        write(self.pkg, '.model-stamp', 'stamp')
        r = self.run_()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        write(self.pkg, 'notes/.model-stamp', 'stamp')
        self.refused('invalid package extension: notes/.model-stamp')

    def test_script_extension(self):
        write(self.pkg, 'generator.toml', 'script = "reader.md"\n' + MANIFEST)
        write(self.pkg, 'reader.md', '// script')
        # Allowed note extension, but not a forbidden package extension.
        self.assertEqual(self.run_().returncode, 0)
        write(self.pkg, 'generator.toml', 'script = "reader.py"\n' + MANIFEST)
        write(self.pkg, 'reader.py', '// script')
        self.refused('invalid package extension: reader.py')

    def test_symbolic_links(self):
        for name, target in (('generator.rhai', 'reader.md'),
                             ('tables', 'real_tables'),
                             ('dangling.md', 'absent'),
                             ('notes.md', 'reader.md')):
            with self.subTest(name=name):
                write(self.pkg, 'reader.md', '// reader')
                write(self.pkg, 'real_tables/parts.csv', 'id\nA\n')
                link = self.pkg / name
                link.symlink_to(target)
                self.refused('symbolic link in package: ' + name)
                link.unlink()

    def test_existing_limits(self):
        for extra, message in (
            ('\n' + '\n'.join(f'[rows.r{i}]' for i in range(5001)), 'row count'),
            ('\n[parameters.n]\ntype = "bool"\n', 'invalid parameter type'),
            ('\n[parameters.n]\ntype = "text"\nmax = 129\n', 'invalid text length'),
        ):
            with self.subTest(message=message):
                write(self.pkg, 'generator.toml', MANIFEST + extra)
                self.refused(message)
        write(self.pkg, 'generator.toml', MANIFEST.replace('test-part', 'ab'))
        self.refused('invalid id')
        write(self.pkg, 'generator.toml', MANIFEST)
        p = write(self.pkg, 'tables/bad-name.csv', 'id\nA\n')
        self.refused('invalid table name')
        p.unlink()

    def test_file_size_limits(self):
        for name, limit in (('generator.toml', 256 * 1024),
                            ('generator.rhai', 32 * 1024),
                            ('tables/parts.csv', 256 * 1024)):
            with self.subTest(name=name):
                base = MANIFEST if name == 'generator.toml' else '// reader\n' if name.endswith('.rhai') else 'id\n'
                data = base + ('#' if name.endswith('.toml') else '')
                data += ' ' * (limit - len(data))
                write(self.pkg, name, data + ' ')
                self.refused('file size limit: ' + name)
                if name != 'generator.toml':
                    (self.pkg / name).unlink()
                write(self.pkg, 'generator.toml', MANIFEST)

    def test_a_package_adds_only_its_zip_to_the_release(self):
        """A GitHub release holds at most 1000 files: listings and checksums of all packages share one file each."""
        import hashlib
        import importlib.machinery
        import importlib.util
        import json
        from types import SimpleNamespace
        from unittest.mock import patch
        loader = importlib.machinery.SourceFileLoader('workshop_index', str(self.root / 'tools/workshop'))
        spec = importlib.util.spec_from_loader('workshop_index', loader)
        workshop = importlib.util.module_from_spec(spec)
        loader.exec_module(workshop)
        g = SimpleNamespace(manifest={'version': '0.1.0', 'declares': {'matches': [{'pattern': '^AB'}]}},
                            codes=lambda: [SimpleNamespace(code='AB1', valid=True)])
        lib = {'version': '1.2.3', 'repo': 'o/r', 'publisher': 'o', 'license': 'MIT', 'homepage': '', 'tags': []}
        out = self.root / 'dist/workshop'
        with patch.object(workshop, 'package_files', side_effect=[({'id': i, 'name': i}, {'part.sc': i.encode()}) for i in ('ab', 'cd')]), \
                patch.multiple(workshop.provenance, sources=lambda g: {}, badge=lambda g: ('Checked', ''), sources_hash=lambda g: 'x'):
            workshop.write_index(out, [workshop.build(g, self.pkg, out, lib, 0) for _ in range(2)])
        zips = ['ab-0.1.0.zip', 'cd-0.1.0.zip']
        self.assertEqual(sorted(p.name for p in out.iterdir()), sorted(['SHA256SUMS', 'index.json', *zips]))
        digests = [hashlib.sha256((out / z).read_bytes()).hexdigest() for z in zips]
        self.assertEqual((out / 'SHA256SUMS').read_text(), ''.join(f'{d}  {z}\n' for d, z in zip(digests, zips)))
        listed = json.loads((out / 'index.json').read_text())['generators']
        self.assertEqual([(x['release']['asset'], x['release']['sha256']) for x in listed], list(zip(zips, digests)))

    def test_release_package_files_checks_sources_and_limits(self):
        import importlib.machinery
        import importlib.util
        from types import SimpleNamespace
        from unittest.mock import patch
        loader = importlib.machinery.SourceFileLoader('workshop_limits', str(self.root / 'tools/workshop'))
        spec = importlib.util.spec_from_loader('workshop_limits', loader)
        workshop = importlib.util.module_from_spec(spec)
        loader.exec_module(workshop)
        g = SimpleNamespace(dir=self.root / self.gen)
        write(self.pkg, 'part.sc', 'test model placeholder')
        write(g.dir, 'sources.toml', '')
        with patch.object(workshop.provenance, 'render', return_value='Notes'):
            m, files = workshop.package_files(g, self.pkg)
            self.assertNotIn('part.recipe.json', files)
            self.assertIn('part.sc', files)
            write(self.pkg, 'generator.toml', MANIFEST + ''.join(
                f'\n[parameters.p{i}]\ntype = "text"\n' for i in range(65)))
            with self.assertRaisesRegex(ValueError, 'parameter count'):
                workshop.package_files(g, self.pkg)
            write(self.pkg, 'generator.toml', MANIFEST)
            write(g.dir, 'data/real.csv', 'id\nA\n')
            (g.dir / 'data/link.csv').symlink_to('real.csv')
            with self.assertRaisesRegex(ValueError, 'symbolic link'):
                workshop.package_files(g, self.pkg)
            (g.dir / 'data/link.csv').unlink()
            (g.dir / 'sources.toml').unlink()
            (g.dir / 'sources.toml').symlink_to('data/real.csv')
            with self.assertRaisesRegex(ValueError, 'symbolic link'):
                workshop.package_files(g, self.pkg)

    def test_template_without_ordering_code_prefix_is_refused(self):
        for pattern in ("{n: int 1..9}", "[-AB]{n: int 1..9}"):
            with self.subTest(pattern=pattern):
                write(self.pkg, 'generator.toml', MANIFEST + '\n[[template]]\npattern = "' + pattern + '"\n')
                self.refused(f"package test-part template 2 {pattern!r}: "
                             "must yield non-empty ordering-code prefixes")
                self.assertFalse((self.root / 'dist').exists())
                self.assertFalse((self.pkg / 'part.sc').exists())
