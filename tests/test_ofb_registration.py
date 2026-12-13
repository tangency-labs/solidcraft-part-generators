"""Registered OFB routing must preserve independent ordering rules."""
import unittest
import tomllib

from runtime.fieldtemplate import Template
from pathlib import Path
from unittest.mock import patch

from runtime import model
from runtime import registry


class Registration(unittest.TestCase):
    def test_all_listed_codes(self):
        generator = registry.find('SHBZ10-12')
        self.assertEqual(generator.id, 'misumi.ofb.oil-free-bushing')
        for line in generator.codes():
            with self.subTest(code=line.code):
                if line.valid:
                    part = generator.parse(line.code)
                    self.assertEqual(part.code, line.code)
                    self.assertEqual(registry.find(line.code).id, generator.id)
                    self.assertTrue(generator.module('shots').views(part))
                else:
                    with self.assertRaises(ValueError):
                        generator.parse(line.code)

    def test_unsupported_geometries_are_explicit(self):
        generator = registry.find('MPTSZ10-20')
        for code in ('MPTSZ10-20', 'MPTNZ10-20', 'MDZB10-20'):
            with self.subTest(code=code):
                with self.assertRaisesRegex(ValueError, 'valid type, not modeled'):
                    generator.parse(code)

    def test_no_alterations(self):
        with self.assertRaisesRegex(ValueError, 'no ordering alterations'):
            registry.find('SHBZ10-12').parse('SHBZ10-12', tapping=True)


class InsertedBodyMeasurements(unittest.TestCase):
    def test_every_route_uses_registered_measurement_hook(self):
        generator = registry.find('SHBZ10-12')
        module = generator.module('part')
        for sample in generator.codes():
            if not sample.valid:
                continue
            code = sample.code
            with self.subTest(code=code):
                part = generator.parse(code)
                requests = []

                def measure(design, commands, out, name):
                    requests.extend(commands)
                    return [
                        {'bodies': []} if command['command'] == 'inspect.measure'
                        and not command['params'] else
                        {'faces': []} if command['command'] == 'model.faces' else
                        {'distance_mm': None}
                        for command in commands
                    ]

                with patch.object(module, 'run_measure', side_effect=measure) as hook:
                    rows = model.spec_check(generator, part, Path('unused.sc'),
                                            '.lane', 'InsertedBushing', code)
                    self.assertIs(module.run_measure, hook)
                self.assertTrue(rows.rows)
                self.assertEqual(hook.call_count, 1)
                self.assertTrue(requests)
                bodies = []

                def collect(value):
                    if isinstance(value, dict):
                        for key, item in value.items():
                            if key == 'body':
                                bodies.append(item)
                            collect(item)
                    elif isinstance(value, list):
                        for item in value:
                            collect(item)

                collect(requests)
                self.assertTrue(bodies)
                self.assertEqual(set(bodies), {'InsertedBushing'})
                # Missing native measurements still fail; the hook must not
                # turn absent geometry into successful catalog checks.
                self.assertTrue(any(row[0] is False for row in rows.rows))

    def test_hook_is_restored_after_measurement_error(self):
        generator = registry.find('SHBZ10-12')
        module = generator.module('part')
        with patch.object(module, 'run_measure', side_effect=RuntimeError('measurement failed')) as hook:
            with self.assertRaisesRegex(RuntimeError, 'measurement failed'):
                model.spec_check(generator, generator.parse('SHBZ10-12'),
                                 Path('unused.sc'), '.lane', 'InsertedBushing', 'SHBZ10-12')
            self.assertIs(module.run_measure, hook)


class AdditionalUSRefusals(unittest.TestCase):
    def test_known_types_have_registered_refusals(self):
        groups = {
            '451': ('MFMSC', 'MFMSC-S', 'MFKSC', 'MFKSC-S', 'MFNSC', 'MFNSC-S', 'MFMWC', 'MFMWC-S', 'MFKWC', 'MFKWC-S', 'MFNWC', 'MFNWC-S'),
            '452': ('MFMS', 'MFMS-S', 'MFKS', 'MFKS-S', 'MFNS', 'MFNS-S', 'MFMW', 'MFMW-S', 'MFKW', 'MFKW-S', 'MFNW', 'MFNW-S', 'MFML', 'MFML-S', 'MFKL', 'MFKL-S', 'MFMS-DS', 'MFNS-DS', 'MFMW-DS', 'MFNW-DS'),
            '453': ('MFIMSC', 'MFIMSC-S', 'MFIKSC', 'MFIKSC-S', 'MFINSC', 'MFINSC-S', 'MFIMWC', 'MFIMWC-S', 'MFIKWC', 'MFIKWC-S', 'MFINWC', 'MFINWC-S'),
            '454': ('MFIMS', 'MFIMS-S', 'MFIKS', 'MFIKS-S', 'MFINS', 'MFINS-S', 'MFIMW', 'MFIMW-S', 'MFIKW', 'MFIKW-S', 'MFINW', 'MFINW-S', 'MFIML', 'MFIML-S', 'MFIKL', 'MFIKL-S'),
            '455': ('MFCMW', 'MFCMW-S', 'MFCKW', 'MFCKW-S', 'MFCNW', 'MFCNW-S', 'MFST', 'MFST-S'),
            '456': ('MPBA', 'MPCA', 'MPRA', 'MPSA'),
            '457': ('MHCTS', 'MHCTS-S', 'MHCTW', 'MHCTW-S', 'MHCAS', 'MHCAS-S', 'MHCAW', 'MHCAW-S'),
            '458': ('MHUTS', 'MHUTS-S', 'MHUTW', 'MHUTW-S', 'MHUAS', 'MHUAS-S', 'MHUAW', 'MHUAW-S'),
            '459': ('SMZ', 'SMZF', 'SMZH', 'MHSR'),
            '444': ('MPBR', 'MPBRU', 'MPBP', 'MPBPU'),
            '445': ('MPFZ', 'MPFZU'),
            '448': ('MPIZ', 'MPITZ', 'MPCZ', 'MPCTZ', 'MPWZ', 'MPWTZ'),
            '450': ('SHTZ', 'SHTNZ', 'MPNT', 'MPNTW'),
        }
        for page, types in groups.items():
            for kind in types:
                code = kind + '10-20'
                with self.subTest(code=code):
                    generator = registry.find(code)
                    self.assertEqual(generator.id, 'misumi.ofb.oil-free-bushing')
                    with self.assertRaisesRegex(ValueError,
                            'valid type, not modeled.*p.' + page):
                        generator.parse(code)
                    for folder in (generator.dir / 'parametric').iterdir():
                        manifest = tomllib.loads((folder / 'generator.toml').read_text())
                        template = Template.parse(manifest['template'][0]['pattern'],
                            choices={key: value['values'] for key, value in manifest['parameters'].items()
                                     if value['type'] == 'choice'},
                            parameters=manifest['parameters'])
                        fields = template.match(code)
                        self.assertIsNotNone(fields)
                        self.assertEqual(fields['part_type'], kind)
                        script = (folder / 'generator.rhai').read_text()
                        self.assertIn('"' + kind + '"', script)
                        self.assertLess(script.index('valid type, not modeled'),
                                        script.index('table("sizes"'))
                    with self.assertRaisesRegex(ValueError, 'not sold on MISUMI US'):
                        generator.parse('E-' + code)
