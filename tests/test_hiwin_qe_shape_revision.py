"""QE 0.2.0 steps in only the left side of a block, left and right as seen from the grease nipple end (pp.116-118).

A block saved before keeps both steps; new input gets the drawn shape (docs/designs.md "Shape revisions").
"""
import json
import re
from pathlib import Path
import tomllib
import unittest
from unittest import mock

from tests import hiwin_rhai, shape_revision as rev
from vendors.hiwin.qe.guideway.src import check
from vendors.hiwin.qe.guideway.src.guideway import parse

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / 'vendors/hiwin/qe/guideway'
LAST = 'QEW35CB:KK'
NEW = ('ledge_depth', 'ledge')       # the depth of the left step, 0.2.1; 'ledge' is 0.2 mm at revision 1
# hiwin.qe.guideway/v0.1.1, per design
RELEASED = {'qe-3-assembly': 'a2db9ea67ee9237ccc5aaf470ea914a1892996e68f63d8b7433d2c97fdb60e18',
            'qe-4-assembly': '912f69c389544591316ae8242db5335daec5777cf7783eb65dc178294679ccfb',
            'qe-assembly': '48c8c0ed9c530d4732c40e1afd298d8031398789d825ac4c17e299305ab8c5c8',
            'qe-guideway': '768505d573d1be09c3def7b3921dfbf21b73ff3ee33c5378b86bdbd38dd20de1',
            'qe-single-assembly': '3bc541c6eb8c1c5cf8aa411982e63c2519a68f577998c12e90436009bf393bbf'}


def commands(design):
    return rev.commands(f'vendors/hiwin/qe/guideway/parametric/{design}')


class Recipe(unittest.TestCase):
    def test_revision_1_is_the_released_recipe(self):
        self.assertEqual(sorted(p.name for p in (GEN / 'parametric').iterdir()), sorted(RELEASED))
        for design, digest in RELEASED.items():
            with self.subTest(design=design):
                released = rev.released(commands(design), LAST, NEW)
                text = json.dumps(released)
                self.assertNotIn('ledge_depth', text)
                self.assertEqual(rev.digest(json.loads(re.sub(r'\bledge\b', '0.2', text))), digest)

    def test_only_the_right_face_of_each_block_changes(self):
        for design in RELEASED:
            cmds = commands(design)
            changed = [(a, b) for a, b in zip(rev.at(cmds, 1), rev.at(cmds, 2)) if a != b and a['command'] != 'parameters.add']
            lines = [(a, b) for a, b in changed if a['command'] == 'sketch.line']
            boxes = [(a, b) for a, b in changed if a['command'] == 'solid.box']
            with self.subTest(design=design):
                self.assertEqual(len(lines)+len(boxes), len(changed))
                self.assertEqual(len(lines), len(boxes))
                for old, new in boxes:
                    self.assertTrue(old['params']['name'].endswith('SideStep1'))
                    self.assertEqual(new['params']['corner'][0], '-block_width/2')     # the left, where the step is
                for old, new in lines:
                    moved = [i for i, (a, b) in enumerate(zip(old['params']['points'], new['params']['points'])) if a != b]
                    self.assertEqual(moved, [3, 4, 5])                          # the right wall; the left takes ledge
                    # sketch X is -world X: the point "-(block_width/2)" is on the right, +X
                    self.assertEqual(new['params']['points'][3][0], '-(block_width/2)')

    def test_the_new_right_face_is_full_width_down_past_the_flange_underside(self):
        cmds = commands('qe-guideway')
        rows = {}
        for c in cmds:
            if c['command'] == 'config.row':
                rows[c['params']['name']] = {**rows.get(c['params'].get('from'), {}), **c['params']['values']}
        for name, row in rows.items():
            value = {k[6:]: float(v) for k, v in row.items() if k.startswith('param:') and k != 'param:code'}
            height, bottom = value['assembly_height'], value['bottom_height']
            lower = 2.5/32*(height-bottom)
            point = (height-value['side_step']+bottom+lower)/2
            with self.subTest(row=name):
                self.assertTrue(bottom+lower < point < height-value['side_step'])
                if value['flange_under'] < height-bottom:      # a flange block: full width to the underside at T1
                    self.assertLess(point, height-value['flange_under'])

    def test_the_left_step_is_as_drawn_from_revision_2_and_0_2_before(self):
        for code, depth in (('QEH25CAZAC', '0.3'), ('QEW25CAZAC', '0.5'), ('QEW25CBZAC', '0.5')):
            reply, refusal = hiwin_rhai.read(GEN, code)
            with self.subTest(code=code):
                self.assertIsNone(refusal)
                self.assertEqual(reply['parameters']['ledge_depth'], depth+' mm')
        for design in RELEASED:
            adds = {c['params']['name']: c['params']['expression'] for c in commands(design) if c['command'] == 'parameters.add'}
            with self.subTest(design=design):
                self.assertEqual(adds['ledge'], 'if(ge(shape_revision, 2), ledge_depth, 0.2)')

    def test_the_nipple_is_at_minus_y_in_every_block(self):
        for design in RELEASED:
            for c in commands(design):
                if c['command'] == 'solid.cylinder' and ' nipple (' in c['params']['name']:
                    self.assertTrue(c['params']['base'][1].endswith('-seal_length/2-grease_projection'), c['params'])


