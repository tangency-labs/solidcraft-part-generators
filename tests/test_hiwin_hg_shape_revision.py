"""HG 0.2.0 steps in only the left side of a block, left and right as seen from the grease nipple end (pp.38-42).

A block saved before keeps both steps; new input gets the drawn shape (docs/designs.md "Shape revisions").
"""
from pathlib import Path
import tomllib
import unittest

from tests import hiwin_rhai, shape_revision as rev

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/hiwin/hg/guideway'
DESIGN = 'vendors/hiwin/hg/guideway/parametric/hg-guideway'
CMDS = rev.commands(DESIGN)
LAST = [c for c in CMDS if c['command'] == 'config.row'][-1]['params']['name']
RELEASED = 'e25078668f20b798cfb4d3ead2f134b8c0b81b82d08aec7d12ad9fa362a49741'     # hiwin.hg.guideway/v0.1.2
CODES = [line.split('#')[0].strip() for line in (GEN / 'codes.txt').read_text().splitlines()
         if line.split('#')[0].strip() and not line.startswith('!')]
TOPOLOGIES = ('blockS', 'blockF', 'setRS', 'setRF', 'setTS', 'setTF')


class Recipe(unittest.TestCase):
    def test_revision_1_is_the_released_recipe(self):
        self.assertEqual(rev.digest(rev.released(CMDS, LAST)), RELEASED)

    def test_the_default_is_1_and_no_row_sets_it(self):
        add = [c['params'] for c in CMDS if c['command'] == 'parameters.add' and c['params']['name'] == 'shape_revision']
        self.assertEqual([a['expression'] for a in add], ['1'])
        self.assertFalse([c for c in CMDS if c['command'] == 'config.row' and 'param:shape_revision' in c['params']['values']])

    def test_only_the_right_hand_cut_of_every_block_moves(self):
        changed = [new['params']['name'] for old, new in zip(rev.at(CMDS, 1), rev.at(CMDS, 2)) if old != new]
        self.assertEqual(changed, [f'g{t}_block0_SideStep' for t in TOPOLOGIES])

    def test_revision_2_leaves_the_right_side_whole_and_neither_cut_is_empty(self):
        """+Y is the left seen from the nipple end. The moved cut takes the outer half of the left step, the other cut the rest."""
        at = {c['params'].get('name'): c['params'] for c in rev.at(CMDS, 2) if c['command'] == 'solid.box'}
        for topology in TOPOLOGIES:
            moved, other = (at[f'g{topology}_block0_SideStep{end}'] for end in ('', 'Opposite'))
            self.assertEqual(moved['corner'][1], 'block0_width/2-block0_side_step/2')
            self.assertEqual(other['corner'][1], 'block0_width/2-block0_side_step')
            self.assertEqual(moved['width'], other['width'])
            order = [c['params'].get('name') for c in CMDS]
            self.assertLess(order.index(moved['name']), order.index(other['name']))

    def test_the_nipple_is_at_minus_x_in_every_block(self):
        nipples = [c['params'] for c in CMDS if c['params'].get('name', '').endswith('Grease (appearance, approximate)')]
        self.assertEqual(len(nipples), len(TOPOLOGIES))
        for nipple in nipples:
            self.assertEqual(nipple['base'][0], 'block0_centre-block0_overall_length/2-block0_G')


class Reader(unittest.TestCase):
    def test_blocks_and_sets_get_revision_2_and_rails_none(self):
        declared = tomllib.loads((ROOT / DESIGN / 'generator.toml').read_text())['parameters']
        for code in CODES:
            reply, refusal = hiwin_rhai.read(GEN, code)
            self.assertIsNone(refusal, code)
            with self.subTest(code=code):
                self.assertEqual(reply['parameters'].get('shape_revision'), None if code.startswith('HGR') else '2')
                self.assertLessEqual(len(reply['parameters']), 64)
                self.assertLessEqual(set(reply['parameters']), set(declared))


class Proof(unittest.TestCase):
    def test_a_mirrored_outline_has_the_page_left_at_plus_y(self):
        from runtime.proof.drawing import mirrored
        drawn = dict(segments=[['l', [(-10., 1.), (-9., 2.)]]], all_paths_mm=[['stroke', .2, [['l', [(-10., 1.), (8., 2.)]]]]],
                     clip_mm=[(-12., 0.), (11., 5.)])
        out = mirrored(drawn)
        self.assertEqual(out['segments'], [['l', [(10., 1.), (9., 2.)]]])
        self.assertEqual((out['clip_mm'], out['raster_clip_mm']), ([(-11., 0.), (12., 5.)], drawn['clip_mm']))
        self.assertEqual(out['raster_transform'], [-1, 0, 0, 1, 0, 0])
        self.assertEqual(mirrored(dict(drawn, raster_clip_mm=drawn['clip_mm'], raster_transform=[2, 0, 0, 3, 4, 5]))['raster_transform'],
                         [-2, 0, 0, 3, -4, 5])


if __name__ == '__main__':
    unittest.main()
