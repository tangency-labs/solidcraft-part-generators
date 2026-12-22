"""HIWIN CRG blocks, shape revision 2 (0.2.0), and the center-hole correction that every CRGW35 gets. A saved block keeps the released outline, a new one
has the right side wall flush with W/2. No SolidCraft needed (tools/rebuild-check proves the same on saved designs)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import rhai_reader, shape_revision as rev, test_hiwin_crg as crg

PACKAGE = 'vendors/hiwin/crg/guideway/parametric/'
# design: the last configuration row and the digest of the recipe of 0.1.0
RELEASED = {'crg-block': ('WKK', '43da5b4056463f28d665187b0c0de735a6668cc528a8b302cfd77de28bf52688'),
            'crg-set': ('W4KK', '077d20b5b281c391b331e13adf36e4efa2ff1ff38ebfcc3befb13fe0ad601e92')}
FORMULA_BEFORE = {'nip_dia': '4.08', 'port_dia': '3.06'}
RIGHT, LEFT = 'right side wall from the center plane', 'left side wall inset below T'
CENTER = ('block cylindrical surface count', 'center holes with a pocket', 'center holes with a floor above the channel',
          'center thread depth', 'center pocket diameter')


def failed(part, names=None):
    measurement, faces, _ = crg.interpret(part, names)
    return {r[1] for r in crg.check.evaluate(part, measurement, faces).rows if r[0] is False}


def outline(part, names=None):
    return crg.interpret(part, names)[2]['Body1'][1]


class SavedParts(unittest.TestCase):
    def test_revision_1_is_the_released_recipe(self):
        """Everything up to the last released row, center holes included: the correction of those is only the pockets added after it."""
        for design, (last, digest) in RELEASED.items():
            commands = rev.commands(PACKAGE + design)
            for command in commands:                                             # three values became formulas with the same result
                name = command['params'].get('name') if command['command'] == 'parameters.add' else None
                if name in FORMULA_BEFORE:
                    command['params']['expression'] = FORMULA_BEFORE[name]
            self.assertEqual(rev.digest(rev.released(commands, last, new_parameters=('foot_z',))), digest, design)

    def test_only_the_center_pockets_are_added_after_the_rows(self):
        for design, (last, _) in RELEASED.items():
            new = rev.added(rev.commands(PACKAGE + design), last)
            made = [c['params']['name'] for c in new if c['command'].startswith('solid.')]
            self.assertTrue(made and all(name.startswith('MidPocket') for name in made), design)
            self.assertEqual(sorted(made), sorted(c['params']['feature'] for c in new if c['command'] == 'timeline.suppress' and c['params']['suppressed']))
            self.assertLessEqual({c['command'] for c in new}, {'config.activate', 'solid.cylinder', 'timeline.suppress', 'config.rule'})
            rules = [r for c in new if c['command'] == 'config.rule' for r in c['params']['rules']]
            self.assertNotIn('shape_revision', str(rules))                       # saved blocks get the pocket too
            for on, off in zip(rules[::2], rules[1::2]):
                self.assertEqual((on['effect']['value'], off['effect']['value']), (False, True))
                self.assertEqual(off['condition'], {'type': 'not', 'condition': on['condition']})
            first = next(c['params']['name'] for c in rev.commands(PACKAGE + design) if c['command'] == 'config.row')
            self.assertEqual(new[-1], {'command': 'config.activate', 'params': {'row': first}})

    def test_the_default_is_1_and_no_row_sets_the_parameter(self):
        for design in RELEASED:
            cmds = rev.commands(PACKAGE + design)
            self.assertEqual([(c['params']['expression'], c['params']['unit']) for c in cmds
                              if c['command'] == 'parameters.add' and c['params']['name'] == 'shape_revision'], [('1', '')])
            self.assertFalse([c for c in cmds if c['command'] == 'config.row' and
                              {'param:shape_revision', 'param:foot_z'} & set(c['params']['values'])])

    def test_a_saved_block_keeps_its_outline(self):
        for model, spec in crg.reader.BLOCKS.items():
            part = crg.reader.parse(model + 'ZAP+CS')
            half, low = float(spec['W'])/2, float(spec['H1'])
            level = float(spec['H']) - float(spec['T'])
            points = outline(part, crg.released_parameters(part))
            if model[3] == 'W':
                self.assertEqual(points, outline(part), model)                   # CRGW has the same outline in both revisions
                continue
            old = .007*2*half
            left = (.007 if model[3] == 'H' else .00715)*2*half
            for want, got in zip(((half - old - left, low), (half - old, low + left), (half - old, level)), points):
                self.assertLess(max(abs(a - b) for a, b in zip(want, got)), 1e-9, model)
            self.assertLess(abs(points[18][1] - low - left), 1e-9, model)
            self.assertLess(abs(points[19][0] + half - old - left), 1e-9, model)

    def test_saved_and_new_35_flange_blocks_get_the_measured_center_holes(self):
        for code in ('CRGW35CCZAP+CS', 'CRGW35HCZ0H+KK+CS', 'CRGW35CC1R440ZAP+CS', 'CRGW35CC2R440ZAPII+CS',
                     'CRGW35HC3R1000ZAPII+DD+CS', 'CRGW35HC4R1000ZAPII+CS'):
            part = crg.reader.parse(code)
            for names in (None, crg.released_parameters(part)):
                self.assertEqual(failed(part, names), set(), code)
                _, faces, _ = crg.interpret(part, names)
                self.assertEqual({b for b in faces if b.startswith('Block') and b[6:].isdigit()}, {f'Block {i}' for i in range(1, part.count + 1)}, code)
                for i in range(1, part.count + 1):
                    ceilings = [f['centroid'][2] for f in faces[f'Block {i}'] if f.get('plane_normal') == [0, 0, -1] and abs(f['centroid'][1]) < 1e-9
                                and f['centroid'][2] > 35]
                    self.assertEqual([round(48 - z, 9) for z in ceilings], [7.8, 7.8], code)

    def test_no_other_block_gets_a_pocket(self):
        seen = {}
        for code in crg.codes()[0]:
            part = crg.reader.parse(code)
            if part.kind == 'rail':
                continue
            for names in (crg.layout.parameters(part), crg.released_parameters(part)):
                cmds = crg.recipe(crg.DESIGNS[part.kind])
                on = {c['params']['name'] for c in cmds if c['params'].get('name', '').startswith('MidPocket')} - crg.ruled_off(cmds, names)
                want = {f'MidPocket{i}_{j}' for i in range(1, part.count + 1) for j in (1, 2)} if part.model in crg.reader.CENTER_HOLES else set()
                self.assertEqual(on, want, code)
            seen.setdefault(part.model in crg.reader.CENTER_HOLES, set()).add((part.kind, part.count))
        self.assertEqual(seen[False], {('block', 1), *(('assembly', n) for n in (1, 2, 3, 4))})

    def test_the_pocket_numbers_are_the_data(self):
        self.assertEqual({(h['thread_depth'], h['pocket_diameter']) for h in crg.reader.CENTER_HOLES.values()}, {('7.8', '14')})
        for design in RELEASED:
            for c in rev.commands(PACKAGE + design):
                if c['params'].get('name', '').startswith('MidPocket'):
                    self.assertEqual((c['params']['diameter'], c['params']['height']), (14, 'blk_top-7.8 mm-cz5+1 mm'))


class NewShape(unittest.TestCase):
    def test_the_right_wall_is_flush_at_every_size(self):
        for model, spec in crg.reader.BLOCKS.items():
            part = crg.reader.parse(model + 'ZAP+CS')
            half = float(spec['W'])/2
            points = outline(part)
            self.assertEqual({points[i][0] for i in (1, 2, 3, 4)}, {half}, model)
            self.assertEqual(failed(part), set(), model)

    def test_both_bottom_chamfers_are_on_the_drawn_line(self):
        """Size 35 in mm on pp.183 and 184: 1.5 by 1.5 on the right, 1.0 by 1.0 on the left, both ending 33.5 from the center plane."""
        for model in ('CRGH35CA', 'CRGL35CA'):
            p = outline(crg.reader.parse(model + 'ZAP+CS'))
            for got, want in ((p[0], (33.5, 6.5)), (p[1], (35, 8.0)), (p[18], (-34.5, 7.5)), (p[19], (-33.5, 6.5))):
                self.assertLess(max(abs(a - b) for a, b in zip(got, want)), .002, model)

    def test_the_readers_pass_the_newest_revision_and_the_checked_values(self):
        for code in crg.codes()[0]:
            part = crg.reader.parse(code)
            design, refusal = rhai_reader.read(str(crg.GEN), code)
            self.assertIsNone(refusal, code)
            values = rhai_reader.readers(str(crg.GEN))[design].parse(code)[0]['parameters']
            wanted = crg.layout.parameters(part)
            self.assertEqual(set(values) - {'ordering'}, set(wanted) - set(crg.layout.FORMULAS), code)
            for name in set(wanted) - set(crg.layout.FORMULAS):
                number = wanted[name]
                self.assertAlmostEqual(float(values[name]), number, places=9, msg=f'{code} {name}')
            self.assertEqual(values.get('shape_revision'), None if part.kind == 'rail' else '2', code)

    def test_no_row_value_stands_in_for_a_value_the_reader_leaves_out(self):
        """A configuration row's value wins over a recipe formula: CRGW35 got the 8 mm reliefs of size 15 this way."""
        for code in crg.codes()[0]:
            design = rhai_reader.read(str(crg.GEN), code)[0]
            found = rhai_reader.readers(str(crg.GEN))[design].parse(code)[0]
            row = next(c['params']['values'] for c in rev.commands(PACKAGE + design)
                       if c['command'] == 'config.row' and c['params']['name'] == found['configuration'])
            self.assertEqual({k[6:] for k in row if k.startswith('param:')} - set(found['parameters']), set(), code)
            self.assertLessEqual(len(found['parameters']), 64, code)

    def test_the_readers_refuse_what_the_checker_refuses(self):
        for code in crg.codes()[1]:
            self.assertIsNone(rhai_reader.read(str(crg.GEN), code)[0], code)

    def test_the_part_text_says_what_the_center_depth_is(self):
        def text(code):
            design = rhai_reader.read(str(crg.GEN), code)[0]
            return rhai_reader.readers(str(crg.GEN))[design].parse(code)[0]['properties']['description']
        self.assertIn('7.8 mm deep: measured from the drawing; not a printed dimension', text('CRGW35CC2R440ZAPII+CS'))
        self.assertIn('center-row holes: approximate', text('CRGW30CCZAP+CS'))
        self.assertNotIn('center-row', text('CRGL35CAZAP+CS'))


