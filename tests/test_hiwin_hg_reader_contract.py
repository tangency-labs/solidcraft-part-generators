"""Exercise the host template and all table-driven auxiliary reader inputs."""
import json
from pathlib import Path
import tomllib
import unittest

from runtime.fieldtemplate import Template

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/hg/guideway'
DESIGN = ROOT / 'parametric/hg-guideway'


class ReaderContractTests(unittest.TestCase):
    def test_host_template_captures_every_valid_sample_and_grammar_case(self):
        manifest = tomllib.loads((DESIGN / 'generator.toml').read_text())
        template = Template.parse(manifest['template'][0]['pattern'],
                                  parameters=manifest['parameters'], choices={'series': manifest['parameters']['series']['values']})
        cases = [c['code'] for c in json.loads(
            (ROOT.parents[3] / 'tests/fixtures/hiwin-hg-grammar.json').read_text())['valid']]
        cases += [line.split('#')[0].strip() for line in (ROOT / 'codes.txt').read_text().splitlines()]
        for code in cases:
            if not code or code.startswith('!'):
                continue
            with self.subTest(code=code):
                self.assertEqual(template.match(code), {'series': code[:3], 'ordering_code': code[3:]})

    def test_all_auxiliary_outputs_are_exposed_for_insertion(self):
        manifest = tomllib.loads((DESIGN / 'generator.toml').read_text())
        for label in ('K1', 'K2', 'G', 'H2', 'H3'):
            self.assertIn('block0_' + label, manifest['parameters'])

    def test_mounting_cuts_follow_block_height_and_spacing_without_a_sketch(self):
        commands = json.loads((DESIGN / 'hg-guideway.recipe.json').read_text())['commands']
        for topology in ('blockS', 'blockF', 'setRS', 'setRF', 'setTS', 'setTF'):
            prefix = 'g' + topology + '_block0_MountingHoles'
            holes = [c['params'] for c in commands if c['params'].get('name', '').startswith(prefix)]
            self.assertEqual(len(holes), 4)
            self.assertEqual(len({tuple(h['base'][:2]) for h in holes}), 4)
            for h in holes:
                self.assertEqual(h['operation'], 'cut')
                self.assertEqual(h['targets'], ['g' + topology + '_Block1'])
                self.assertIn('block0_top', h['base'][2])
                self.assertEqual(h['diameter'], 'block_bore')
                self.assertIn('block0_spacing_c', h['base'][0])
                self.assertIn('block0_spacing_b', h['base'][1])
