"""HIWIN CRG blocks, shape revision 2 (0.2.0), and the center-hole correction that every CRGW35 gets. A saved block keeps the released outline, a new one
has the right side wall flush with W/2 and the step on the left, left and right as seen from the grease nipple end. No SolidCraft needed (tools/rebuild-check proves the same on saved designs)."""
import math
import re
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
RIGHT = 'right side wall from the center plane, seen from the nipple end (-Y)'
LEFT = 'left side wall inset below T, seen from the nipple end (+Y)'
SLOPE = 'left step slope, distance from the drawn line (+Y)'
CHAMFERS = ['left (+Y) bottom chamfer, distance from the drawn line', 'right (-Y) bottom chamfer, distance from the drawn line']
CENTER = ('block cylindrical surface count', 'center holes with a pocket', 'center holes with a floor above the channel',
          'center thread depth', 'center pocket diameter')


def failed(part, names=None):
    measurement, faces, _ = crg.interpret(part, names)
    return {r[1] for r in crg.check.evaluate(part, measurement, faces).rows if r[0] is False}


def outline(part, names=None):
    return crg.interpret(part, names)[2]['Body1'][1]


POCKETED = {m for m, h in crg.reader.CENTER_HOLES.items() if h['pocket_diameter']}
SCALED = {'15': 3.1, '20': 2.6, '25': 3.7, '30': 4.5, '45': 8.6, '55': 10.2, '65': 9.2}   # sizes drawn nowhere: the smallest scaling


