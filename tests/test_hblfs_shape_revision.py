"""MISUMI HBLFS brackets, shape revision 2 (0.2.0): a saved HBLFS8 keeps its released 5.5 mm rib, a new one has the measured 4.4 mm.
No SolidCraft needed (tools/rebuild-check proves the same on saved designs)."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import rhai_reader, shape_revision as rev
from vendors.misumi.hblfs.bracket.src import bracket, check

GEN = ROOT/'vendors/misumi/hblfs/bracket'
DESIGN = 'vendors/misumi/hblfs/bracket/parametric/hblfs-bracket'
RELEASED = 'adfcbc3b436c0a7940f979feba1d929884e81a623faa80ba1c59148600b49c3b'       # the recipe of 0.1.2 to 0.1.7


def walls(width, rib, right=None):
    """What model.faces says of the flat walls square to the width: two outer, two in the pocket, and the sides of a tab on each leg."""
    xs = [(0, -9, 9), (rib, -14, 14), (width-(rib if right is None else right), -14, 14), (width, -9, 9)]
    tabs = [(x, y, z) for x in (width/2-5, width/2+5) for y, z in ((1, 7), (-7, -1))]
    return [{'plane_normal': [1, 0, 0], 'centroid': list(c)} for c in xs+tabs]


def ribs(code, faces):
    return [r[0] for r in check.evaluate(bracket.parse(code), {}, faces, [None]*2).rows if r[1].startswith('rib thickness')]


class ShapeRevision(unittest.TestCase):
    def setUp(self):
        self.cmds = rev.commands(DESIGN)

    def rows(self, revision):
        return {c['params']['name']: c['params']['values'] for c in rev.at(self.cmds, revision) if c['command'] == 'config.row'}

    def test_revision_1_is_the_released_recipe(self):
        self.assertEqual(rev.digest(rev.released(self.cmds, '8')), RELEASED)
        self.assertEqual(rev.added(self.cmds, '8'), [])

    def test_the_default_is_1_and_no_row_sets_the_parameter(self):
        self.assertEqual([c['params']['expression'] for c in self.cmds if c['command'] == 'parameters.add' and c['params']['name'] == 'shape_revision'], ['1'])
        self.assertNotIn('shape_revision', next(c for c in self.cmds if c['command'] == 'config.configure')['params']['params'])
        self.assertFalse([c for c in self.cmds if c['command'] == 'config.row' and 'param:shape_revision' in c['params']['values']])

    def test_revision_2_changes_only_the_rib_of_the_8_series(self):
        old, new = self.rows(1), self.rows(2)
        self.assertEqual(old['6'], new['6'])
        self.assertEqual({k: (old['8'][k], v) for k, v in new['8'].items() if v != old['8'][k]}, {'param:rib': (5.5, 4.4)})
        for size in ('6', '8'):
            self.assertEqual(float(new[size]['param:rib']), check.RIB[size])

    def test_the_rib_is_within_the_uncertainty_of_every_direct_reading(self):
        row = next(r for r in bracket.read(bracket.DATA/'casting.csv') if r['key'] == '8')
        for reading in (4.52, 4.20, 4.30, 4.46):            # src/measure_rib.py on 2019 US p.2777: near and far rib, base and upright opening
            self.assertLess(abs(float(row['rib'])-reading), float(row['rib_uncertainty']))
            self.assertGreater(5.5-reading, float(row['rib_uncertainty']))

    def test_the_reader_passes_the_newest_revision(self):
        newest = max(re.findall(r'ge\(shape_revision, (\d+)\)', str(self.cmds)), key=int)
        reader = rhai_reader.readers(GEN)['hblfs-bracket']
        for code in ('HBLFS8', 'HBLFSB8', 'HBLFS8-C-SEC', 'HBLFS6'):
            reply, refusal = reader.parse(code)
            self.assertIsNone(refusal)
            self.assertEqual(reply['parameters']['shape_revision'], newest)

    def test_the_checker_passes_the_new_rib_and_fails_the_released_one(self):
        for code in ('HBLFS8', 'HBLFSB8', 'HBLFS8-C-SEC'):
            self.assertEqual(ribs(code, walls(30, 4.4)), [True, True], code)
            self.assertEqual(ribs(code, walls(30, 5.5)), [False, False], code)
            self.assertEqual(ribs(code, walls(30, 4.4, 5.5)), [True, False], code)
        self.assertEqual(ribs('HBLFS6', walls(20, 2.9)), [True, True])

    def test_a_rib_that_cannot_be_measured_fails(self):
        self.assertEqual(ribs('HBLFS8', []), [False, False])
        self.assertEqual(ribs('HBLFS8', walls(30, 4.4)[1:]), [False, False])

    def test_the_6_series_has_no_curve_point_in_the_data(self):
        """Its outer edge is a straight diagonal on 2019 US p.2735; only the curved 8 series has a middle point."""
        points = {r['key']: r['curve_mid'] for r in bracket.read(bracket.DATA/'casting.csv')}
        self.assertEqual(points, {'6': '', '8': '22.04'})


if __name__ == '__main__':
    unittest.main()
