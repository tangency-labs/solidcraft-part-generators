"""Proof orchestration with the SolidCraft boundary mocked."""
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from runtime.proof import build


class Build(unittest.TestCase):
    def test_spec_rows_preserves_checker_rows_and_part(self):
        part = object()
        gen = Mock()
        gen.parse.return_value = part
        with patch.object(build.model, 'spec_check', return_value=types.SimpleNamespace(
                rows=[(True, 'width', 10, 10, .01, 'catalogue', '')])) as check:
            rows, result = build.spec_rows(gen, 'ABC', Path('host.sc'), Path('out'), 'Body')
        self.assertIs(result, part)
        gen.parse.assert_called_once_with('ABC')
        check.assert_called_once_with(gen, part, Path('host.sc'), Path('out'), 'Body', 'ABC')
        self.assertEqual(rows, [[True, 'width', 10, 10, .01, 'catalogue', '']])

    def test_build_records_inserted_body_and_geometry(self):
        gen = Mock(manifest={'id': 'example.part', 'version': '2'})
        gen.module.return_value = types.SimpleNamespace()         # a proof hook without records()
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'proof'
            host = Path(folder) / 'host.sc'
            gen.insert.return_value = (host, {'design': 'profile'})
            measure = {'bodies': [{'name': 'Inserted'}]}
            with patch.object(build.registry, 'find', return_value=gen), \
                 patch.object(build, 'run_measure', side_effect=[[measure], ['edges', 'faces', 'props', 'meta']]) as run, \
                 patch.object(build, 'spec_rows', return_value=([[True, 'width']], object())) as spec, \
                 patch.object(build.model, 'package_dirs', return_value=[Path('parametric/profile')]), \
                 patch.object(build.subprocess, 'run', return_value=types.SimpleNamespace(stdout=' v1\n')):
                result = build.build('ABC', out)
            gen.insert.assert_called_once_with('ABC', out, 'host')
            spec.assert_called_once_with(gen, 'ABC', host, out, 'Inserted')
            self.assertEqual(run.call_args_list[0].args[1], [{'command': 'inspect.measure', 'params': {}}])
            self.assertEqual(run.call_args_list[1].args[1][0],
                             {'command': 'model.edges', 'params': {'body': 'Inserted'}})
            for key, expected in dict(code='ABC', generator='example.part', generator_version='2',
                                      solidcraft='v1', body='Inserted', designs=['profile'],
                                      edges='edges', faces='faces', properties='props', document_metadata='meta').items():
                self.assertEqual(result[key], expected)
            self.assertEqual(json.loads((out / 'build.json').read_text()), result)

    def test_extra_commands_come_from_the_hook(self):
        asked = {'threads': {'command': 'model.threads', 'params': {}}}
        gen = Mock(pkg='vendors.a.b.c.src')
        gen.module.return_value = types.SimpleNamespace(records=lambda code: asked)
        self.assertEqual(build.extra_commands(gen, 'ABC'), asked)
        gen.module.side_effect = ModuleNotFoundError(name='vendors.a.b.c.src.proof')
        self.assertEqual(build.extra_commands(gen, 'ABC'), {})    # a generator without a proof hook can still be built
        gen.module.side_effect = ModuleNotFoundError(name='numpy')
        with self.assertRaises(ModuleNotFoundError):
            build.extra_commands(gen, 'ABC')

    def test_shots_names_cameras_and_failure_message(self):
        gen = Mock()
        gen.module.return_value.views.return_value = [('', {'eye': [1, 2, 3]}), ('end', {})]
        with patch.object(build.registry, 'find', return_value=gen), \
             patch.object(build.subprocess, 'run', return_value=types.SimpleNamespace(returncode=0)) as run:
            self.assertEqual(build.shots('ABC', Path('host.sc'), Path('out'), 640, 480),
                             ['shot-part.png', 'shot-end.png'])
            args = run.call_args_list[0].args[0]
            self.assertEqual(args[1:10], ['snapshot', '--in', 'host.sc', '--out', 'out/shot-part.png',
                                        '--width', '640', '--height', '480'])
            self.assertEqual(json.loads(args[-1]), {'eye': [1, 2, 3]})
        with patch.object(build.registry, 'find', return_value=gen), \
             patch.object(build.subprocess, 'run', return_value=types.SimpleNamespace(
                 returncode=1, stderr='', stdout='renderer failed')):
            with self.assertRaisesRegex(SystemExit, "snapshot failed for view '': renderer failed"):
                build.shots('ABC', Path('host.sc'), Path('out'))


if __name__ == '__main__':
    unittest.main()