class Checker(unittest.TestCase):
    def test_the_released_side_wall_fails_for_every_square_block(self):
        for model in crg.reader.BLOCKS:
            part = crg.reader.parse(model + 'ZAP+CS')
            rows = failed(part, crg.released_parameters(part))
            if model[3] == 'W':
                self.assertEqual(rows, set(), model)
            else:
                self.assertIn(RIGHT, rows, model)

    def test_a_wrong_left_side_fails(self):
        part = crg.reader.parse('CRGL35CAZAP+CS')
        names = crg.layout.parameters(part)
        self.assertEqual(failed(part, dict(names, inset=0.)), {LEFT, 'left bottom chamfer, distance from the drawn line'})
        self.assertEqual(failed(part, dict(names, foot_z=0.)), {'left bottom chamfer, distance from the drawn line'})

    def test_center_holes_drilled_to_T_fail(self):
        """The released CRGW35: a 12 mm deep hole with a floor and no pocket."""
        for code in ('CRGW35CCZAP+CS', 'CRGW35HCZAP+CS'):
            part = crg.reader.parse(code)
            measurement, faces, _ = crg.interpret(part)
            old = [f for f in faces['Block 1'] if not (f.get('cylinder', {}).get('radius') == 7
                   or f.get('plane_normal') == [0, 0, -1] and abs(f['centroid'][2] - 40.2) < 1e-6)]
            self.assertEqual(len(faces['Block 1']) - len(old), 4)
            old += [{'plane_normal': [0, 0, 1], 'centroid': [f['cylinder']['origin'][0], 0, 36.]} for f in old
                    if 'cylinder' in f and f['cylinder']['origin'][1] == 0]
            rows = crg.check.evaluate(part, measurement, dict(faces, **{'Block 1': old})).rows
            self.assertEqual({r[1] for r in rows if r[0] is False}, set(CENTER), code)

    def test_a_center_thread_a_little_too_deep_fails(self):
        part = crg.reader.parse('CRGW35CCZAP+CS')
        measurement, faces, _ = crg.interpret(part)
        for f in faces['Block 1']:
            if f.get('plane_normal') == [0, 0, -1] and abs(f['centroid'][2] - 40.2) < 1e-6:
                f['centroid'][2] -= .01
        rows = crg.check.evaluate(part, measurement, faces).rows
        self.assertEqual({r[1] for r in rows if r[0] is False}, {'center thread depth'})


if __name__ == '__main__':
    unittest.main()