class SavedParts(unittest.TestCase):
    def test_revision_1_is_the_released_recipe(self):
        """Everything up to the last released row, center holes included: the correction of those is the pockets added after it
        and, for the other CRGW sizes, the depth the center-row holes are cut to."""
        for design, (last, digest) in RELEASED.items():
            commands = rev.commands(PACKAGE + design)
            for command in commands:                                             # three values became formulas with the same result
                name = command['params'].get('name') if command['command'] == 'parameters.add' else None
                if name in FORMULA_BEFORE:
                    command['params']['expression'] = FORMULA_BEFORE[name]
            released = rev.released(commands, last, new_parameters=('foot_z', 'mid_large', 'mid_thread'))
            for command in released:                             # the center row takes its own depth, which is mid_depth at size 35 and on square blocks
                if command['params'].get('name', '').startswith('MidHole'):
                    self.assertEqual((command['params']['height'], command['params']['base'][2]), ('mid_thread', 'blk_top-mid_thread'))
                    command['params']['height'], command['params']['base'][2] = 'mid_depth', 'blk_top-mid_depth'
            self.assertEqual(rev.digest(released), digest, design)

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
            names = crg.released_parameters(part)
            points = outline(part, names)
            inset, inset_r, wing, wing_z = (names[k] for k in ('inset', 'inset_r', 'wing', 'wing_z'))
            want = {0: (half - inset_r - wing, low), 1: (half - inset_r, low + wing_z), 2: (half - inset_r, level),
                    3: (half, level), 18: (inset - half, low + wing_z), 19: (inset_r + wing - half, low)}
            if model[3] != 'W':                                               # the released 0.007 W values
                self.assertAlmostEqual(inset_r, .007*2*half, msg=model)
                self.assertAlmostEqual(inset, (.007 if model[3] == 'H' else .00715)*2*half, msg=model)
            for i, point in want.items():
                self.assertLess(max(abs(a - b) for a, b in zip(point, points[i])), 1e-9, (model, i))

    def test_saved_and_new_35_flange_blocks_get_the_measured_center_holes(self):
        for code in ('CRGW35CCZAP+CS', 'CRGW35HCZ0H+KK+CS', 'CRGW35CC1R440ZAP+CS', 'CRGW35CC2R440ZAPII+CS',
                     'CRGW35HC3R1000ZAPII+DD+CS', 'CRGW35HC4R1000ZAPII+CS'):
            part = crg.reader.parse(code)
            # A saved block keeps its walls, so only their rows may fail; the center holes are right in both.
            for names, rows in ((None, set()), (crg.released_parameters(part), {RIGHT, LEFT, SLOPE, CHAMFERS[1]})):
                wanted = {f'block {i} {row}' for i in range(1, part.count + 1) for row in rows} if part.kind == 'assembly' else rows
                self.assertEqual(failed(part, names), wanted, code)
                _, faces, _ = crg.interpret(part, names)
                self.assertEqual({b for b in faces if b.startswith('Block') and b[6:].isdigit()}, {f'Block {i}' for i in range(1, part.count + 1)}, code)
                for i in range(1, part.count + 1):
                    ceilings = [f['centroid'][2] for f in faces[f'Block {i}'] if f.get('plane_normal') == [0, 0, -1] and abs(f['centroid'][1]) < 1e-9
                                and f['centroid'][2] > 35]
                    self.assertEqual([round(48 - z, 9) for z in ceilings], [7.8, 7.8], code)

    def test_saved_and_new_blocks_of_the_other_sizes_get_the_scaled_depth(self):
        """The recipe's own formulas give it, over what a saved part has stored: none of the new parameters."""
        for design in RELEASED:
            formulas = {c['params']['name']: c['params']['expression'] for c in rev.commands(PACKAGE + design)
                        if c['command'] == 'parameters.add' and c['params']['name'] in ('mid_large', 'mid_thread')}
            for model, spec in crg.reader.BLOCKS.items():
                part = crg.reader.parse(model + 'ZAP+CS')
                stored = {k: v for k, v in crg.released_parameters(part).items() if k not in formulas}
                for name in ('mid_large', 'mid_thread'):
                    stored[name] = rev.number(formulas[name], stored)
                want = SCALED[spec['size']] if model.startswith('CRGW') and spec['size'] != '35' else stored['mid_depth']
                self.assertAlmostEqual(stored['mid_thread'], want, places=9, msg=(design, model))

    def test_the_checker_fails_the_height_T_at_the_other_sizes(self):
        for size in SCALED:
            part = crg.reader.parse(f'CRGW{size}CCZAP+CS')
            self.assertEqual(failed(part), set(), size)
            names = crg.layout.parameters(part)
            self.assertEqual(failed(part, dict(names, mid_thread=names['mid_depth'])), {'center thread depth'}, size)

    def test_no_other_block_gets_a_pocket(self):
        seen = {}
        for code in crg.codes()[0]:
            part = crg.reader.parse(code)
            if part.kind == 'rail':
                continue
            for names in (crg.layout.parameters(part), crg.released_parameters(part)):
                cmds = crg.recipe(crg.DESIGNS[part.kind])
                on = {c['params']['name'] for c in cmds if c['params'].get('name', '').startswith('MidPocket')} - crg.ruled_off(cmds, names)
                want = {f'MidPocket{i}_{j}' for i in range(1, part.count + 1) for j in (1, 2)} if part.model in POCKETED else set()
                self.assertEqual(on, want, code)
            seen.setdefault(part.model in POCKETED, set()).add((part.kind, part.count))
        self.assertEqual(seen[False], {('block', 1), *(('assembly', n) for n in (1, 2, 3, 4))})

    def test_the_pocket_numbers_are_the_data(self):
        self.assertEqual({(m, h['thread_depth'], h['pocket_diameter']) for m, h in crg.reader.CENTER_HOLES.items() if m in POCKETED},
                         {('CRGW35CC', '7.8', '14'), ('CRGW35HC', '7.8', '14')})
        for design in RELEASED:
            for c in rev.commands(PACKAGE + design):
                if c['params'].get('name', '').startswith('MidPocket'):
                    self.assertEqual((c['params']['diameter'], c['params']['height']), (14, 'blk_top-7.8 mm-cz5+1 mm'))


    def test_the_saved_change_in_ci_is_the_two_pockets(self):
        """tools/rebuild-check --saved-change: per hole a 14 mm disk from the channel roof up to the old floor, a ring above it to 7.8 deep."""
        workflow = (ROOT/'.github/workflows/generator.yml').read_text()
        for code, design in (('CRGW35CCZAP+CS', 'crg-block'), ('CRGW35HCZAP+KK+CS', 'crg-block'), ('CRGW35CC2R440ZAPII+CS', 'crg-set')):
            part = crg.reader.parse(code)
            names = crg.released_parameters(part)
            floor = names['blk_top'] - names['mid_depth']
            volume = math.pi*(7**2*(floor - names['cz5']) + (7**2 - (names['tap_dia']/2)**2)*(names['blk_top'] - 7.8 - floor))
            change = f'{-2*part.count*volume:.3f}'
            self.assertRegex(workflow, rf'(?s){design}" --old-ref "\$CRG_010" --code (?:"\$code"|{re.escape(code)}) '
                                       rf'--corrected-now --saved-change {re.escape(change)}\n', code)