class Reader(unittest.TestCase):
    def test_every_design_sends_the_newest_revision_and_declares_it(self):
        for design in RELEASED:
            folder = GEN / 'parametric' / design
            manifest = tomllib.loads((folder / 'generator.toml').read_text())
            text = (folder / 'generator.rhai').read_text()
            with self.subTest(design=design):
                self.assertIn('shape_revision', manifest['parameters'])
                self.assertEqual(text.count('shape_revision: "2"'), 1)
                add = [c['params'] for c in commands(design)
                       if c['command'] == 'parameters.add' and c['params']['name'] == 'shape_revision']
                self.assertEqual([(a['expression'], a['unit']) for a in add], [('1', 'none')])


class Checker(unittest.TestCase):
    def test_two_sided_mirrored_and_no_step_fail(self):
        for code in ('QEH25CAZAC', 'QEW25CAZAC'):
            part = parse(code)
            spec = {r['dimension']: float(r['value']) for r in check.spec_rows(part) if r['dimension'] in ('T', 'T1', 'W', 'H', 'H1', 'L1')}
            w, h, l = spec['W'], spec['H'], spec['L1']
            depth = check.STEP_DEPTH[code[:3]]
            body = {'bodies': [{'closed': True, 'bbox': {'min': [-w/2, -l/2-10, spec['H1']], 'max': [w/2, l/2+10, h]}}]}

            def land(x, depth):
                return {'plane_normal': [0, 0, -1], 'centroid': [x, 0, h-depth]}
            under = [land(side*w*.4, spec['T1']) for side in (-1, 1)] if 'T1' in spec else []
            for name, sides, read, right in (('drawn', (-1,), True, 0), ('released', (-1, 1), True, 1),
                                             ('mirrored', (1,), False, 1), ('none', (), False, 0)):
                faces = under + [land(side*(w/2-depth/2), spec['T']) for side in sides]
                got = check.block_step_measurements(part, body, faces or [land(0, 1)])
                with self.subTest(code=code, shape=name):
                    self.assertEqual(('T' in got, got['right_steps']), (read, right))
                    if read:
                        self.assertAlmostEqual(got['step_depth'], depth)

    def test_an_assembly_passes_on_the_step_of_every_block(self):
        part = parse('QEH25CA2R400ZAC')
        want = check.STEP_DEPTH['QEH']
        good = {'step_depth': want, 'right_steps': 0}
        body = {'bbox': {'min': [0, 0, 0], 'max': [1, 1, 1]}}
        names = ('side step depth, left side seen from the grease nipple end (-X)', 'steps on the right side seen from the nipple end (+X)')

        def rows(*blocks):
            probes = iter([{}, *blocks])
            with mock.patch.multiple(check, run_measure=lambda *a, **k: [{'bodies': []}], assembly_measurements=lambda *a: {'W': 1},
                                     assembly_components=lambda *a: [('Rail', body), ('Block1', body), ('Block2', body)],
                                     save_assembly_diagnostic=lambda *a: None,
                                     check=lambda *a, measured, **k: measured.update(next(probes))):
                got = {row[1]: row[0] for row in check.assembly_check(part, None, 'none').rows}
            return [got[name] for name in names]
        self.assertEqual(rows(good, good), ['PASS', 'PASS'])
        self.assertEqual(rows(good, {'step_depth': .2, 'right_steps': 0}), ['FAIL', 'PASS'])
        self.assertEqual(rows({'step_depth': want, 'right_steps': 1}, good), ['PASS', 'FAIL'])
        self.assertEqual(rows(good, {}), ['FAIL', 'FAIL'])


if __name__ == '__main__':
    unittest.main()
