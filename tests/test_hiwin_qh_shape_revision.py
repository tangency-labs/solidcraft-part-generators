"""QH 0.2.0 moves the side ports of the end caps to the right face seen from the nipple end (p.103).

0.2.1 puts into the same revision 2 that only the left side steps in below T, seen from the nipple end.
A part saved before keeps its shape; new block input gets the drawn one (docs/designs.md "Shape revisions").
"""
import json
from pathlib import Path
import tomllib
import unittest

from tests import hiwin_rhai, shape_revision as sr
from tests import test_hiwin_qh_recipe as recipe

GEN = recipe.GEN
DESIGN = str(recipe.DESIGN.relative_to(recipe.ROOT))
CMDS = sr.commands(DESIGN)
LAST = [c for c in CMDS if c['command'] == 'config.row'][-1]['params']['name']
RELEASED = '5f4140c22ef72e408f86fd311290790c43dee97a893fafe5908da3b6c831db20'     # hiwin.qh.guideway/v0.1.10
PORTS = [f'B{n}SidePort{end}' for n in range(1, 5) for end in 'AB']
BLOCK_CODES = [c for c in recipe.VALID if recipe.guideway.parse(c).kind != 'rail']


def as_released(part):
    """The checker's replies for a part of revision 1: the side ports on the +Y face and both sides stepped."""
    return recipe.ideal(part, side=1, steps=(1, -1))


def every_size():
    for key in recipe.catalogue.BLOCKS:
        size = key[3:5]
        length = 465 if size == '45' else 360 if size in ('30', '35') else 340
        yield f'{key}Z0C', f'{key}1R{length}ZAC'


class Recipe(unittest.TestCase):
    def test_revision_1_is_the_released_recipe(self):
        self.assertEqual(sr.digest(sr.released(CMDS, LAST)), RELEASED)

    def test_the_default_is_1_and_no_row_sets_it(self):
        add = [c['params'] for c in CMDS if c['command'] == 'parameters.add'
               and c['params']['name'] == 'shape_revision']
        self.assertEqual([(a['expression'], a['unit']) for a in add], [('1', '')])
        for command in CMDS:
            if command['command'] == 'config.row':
                self.assertNotIn('shape_revision', command['params']['values'])

    def test_only_the_side_ports_and_the_right_side_step_move(self):
        changed = [(old, new) for old, new in zip(sr.at(CMDS, 1), sr.at(CMDS, 2)) if old != new]
        self.assertEqual([old['params']['name'] for old, _ in changed if old['command'] != 'sketch.line'], PORTS)
        lines = [(old['params']['points'], new['params']['points']) for old, new in changed if old['command'] == 'sketch.line']
        self.assertEqual(len(lines), 4)
        for old, new in lines:
            moved = [(a, b) for a, b in zip(old, new) if a != b]
            self.assertEqual(len(moved), 2)
            self.assertEqual([b[0] for _, b in moved], ['-block_w/2']*2)

    def test_the_right_face_is_plain_and_no_sketch_line_has_no_length(self):
        for codes in every_size():
            for code in codes:
                p = recipe.params(recipe.guideway.parse(code))
                line = next(c['params'] for c in sr.at(CMDS, 2) if c['command'] == 'sketch.line'
                            and 'notch_in' in str(c['params']['points']))
                points = [(recipe.value(u, p), recipe.value(v, p)) for u, v in line['points']]
                right = [v for u, v in points if abs(u+p['block_w']/2) < 1e-9]
                with self.subTest(code=code):
                    self.assertEqual(len(right), 4)
                    self.assertTrue(all(a != b for a, b in zip(points, points[1:]+points[:1])))
                    self.assertTrue(right[1] < right[2] < right[3] < right[0])    # h1, a middle point, H - T, the top

    def test_the_ports_open_one_face_at_every_size_and_block(self):
        for codes in every_size():
            for code in codes:
                p = recipe.params(recipe.guideway.parse(code))
                for revision, side in ((1, 1), (2, -1)):
                    for command in sr.at(CMDS, revision):
                        params = command['params']
                        if params.get('name') not in PORTS:
                            continue
                        y = params['base'][1]
                        # "2 mm" is the only unit in these expressions
                        start = recipe.value(y.replace(' mm', ''), p)
                        inner, outer = sorted((start, start+params['height']), key=abs)
                        with self.subTest(code=code, revision=revision, port=params['name']):
                            self.assertAlmostEqual(inner, side*(p['cap_half']-2))
                            self.assertAlmostEqual(outer, side*(p['cap_half']+2))


