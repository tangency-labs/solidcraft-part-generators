"""Catalogue availability and recipe safety without a SolidCraft installation."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT/'vendors/misumi/shf/shaft-holder'
spec = importlib.util.spec_from_file_location('shf_holder_test', GEN/'src/holder.py')
holder = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = holder
spec.loader.exec_module(holder)

class ShaftSupportTests(unittest.TestCase):
    def test_samples(self):
        for code in (GEN/'codes.txt').read_text().splitlines():
            with self.subTest(code=code):
                if code.startswith('!'):
                    with self.assertRaises(ValueError): holder.parse(code[1:])
                else: holder.parse(code)

    def test_economy_replacements(self):
        for code, standard in holder.REFUSED.items():
            with self.assertRaisesRegex(ValueError,standard): holder.parse(code)

    def test_limits(self):
        for code in ('SHSTBH8-40.1','SHSTB8-11','SHSTBH8-25.01','SHSTB9-20','SHSTB8-20-TAP'):
            with self.assertRaises(ValueError): holder.parse(code)
        self.assertEqual(holder.parse('SHSTBH8-25.6').height,25.6)

    def test_profile_and_rounds(self):
        recipe = json.loads((GEN/'parametric/shst-standard/shst-standard.recipe.json').read_text())
        # No rounds are claimed; introducing one requires an edge fit test.
        self.assertFalse(any(c['command'].endswith('.fillet') for c in recipe['commands']))
        for s in holder.SIZES.values():
            self.assertGreater(float(s['L']),float(s['W']))
            self.assertGreater(float(s['top_extra']),float(s['D'])/2)
            self.assertGreater((float(s['L'])-float(s['L1']))/2,float(s['mount_d'])/2)
