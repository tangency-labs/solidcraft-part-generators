"""Real bottom-tapped boundary regression; wrong blind ends still fail."""
import importlib
import json
from pathlib import Path
import unittest
from runtime.check import Rows

check = importlib.import_module('vendors.hiwin.hg.guideway.src.check')


class BottomTappedTests(unittest.TestCase):
    def test_real_relief_and_wrong_blind_end(self):
        data = json.loads((Path(__file__).parent/'fixtures/hg_t_bottom_real.json').read_text())
        part = check.parse('HGR25T640')
        rows = Rows()
        check.hole_depths(rows, data['edges'], data['faces'], part)
        values = {r[1]: r for r in rows.rows}
        self.assertIs(values['rail hT 1 bottom Z'][0], True)
        self.assertIs(values['rail hT 1 top Z'][0], False)
        self.assertIs(values['rail hT 1'][0], False)
        # Removing the measured opening must not be accepted as a relief.
        top = [e for e in data['edges'] if e['start'][2] > 12]
        rows = Rows()
        check.hole_depths(rows, top, data['faces'], part)
        self.assertTrue(all(r[0] is False for r in rows.rows))
        rows = Rows()
        check.hole_depths(rows, data['edges'], [], part)
        self.assertIs(rows.rows[0][0], False)

    def test_cuts_anchor_printed_blind_end(self):
        root = Path(__file__).resolve().parents[1]/'vendors/hiwin/hg/guideway'
        recipe = json.loads((root/'parametric/hg-guideway/hg-guideway.recipe.json').read_text())
        cuts = [c['params'] for c in recipe['commands']
                if c['command'] == 'solid.cylinder' and c['params'].get('height') == 'rail_tap_depth+1']
        self.assertEqual(len(cuts), 3)
        for cut in cuts:
            self.assertEqual(cut['base'], ['end_distance', '0', '-1'])
            self.assertEqual(cut['axis'], 'Z')
            self.assertEqual(cut['operation'], 'cut')