class Reader(unittest.TestCase):
    def read(self, code):
        reply, refusal = hiwin_rhai.read(GEN, code)
        self.assertIsNone(refusal, code)
        return reply

    def test_blocks_and_sets_get_the_newest_shape_and_stay_within_64_parameters(self):
        declared = tomllib.loads((recipe.DESIGN/'generator.toml').read_text())['parameters']
        most = 0
        for code in BLOCK_CODES + [c for codes in every_size() for c in codes] + ['QHW25CA4R1600ZAC']:
            params = self.read(code)['parameters']
            most = max(most, len(params))
            with self.subTest(code=code):
                self.assertEqual(params.get('shape_revision'), '2')
                self.assertLessEqual(set(params), set(declared))
        self.assertEqual(most, 45)
        self.assertLessEqual(most, 64)
        self.assertLessEqual(len(declared), 64)

    def test_no_other_reader_or_manifest_declares_the_design(self):
        self.assertEqual([p.parent.name for p in GEN.glob('parametric/*/generator.rhai')], ['qh-guideway'])

    def test_the_reader_and_the_checker_agree(self):
        for code in recipe.VALID:
            part = recipe.guideway.parse(code)
            reply = self.read(code)
            with self.subTest(code=code):
                self.assertEqual(reply['configuration'], part.configuration)
                self.assertEqual('shape_revision' in reply['parameters'], part.kind != 'rail')


class Checker(unittest.TestCase):
    def failed(self, part, measurement, faces):
        return {r[1] for r in recipe.check.evaluate(part, measurement, faces).rows if not r[0]}

    def rows(self, part):
        return {f'block {i} side ports on the right face seen from the nipple end (-Y)'
                for i in range(1, part.count+1)}

    def test_the_new_shape_passes_and_the_released_one_fails_its_row(self):
        for code in BLOCK_CODES:
            part = recipe.guideway.parse(code)
            with self.subTest(code=code):
                self.assertEqual(self.failed(part, *recipe.ideal(part)), set())
                self.assertEqual(self.failed(part, *as_released(part)), self.rows(part) | self.steps(part))

    def test_a_two_sided_a_mirrored_and_no_side_step_fail(self):
        for code in BLOCK_CODES:
            part = recipe.guideway.parse(code)
            left = {f'block {i} T, left side seen from the nipple end (+Y)' for i in range(1, part.count+1)}
            for name, sides, failing in (('two-sided', (1, -1), self.steps(part)),
                                         ('mirrored', (-1,), self.steps(part) | left), ('none', (), left)):
                with self.subTest(code=code, shape=name):
                    failed = self.failed(part, *recipe.ideal(part, steps=sides))
                    self.assertEqual({row for row in failed if not row.endswith(' T1')}, failing)

    def steps(self, part):
        return {f'block {i} steps on the right side seen from the nipple end (-Y)' for i in range(1, part.count+1)}

    def test_an_unknown_side_fails(self):
        part = recipe.guideway.parse('QHW25CC1R340ZAC')
        cap = recipe.check.block_names(1)['capB']
        for mode in ('no centroid', 'centroid in the middle', 'no port', 'caps disagree'):
            measurement, faces = recipe.ideal(part)
            wall = next(f for f in faces[cap] if f['cylinder']['axis'] == [0, 1, 0])
            if mode == 'no centroid':
                del wall['centroid']
            elif mode == 'centroid in the middle':
                wall['centroid'][1] = 0
            elif mode == 'no port':
                faces[cap].remove(wall)
            else:
                wall['centroid'][1] *= -1
            with self.subTest(mode=mode):
                self.assertLessEqual(self.rows(part), self.failed(part, measurement, faces))


if __name__ == '__main__':
    unittest.main()
