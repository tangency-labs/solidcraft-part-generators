"""MISUMI SHNTE and HNTE nuts, shape revision 2 (0.6.0): a saved SHNTE6 or HNTE6 keeps its released back round, a new one has the measured 1.0 mm.
No SolidCraft needed (tools/rebuild-check proves the same on saved designs)."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import rhai_reader, shape_revision as rev
from vendors.misumi.hnt.nut.src import nut, shnte, stopper_check

GEN = ROOT/'vendors/misumi/hnt/nut'
DESIGN = 'vendors/misumi/hnt/nut/parametric/shnte-nut'
RELEASED = '16539c508111c2eb13e70f0f1b32ff6b4fc506bd6ffd0507e40f64b441e108db'       # the recipe of 0.4.1 to 0.5.2


def rounds(radius):
    """What model.faces says of the two rounds on the lower long edges."""
    return [{'cylinder': {'axis': [1, 0, 0], 'origin': [7, y, radius], 'radius': radius}} for y in (-4.5, 4.5)]


class ShapeRevision(unittest.TestCase):
    def setUp(self):
        self.cmds = rev.commands(DESIGN)

    def test_revision_1_is_the_released_recipe(self):
        self.assertEqual(rev.digest(rev.released(self.cmds, '8')), RELEASED)
        self.assertEqual(rev.added(self.cmds, '8'), [])

    def test_the_default_is_1_and_no_row_sets_the_parameter(self):
        self.assertEqual([c['params']['expression'] for c in self.cmds if c['command'] == 'parameters.add' and c['params']['name'] == 'shape_revision'], ['1'])
        self.assertNotIn('shape_revision', next(c for c in self.cmds if c['command'] == 'config.configure')['params']['params'])
        self.assertFalse([c for c in self.cmds if c['command'] == 'config.row' and 'param:shape_revision' in c['params']['values']])

    def test_revision_2_has_the_rounds_of_the_data(self):
        rows = {c['params']['name']: c['params']['values'] for c in rev.at(self.cmds, 2) if c['command'] == 'config.row'}
        for size in ('6', '8'):
            self.assertEqual(float(rows[size]['param:back_round']), shnte.OUTLINE[(size, 'back_round')])
        self.assertEqual(shnte.OUTLINE[('6', 'back_round')], 0.999716)       # 2.75 pt at 2.7395 pt/mm on 2019 US p.2757

    def test_the_reader_passes_the_newest_revision(self):
        newest = max(re.findall(r'ge\(shape_revision, (\d+)\)', str(self.cmds)), key=int)
        reader = rhai_reader.readers(GEN)['shnte-nut']
        for code in ('SHNTE6-6', 'HNTE6-3', 'SHNTE8-8'):
            reply, refusal = reader.parse(code)
            self.assertIsNone(refusal)
            self.assertEqual(reply['parameters']['shape_revision'], newest)

    def test_the_checker_passes_the_new_round_and_fails_the_released_one(self):
        for code in ('SHNTE6-6', 'HNTE6-6'):
            for radius, want in ((0.999716, True), (0.721477, False)):
                rows = stopper_check.evaluate_shnte(nut.parse(code), {}, rounds(radius), [None]*3).rows
                self.assertEqual([r[0] for r in rows if r[1].startswith('back round')], [want, want], code)


if __name__ == '__main__':
    unittest.main()
