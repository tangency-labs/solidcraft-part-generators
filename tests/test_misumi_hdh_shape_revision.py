"""MISUMI cast bearing units, shape revision 2: sizes with the same printed housing and bearing share one set of scaled diameters. A saved unit
keeps the released shape. No SolidCraft needed (tools/rebuild-check proves the same on saved designs)."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import rhai_reader, shape_revision as rev

GEN = ROOT / 'vendors/misumi/hdh/bearing-unit'
DESIGNS = ('diamond', 'pilot', 'square', 'take-up')
# SHA-256 of the released recipes (0.1.0 and 0.1.1), evaluated for every size
RELEASED = {'diamond': 'df3f2a261b9d0d29fa07151495e74df904ea50ad41f7a4719a1a9894dd0f41ea',
            'pilot': 'ef69accd8359195f3e5f52de2e534379d3ff459cdf23cdbf182f8f82b0273709',
            'square': '4645d301f9999fbaba4104a18f381258edaca4792c6ff70d9a7cecc939f5b2b8',
            'take-up': '09f21bd31189311a6876be7443284bbbfe4bdff53e44263abd581bc389cfb52b'}
SHARED = {'HDH': (12, 15, 17, 20), 'HDF': (12, 15, 17, 20), 'HDMC': (12, 15, 17, 20), 'HDTKP': (12, 15, 17, 20), 'HDHCP': (12, 15, 17)}
# HDF25 to HDF50 follow the drawn height, which carries the same printed L as the width and is drawn larger
RESCALED = {f'HDF{d}' for d in (25, 30, 35, 40, 45, 50)}
DIAMETERS = {'HousingBore': 'insert_d', 'OuterRing (appearance, approximate)': 'insert_d', 'InnerRing': 'collar_d', 'HousingDrum': 'boss_d', 'ReliefLeft': 'relief_d', 'ReliefRight': 'relief_d'}


def shapes(design, revision):
    cmds = rev.commands(f'vendors/misumi/hdh/bearing-unit/parametric/{design}')
    out = {}
    for c in cmds:
        if c['command'] == 'config.row':
            given = {k[6:]: v for k, v in c['params']['values'].items() if k.startswith('param:')}
            out[c['params']['name']] = rev.evaluated(cmds, {**given, 'shape_revision': revision})
    return out


class ShapeRevision(unittest.TestCase):
    def test_revision_1_is_the_released_shape(self):
        for design in DESIGNS:
            self.assertEqual(rev.digest(shapes(design, 1)), RELEASED[design], design)

    def test_the_default_is_1_and_no_row_sets_the_parameter(self):
        for design in DESIGNS:
            cmds = rev.commands(f'vendors/misumi/hdh/bearing-unit/parametric/{design}')
            self.assertEqual([c['params']['expression'] for c in cmds if c['command'] == 'parameters.add' and c['params']['name'] == 'shape_revision'], ['1'])
            self.assertNotIn('shape_revision', next(c for c in cmds if c['command'] == 'config.configure')['params']['params'])

    def test_revision_2_has_the_diameters_of_the_data(self):
        with (GEN / 'data/scaled.csv').open(newline='') as stream:
            data = {r['key']: r for r in csv.DictReader(stream)}
        seen = set()
        for design in DESIGNS:
            for code, cmds in shapes(design, 2).items():
                seen.add(code)
                for c in cmds:
                    column = DIAMETERS.get(c['params'].get('name'))
                    if c['command'] == 'solid.cylinder' and column and data[code][column]:
                        self.assertEqual(c['params']['diameter'], float(data[code][column]), (code, c['params']['name']))
        self.assertEqual(seen, set(data))

    def test_the_rows_hold_the_released_values(self):
        with (GEN / 'data/scaled.csv').open(newline='') as new, (GEN / 'data/scaled_1.csv').open(newline='') as old:
            new, old = ({r['key']: r for r in csv.DictReader(f)} for f in (new, old))
        self.assertEqual({k for k in new if new[k] != old[k]}, {f'{typ}{d}' for typ, sizes in SHARED.items() for d in sizes[:-1]} | RESCALED)

    def test_one_printed_housing_has_one_shape(self):
        """Apart from the bore through it and the set screws, which start inside the bore."""
        for design in DESIGNS:
            new = shapes(design, 2)
            for typ, sizes in SHARED.items():
                if f'{typ}{sizes[0]}' in new:
                    housings = [[c for c in new[f'{typ}{d}'] if not c['params'].get('name', '').startswith(('Bore', 'Screw'))] for d in sizes]
                    self.assertTrue(all(h == housings[-1] for h in housings), typ)

    def test_the_other_sizes_do_not_change(self):
        shared = {f'{typ}{d}' for typ, sizes in SHARED.items() for d in sizes[:-1]} | RESCALED
        for design in DESIGNS:
            old, new = shapes(design, 1), shapes(design, 2)
            self.assertEqual({code for code in new if old[code] != new[code]}, shared & set(new), design)

    def test_the_reader_passes_the_newest_revision(self):
        readers = rhai_reader.readers(GEN)
        for design, code in (('diamond', 'HDH12'), ('diamond', 'HDHCP20'), ('square', 'HDF15'), ('pilot', 'HDMC17'), ('take-up', 'HDTKP50')):
            reply, refusal = readers[design].parse(code)
            self.assertIsNone(refusal)
            self.assertEqual(reply['parameters']['shape_revision'], '2')


if __name__ == '__main__':
    unittest.main()