class NewShape(unittest.TestCase):
    def test_the_right_wall_is_flush_and_the_left_one_steps_in_at_every_size(self):
        for model, spec in crg.reader.BLOCKS.items():
            part = crg.reader.parse(model + 'ZAP+CS')
            half = float(spec['W'])/2
            inset = crg.layout.parameters(part)['inset']
            points = outline(part)
            self.assertGreater(inset, 0, model)
            self.assertEqual({points[i][0] for i in (15, 16, 17, 18)}, {-half}, model)
            self.assertEqual({points[i][0] for i in (1, 2)}, {half - inset}, model)
            self.assertEqual({points[i][0] for i in (3, 4)}, {half}, model)
            self.assertEqual(failed(part), set(), model)

    def test_both_bottom_chamfers_are_on_the_drawn_line(self):
        """Size 35 in mm, +Y is the left seen from the nipple end. pp.183 and 184: 1.0 by 1.0 left, 1.5 by 1.5 right,
        both ending 33.5 from the center plane. p.185: the left one starts 18.46 and the right one 18.96 above the base."""
        for code, left, right, foot in (('CRGH35CA', (34.5, 7.5), (-35, 8.0), 33.5),
                                        ('CRGL35CA', (34.5, 7.5), (-35, 8.0), 33.5),
                                        ('CRGW35CC', (49.5, 18.46), (-50, 18.96), 37.54)):
            p = outline(crg.reader.parse(code + 'ZAP+CS'))
            for got, want in ((p[0], (foot, 6.5)), (p[1], left), (p[18], right), (p[19], (-foot, 6.5))):
                self.assertLess(max(abs(a - b) for a, b in zip(got, want)), .006, code)

    def test_revision_2_is_the_only_change_of_side(self):
        """Only the section of the steel body reads the revision, in every block of both designs."""
        for design, blocks in (('crg-block', 1), ('crg-set', 4)):
            cmds = rev.commands(PACKAGE + design)
            changed = [a for a, b in zip(rev.at(cmds, 1), rev.at(cmds, 2)) if a != b]
            self.assertEqual([c['command'] for c in changed], ['sketch.line']*blocks, design)

    def test_the_readers_pass_the_newest_revision_and_the_checked_values(self):
        for code in crg.codes()[0]:
            part = crg.reader.parse(code)
            design, refusal = rhai_reader.read(str(crg.GEN), code)
            self.assertIsNone(refusal, code)
            values = rhai_reader.readers(str(crg.GEN))[design].parse(code)[0]['parameters']
            wanted = crg.layout.parameters(part)
            self.assertEqual(set(values) - {'ordering'}, set(wanted) - set(crg.layout.FORMULAS) - set(crg.layout.CENTER_FORMULAS), code)
            for name in set(wanted) - set(crg.layout.FORMULAS) - set(crg.layout.CENTER_FORMULAS):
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
        self.assertIn('4.5 mm deep: scaled from the drawing of another size, may differ from the real block', text('CRGW30CCZAP+CS'))
        self.assertNotIn('center-row', text('CRGL35CAZAP+CS'))


class Checker(unittest.TestCase):
    def test_the_released_section_fails_for_every_block(self):
        for model in crg.reader.BLOCKS:
            part = crg.reader.parse(model + 'ZAP+CS')
            rows = failed(part, crg.released_parameters(part))
            self.assertIn(RIGHT, rows, model)
            self.assertTrue(rows & {LEFT, *CHAMFERS}, model)

    def test_the_mirrored_section_fails_for_every_block(self):
        for model in crg.reader.BLOCKS:
            part = crg.reader.parse(model + 'ZAP+CS')
            measurement, faces, _ = crg.interpret(part)
            rows = crg.check.evaluate(part, crg.mirrored(measurement), crg.mirrored(faces)).rows
            # Both bottom chamfers lie on one mirrored line; the walls tell the sides apart.
            # Without the slope on the left, T has no face on CRGH and CRGW (CRGL declares T a gap); a flange block's T1 goes with it.
            lost = {'CRGH': {'T'}, 'CRGL': set(), 'CRGW': {'T', 'T1'}}[model[:4]]
            self.assertEqual({r[1] for r in rows if r[0] is False}, {RIGHT, LEFT, SLOPE} | lost, model)

    def test_a_square_left_step_fails(self):
        """pp.183-185 draw the step as a 0.5 by 0.5 slope at size 35: CRGH Z 43 to 42.5, CRGW Z 36 to 35.5, CRGL Z 43 to 42.5."""
        for model in crg.reader.BLOCKS:
            part = crg.reader.parse(model + 'ZAP+CS')
            names = crg.layout.parameters(part)
            self.assertEqual(failed(part, dict(names, ld=names['ls'])), {SLOPE}, model)
        for code, top, inset in (('CRGH35CA', 43.0, 34.5), ('CRGW35CC', 36.0, 49.5), ('CRGL35CA', 43.0, 34.5)):
            points = outline(crg.reader.parse(code + 'ZAP+CS'))
            for got, want in ((points[2], (inset, top - .5)), (points[3], (inset + .5, top))):
                self.assertLess(max(abs(a - b) for a, b in zip(got, want)), .002, code)

    def test_a_wrong_left_side_fails(self):
        part = crg.reader.parse('CRGL35CAZAP+CS')
        names = crg.layout.parameters(part)
        self.assertEqual(failed(part, dict(names, inset=0.)), {LEFT, SLOPE, CHAMFERS[0]})
        self.assertEqual(failed(part, dict(names, foot_z=0.)), {CHAMFERS[0]})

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
