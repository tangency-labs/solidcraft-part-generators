"""Economy codes stay outside every design prefix."""
from pathlib import Path
import tomllib
import unittest
from runtime.fieldtemplate import Template
from vendors.misumi.scs.collar.src.migration import MIGRATION, refusal

class EconomyRouting(unittest.TestCase):
    def test_economy_codes_are_checker_refusals_only(self):
        root = Path(__file__).resolve().parents[1] / 'vendors/misumi/scs/collar/parametric'
        for path in root.glob('*/generator.toml'):
            manifest = tomllib.loads(path.read_text())
            for item in manifest['template']:
                template = Template.parse(item['pattern'], parameters=manifest['parameters'])
                for code in [*MIGRATION, 'E-UNKNOWN123']:
                    self.assertIsNone(template.match(code))
                    self.assertIn('not sold on MISUMI US', refusal(code))
