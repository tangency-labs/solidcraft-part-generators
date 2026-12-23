"""HIWIN QW shape revision 2 (end caps of the flange blocks) and the center-hole correction that every QWW35, WEW17 and WEW27 block gets. A saved
block keeps everything else. No SolidCraft needed (tools/rebuild-check proves the same on saved designs)."""
import csv
import itertools
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import shape_revision as rev, test_hiwin_qw_recipe as qw, test_hiwin_we_carriage as we

QW = 'vendors/hiwin/qw/guideway/parametric/'
LAST = 'QWW35CC'                                                   # the last released configuration row of both QW designs
# SHA-256 of the released recipe (QW 0.1.3, WE 0.1.6), evaluated for every size, without the holes that are corrected for everyone
QW_RELEASED = {'qw-block': '7c091c197f28da452dd231eb17414dbdfd0eeca11fc542bfb40cdde6c3e0cb23', 'qw-assembly': '915c495d47ae1d98133dd1b7f0a6525da824eccb2ffa9a71eb3ab42de9610029'}
WE_RELEASED = '21e18e9ed0774825c2c7c443735119357f4001f1cc8cade5d53d4f02dfb5e7c2'
WE_HOLES = ('MountCenterFrontHole', 'MountCenterFrontHoleLower', 'MountCenterBackHole', 'MountCenterBackHoleLower')
WE_CORRECTED = ('WEW17CC', 'WEW27CC', 'WEW21CC', 'WEW35CC', 'WEW50CC')
WE_DRAWN = ('WEW17CC', 'WEW27CC')                                  # their own drawing, with the pocket
WE_SCALED = {'WEW21CC': 4.1, 'WEW35CC': 5.6, 'WEW50CC': 9.7}
QW_SCALED = {'QWW21CC': 4.5, 'QWW27CC': 5.7}
QW_CENTER_ROW = (*QW_SCALED, LAST)


def data(path):
    with (ROOT / 'vendors/hiwin' / path).open(newline='') as stream:
        return {(r['model'], r['name']): float(r['value']) for r in csv.DictReader(stream)}


def qw_values(design, model, revision):
    row = next(c['params']['values'] for c in rev.commands(QW + design) if c['command'] == 'config.row' and c['params']['name'] == model)
    return {**{k[6:]: v for k, v in row.items() if k.startswith('param:')}, **qw.values_for(model, design), 'shape_revision': revision}


def qw_released(design, cmds, revision=1):
    at = max(i for i, c in enumerate(cmds) if c['command'] == 'config.row' and c['params']['name'] == LAST)
    return {m: rev.evaluated(cmds[:at + 1], qw_values(design, m, revision), ('MountHoles',) if m in QW_CENTER_ROW else ()) for m in qw.MODELS}


def we_released(cmds):
    out = {}
    for name, row in we.CONFIGS.items():
        given = {'block_y': 100, 'total_l': 150, **{k[6:]: v for k, v in row.items() if k.startswith('param:')}}
        out[name] = rev.evaluated(cmds, given, WE_HOLES if name.startswith(WE_CORRECTED) else ())
    return out


def hole_volume(values):
    """mm3 that the two center-row holes of one WE block take away: each is coaxial cylinders from the top, cut at the named depths."""
    spans = []
    for c in we.COMMANDS:
        p = c['params']
        if p.get('name') in ('MountCenterFrontHole', 'MountCenterFrontHoleLower'):
            z = rev.number(p['base'][2], values)
            spans.append((z, z + rev.number(p['height'], values), rev.number(p['diameter'], values) / 2))
    floor, top = float(values['rail_h']), float(values['block_h'])           # under the rail channel's ceiling there is no block
    cuts = sorted({floor, top, *(z for s in spans for z in s[:2] if floor < z < top)})
    return 2 * sum((b - a) * math.pi * max((r for low, high, r in spans if low <= a and high >= b), default=0) ** 2
                   for a, b in zip(cuts, cuts[1:]))


def rule_on(condition, values):
    if condition['type'] == 'all':
        return all(rule_on(c, values) for c in condition['conditions'])
    if condition['type'] == 'not':
        return not rule_on(condition['condition'], values)
    a, b = values[condition['parameter']], rev.number(condition['expression'], values)
    return {'eq': abs(a - b) < 1e-9, 'ge': a >= b, 'gt': a > b}[condition['operator']]


def qw_drawn(design, model, revision):
    """-> {name: parameters as numbers} of the features added after the last released row that are not suppressed."""
    cmds = rev.commands(QW + design)
    values = {k: float(v) for k, v in qw_values(design, model, revision).items()}
    for c in cmds:
        if c['command'] == 'parameters.add' and c['params'].get('unit') != 'text' and c['params']['name'] not in values:
            values[c['params']['name']] = rev.number(c['params']['expression'], values)
    new = rev.added(cmds, LAST)
    rules = [r for c in new if c['command'] == 'config.rule' for r in c['params']['rules']]
    on = {r['effect']['feature'] for r in rules if r['effect']['value'] is False and rule_on(r['condition'], values)}
    off = {r['effect']['feature'] for r in rules if r['effect']['value'] is True and rule_on(r['condition'], values)}
    made = {c['params']['name'] for c in new if c['command'].startswith('solid.')}
    assert on | off == made and not on & off, (on, off, made)
    return {c['params']['name']: c['params'] for c in rev.evaluated(new, values) if c['command'].startswith('solid.') and c['params']['name'] in on}


