"""Top lubrication ports must open into the cap roof in every QE design."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent/'vendors/hiwin/qe/guideway/parametric'


class TopPortRecipes(unittest.TestCase):
    def test_top_ports_start_below_the_cap_roof(self):
        # The cap roof is 41/42 of the block height. A cut that starts at
        # the block height (a 0.8 mm cylinder from H-0.8) misses the cap, so
        # no vertical port axis exists and K1 cannot be measured.
        for recipe in sorted(ROOT.glob('*/*.recipe.json')):
            commands = json.loads(recipe.read_text())['commands']
            ports = [c['params'] for c in commands
                     if c['command'] == 'solid.cylinder' and 'TopPort' in c['params'].get('name', '')]
            self.assertTrue(ports, recipe.name)
            for port in ports:
                self.assertEqual(port['base'][2], '41/42*assembly_height-0.8', recipe.name)
                self.assertEqual(port['height'], '0.8')


if __name__ == '__main__':
    unittest.main()