class SavedParts(unittest.TestCase):
    def test_qw_revision_1_is_the_released_recipe(self):
        for design, want in QW_RELEASED.items():
            self.assertEqual(rev.digest(qw_released(design, rev.commands(QW + design))), want, design)

    def test_we_is_the_released_recipe_but_for_the_center_holes_of_the_flange_blocks(self):
        self.assertEqual(rev.digest(we_released(we.COMMANDS)), WE_RELEASED)

    def test_the_default_revision_is_1_and_no_row_sets_it(self):
        for cmds in [rev.commands(QW + design) for design in QW_RELEASED] + [we.COMMANDS]:
            self.assertEqual([c['params']['expression'] for c in cmds if c['command'] == 'parameters.add' and c['params']['name'] == 'shape_revision'], ['1'])
            self.assertFalse([c for c in cmds if c['command'] == 'config.row' and 'param:shape_revision' in c['params']['values']])


class Corrected(unittest.TestCase):
    def test_end_caps_are_narrower_from_revision_2_on(self):
        want = data('qw/guideway/data/flange-details.csv')
        for design, model in itertools.product(QW_RELEASED, qw.MODELS):
            with self.subTest(design=design, model=model):
                old, new = ({k: v for k, v in qw_drawn(design, model, r).items() if k.startswith('CapSide')} for r in (1, 2))
                self.assertEqual(old, {})
                self.assertEqual(len(new), 4 if model.startswith('QWW') else 0)
                if new:
                    right = new['CapSideFrontRight']['corner'][0]
                    left = new['CapSideFrontLeft']['corner'][0] + new['CapSideFrontLeft']['length']
                    self.assertAlmostEqual(right - left, want[model, 'cap_width'], places=6)

    def test_the_right_wall_is_flush_from_revision_2_on_and_nothing_else_of_the_section_moves(self):
        """Seen from the grease nipple end (-Y) right is +X. pp.129-130: the right side has no step."""
        for design, model in itertools.product(QW_RELEASED, qw.MODELS):
            with self.subTest(design=design, model=model):
                v = qw.values_for(model, design)
                old, new = (qw.profile(design, 'BlockSection', v, revision) for revision in (1, 2))
                chamfer = data('qw/guideway/data/flange-details.csv')[model, 'edge_chamfer'] if model.startswith('QWW') else .5
                self.assertEqual(chamfer, 1 if model == 'QWW35CC' else .5)
                top = v['assembly_height']
                for sign, points in ((-1, new[6:8]), (1, new[16:18])):     # both top corners carry the same chamfer
                    self.assertEqual(sorted(points), sorted([(sign*v['block_width']/2, top - chamfer), (sign*(v['block_width']/2 - chamfer), top)]))
                self.assertEqual(old[:6] + old[8:12], new[:6] + new[8:12])  # the rest of the left side, as released
                half = v['block_width']/2
                self.assertEqual(max(x for x, z in new), half)
                if model.startswith('QWH'):
                    self.assertEqual({x for x, z in new[18:23]}, {half})
                    self.assertAlmostEqual(new[23][0], half - (v['s_p2x'] - v['s_p3x']))
                    self.assertEqual([z for x, z in old[19:]], [z for x, z in new[19:]])
                else:                                                      # the drawn chamfer at the flange edge, then the underside
                    floor = v['assembly_height'] - v['ear']
                    self.assertEqual((new[18], new[19]), ((half, floor + chamfer), (half - chamfer, floor)))
                    self.assertEqual(old[20:], new[20:])

    def test_we_revision_2_takes_the_step_off_the_right_wall_only(self):
        """Seen from the grease nipple end (-Y) right is +X. The rule pair is added after the rows; revision 1 keeps both steps."""
        rules = [r for c in we.COMMANDS if c['command'] == 'config.rule' for r in c['params']['rules']]
        self.assertEqual({r['effect']['feature'] for r in rules}, {'SideStepRight'})
        for revision, off in ((1, False), (2, True)):
            on = [r['effect']['value'] for r in rules if rule_on(r['condition'], {'shape_revision': revision})]
            self.assertEqual(on, [off], revision)
        reader = (ROOT / 'vendors/hiwin/we/guideway/parametric/we-carriage/generator.rhai').read_text()
        self.assertIn('params.shape_revision = "2";', reader)

    def test_the_saved_change_in_ci_is_the_center_holes(self):
        """tools/rebuild-check --corrected-now --saved-change: what a link update changes in a saved WEW17CC or WEW27CC block."""
        workflow = (ROOT / '.github/workflows/generator.yml').read_text()
        for code, model, blocks in (('WEW17CCZ0H+ZZ', 'WEW17CC', 1), ('WEW27CCZ0H+ZZ', 'WEW27CC', 1), ('WEW17CC2R1000ZBUPII+KK+RC', 'WEW17CC', 2)):
            given = {'block_y': 100, 'total_l': 150, **{k[6:]: float(v) for k, v in we.CONFIGS[model + '_block'].items() if k.startswith('param:')}}
            released = we.center(dict(given), we.RELEASED_CENTER)
            corrected = we.center(dict(given))
            change = blocks * (hole_volume(released) - hole_volume(corrected))
            self.assertIn(f'--code {code} --corrected-now --saved-change {change:.3f}', workflow)

    def test_qww35_gets_the_measured_center_holes_in_both_revisions(self):
        want = data('qw/guideway/data/flange-details.csv')
        for design, model, revision in itertools.product(QW_RELEASED, qw.MODELS, (1, 2)):
            with self.subTest(design=design, model=model, revision=revision):
                made = {k: v for k, v in qw_drawn(design, model, revision).items() if k.startswith('Center')}
                self.assertEqual(len(made), 4 if model in QW_CENTER_ROW else 0)
                height = qw_values(design, model, revision)['assembly_height']
                for end in ('Front', 'Back') if model in QW_SCALED else ():
                    bore, below = made['CenterThread' + end], made['CenterPocket' + end]
                    depth = QW_SCALED[model]
                    self.assertEqual(want[model, 'center_thread'], depth)
                    self.assertAlmostEqual(height - bore['base'][2], depth, places=6)
                    self.assertAlmostEqual(bore['height'], depth, places=6)
                    self.assertAlmostEqual(height - below['base'][2], depth + 1, places=6)           # the approximate drill, not a pocket
                    self.assertLess(below['diameter'], bore['diameter'])
                for end in ('Front', 'Back') if model == LAST else ():
                    pocket = made['CenterPocket' + end]
                    self.assertAlmostEqual(height - pocket['base'][2], want[LAST, 'center_pocket_end'], places=6)
                    self.assertAlmostEqual(height - pocket['base'][2] - pocket['height'], want[LAST, 'center_thread'], places=6)
                    self.assertAlmostEqual(pocket['diameter'], want[LAST, 'center_pocket_d'], places=6)

    def test_wew17_and_wew27_get_the_measured_center_holes(self):
        want = data('we/guideway/data/center-holes.csv')
        self.assertEqual({m: v for (m, n), v in want.items() if m in WE_SCALED}, WE_SCALED)
        for name, made in we_released([c for c in we.COMMANDS if c['command'] == 'parameters.add' or c['params'].get('name') in WE_HOLES]).items():
            self.assertEqual(len(made), 0 if name.startswith(WE_CORRECTED) else 4, name)
        for name, depth in WE_SCALED.items():
            given = {'block_y': 100, 'total_l': 150, **{k[6:]: v for k, v in we.CONFIGS[name + '_block'].items() if k.startswith('param:')}}
            made = {c['params']['name']: c['params'] for c in rev.evaluated(we.COMMANDS, given) if c['params'].get('name') in WE_HOLES}
            for end in ('Front', 'Back'):
                bore, below, height = made[f'MountCenter{end}Hole'], made[f'MountCenter{end}HoleLower'], float(given['block_h'])
                self.assertAlmostEqual(bore['height'], depth, places=6)
                self.assertAlmostEqual(height - bore['base'][2], depth, places=6)
                self.assertAlmostEqual(below['base'][2] + below['height'], bore['base'][2], places=6)
                self.assertLess(below['diameter'], bore['diameter'])
        for name in WE_DRAWN:
            given = {'block_y': 100, 'total_l': 150, **{k[6:]: v for k, v in we.CONFIGS[name + '_block'].items() if k.startswith('param:')}}
            made = {c['params']['name']: c['params'] for c in rev.evaluated(we.COMMANDS, given) if c['params'].get('name') in WE_HOLES}
            for end in ('Front', 'Back'):
                pocket, height = made[f'MountCenter{end}HoleLower'], float(given['block_h'])
                self.assertAlmostEqual(height - pocket['base'][2], want[name, 'center_pocket_end'], places=6)
                self.assertAlmostEqual(height - pocket['base'][2] - pocket['height'], want[name, 'center_thread'], places=6)
                self.assertAlmostEqual(pocket['diameter'], want[name, 'center_pocket_d'], places=6)

    def test_the_checker_fails_the_released_center_holes(self):
        for name in WE_CORRECTED:
            failed = [r[1] for r in we.rows(name + 'Z0H+ZZ', expressions=we.RELEASED_CENTER) if r[0] is False]
            self.assertTrue([r for r in failed if 'thread depth' in r], (name, failed))
            self.assertEqual([r for r in we.rows(name + 'Z0H+ZZ') if r[0] is False], [])


if __name__ == '__main__':
    unittest.main()
