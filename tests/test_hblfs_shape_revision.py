"""MISUMI HBLFS brackets. Shape revision 2 (0.2.0): a saved HBLFS8 keeps its released 5.5 mm rib, a new one has the measured 4.4 mm.
Shape revision 3 (0.3.0): a saved bracket with option C keeps its plain side walls, a new one has the two M5 cover taps.
No SolidCraft needed (tools/rebuild-check proves the same on saved designs)."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import rhai_reader, shape_revision as rev, thread_picks
from vendors.misumi.hblfs.bracket.src import bracket, check

GEN = ROOT/'vendors/misumi/hblfs/bracket'
DESIGN = 'vendors/misumi/hblfs/bracket/parametric/hblfs-bracket'
RELEASED = 'adfcbc3b436c0a7940f979feba1d929884e81a623faa80ba1c59148600b49c3b'       # the recipe of 0.1.2 to 0.1.7


def walls(width, rib, right=None):
    """What model.faces says of the flat walls square to the width: two outer, two in the pocket, and the sides of a tab on each leg."""
    xs = [(0, -9, 9), (rib, -14, 14), (width-(rib if right is None else right), -14, 14), (width, -9, 9)]
    tabs = [(x, y, z) for x in (width/2-5, width/2+5) for y, z in ((1, 7), (-7, -1))]
    return [{'plane_normal': [1, 0, 0], 'centroid': list(c)} for c in xs+tabs]


FEATURES = ['CoverTapLeft', 'CoverThreadLeft', 'CoverTapRight', 'CoverThreadRight']


def bore(x, at=(-12, 12), d=4.2):
    return {'cylinder': {'axis': [1, 0, 0], 'origin': [x, *at], 'radius': d/2}, 'centroid': [x, *at]}


def thread(low, high, at=(-12, 12), size='M5'):
    """What model.threads says: start and end along the axis from the axis point."""
    return {'designation': size, 'axis': [1, 0, 0], 'axis_point': [low, *at], 'start': 0, 'end': high-low}


def cover(code, faces, threads):
    """{row name: (result, measured)} of the rows about the cover taps."""
    return {r[1]: (r[0], r[3]) for r in check.evaluate(bracket.parse(code), {}, faces, [None]*2, threads).rows
            if 'cover tap' in r[1] or r[1] == 'threads in all'}


def drawn(size):
    """The bores and threads of a right part: (faces, threads)."""
    width, rib = check.SPEC[size]['width'], check.RIB[size]
    spans = [(0, rib), (width-rib, width)]
    return [bore((a+b)/2) for a, b in spans], [thread(a, b) for a, b in spans]


def ribs(code, faces):
    return [r[0] for r in check.evaluate(bracket.parse(code), {}, faces, [None]*2).rows if r[1].startswith('rib thickness')]


class ShapeRevision(unittest.TestCase):
    def setUp(self):
        self.cmds = rev.commands(DESIGN)

    def rows(self, revision):
        return {c['params']['name']: c['params']['values'] for c in rev.at(self.cmds, revision) if c['command'] == 'config.row'}

    def test_revision_1_is_the_released_recipe(self):
        self.assertEqual(rev.digest(rev.released(self.cmds, '8', ('cover', 'cover_tap_d'))), RELEASED)
        added = rev.added(self.cmds, '8')
        self.assertEqual([c['params']['name'] for c in added if c['command'].startswith('solid.')], FEATURES)
        self.assertEqual({c['command'] for c in added}, {'solid.cylinder', 'solid.thread', 'timeline.suppress', 'config.rule'})

    def test_the_taps_are_off_until_revision_3_and_without_option_c(self):
        added = rev.added(self.cmds, '8')
        self.assertEqual(sorted(c['params']['feature'] for c in added if c['command'] == 'timeline.suppress' and c['params']['suppressed']),
                         sorted(FEATURES))
        rules = [r for c in added if c['command'] == 'config.rule' for r in c['params']['rules']]
        ops = {'eq': lambda a, b: a == b, 'ge': lambda a, b: a >= b}

        def true(c, given):
            if c['type'] == 'not':
                return not true(c['condition'], given)
            if c['type'] == 'all':
                return all(true(x, given) for x in c['conditions'])
            return ops[c['operator']](given[c['parameter']], float(c['expression']))
        for revision in (1, 2, 3):
            for option in (0, 1):
                given = {'shape_revision': revision, 'cover': option}
                effects = [(r['effect']['feature'], r['effect']['value']) for r in rules if true(r['condition'], given)]
                self.assertEqual(effects, [(f, not (option == 1 and revision == 3)) for f in FEATURES], given)
        self.assertEqual([c['params']['expression'] for c in self.cmds if c['command'] == 'parameters.add' and c['params']['name'] == 'cover'], ['0'])

    def test_the_taps_go_through_the_side_walls_where_the_page_puts_them(self):
        """2019 US pp.2735 and 2777: M5, 12 from both mounting faces, open on both faces of each wall; clear of the casting's edge."""
        added = {c['params']['name']: c['params'] for c in rev.added(self.cmds, '8') if c['command'].startswith('solid.')}
        for size, row in self.rows(3).items():
            values = {k.removeprefix('param:'): float(v) for k, v in row.items() if k.startswith('param:')}
            values['cover_tap_d'] = float(check.COVER[size]['drill'])
            width, rib = values['width'], values['rib']
            for name, wall, pocket in (('CoverTapLeft', (0, rib), width-rib), ('CoverTapRight', (width-rib, width), rib)):
                p = added[name]
                x, y, z = (rev.number(v, values) for v in p['base'])
                end = x + rev.number(p['height'], values)
                self.assertEqual((p['axis'], p['operation'], y, z), ('X', 'cut', -12, 12))
                self.assertTrue(x < wall[0] and end > wall[1], (size, name))
                self.assertTrue(end < pocket if name == 'CoverTapLeft' else x > pocket, (size, name))       # never touches the other wall
                self.assertEqual(rev.number(p['diameter'], values), 4.2)
            edge = (12 + 12 - values['leg'] - values['outer_toe'])/2**.5 if size == '6' else (12 - values['curve_mid'])*2**.5
            self.assertLess(edge, -2.5)
        self.assertEqual([c['params']['expression'] for c in self.cmds if c['params'].get('name') == 'cover_tap_d'], ['4.2'])
        for name in ('CoverThreadLeft', 'CoverThreadRight'):
            # 'full' would run the thread through both side walls: the two bores share one axis
            self.assertEqual((added[name]['designation'], added[name]['extent'], added[name]['length']), ('M5', 'length', 'rib'))

    def test_each_thread_is_picked_on_its_own_bore(self):
        self.assertEqual(thread_picks.check_picks(self, self.cmds, DESIGN), 2)
        for thread, bore_name in zip(thread_picks.picks(self.cmds), ('CoverTapLeft', 'CoverTapRight')):
            p, values, live = thread
            self.assertEqual([c['name'] for c in thread_picks.walls(thread_picks.pick_of(p), live)], [bore_name])
            outside = p['from'][0]                              # the thread starts at the outer side face
            self.assertTrue(outside < 0 if bore_name == 'CoverTapLeft' else outside > values['width'], bore_name)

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
        newest = max(re.findall(r"ge\(shape_revision, (\d+)\)|'shape_revision', 'operator': 'ge', 'expression': '(\d+)'", str(self.cmds)),
                     key=lambda pair: int(pair[0] or pair[1]))
        newest = newest[0] or newest[1]
        reader = rhai_reader.readers(GEN)['hblfs-bracket']
        for code in ('HBLFS8', 'HBLFSB8', 'HBLFS8-C-SEC', 'HBLFS6'):
            reply, refusal = reader.parse(code)
            self.assertIsNone(refusal)
            self.assertEqual(reply['parameters']['shape_revision'], newest)

    def test_the_reader_turns_the_taps_on_for_option_c_only_and_says_so(self):
        reader = rhai_reader.readers(GEN)['hblfs-bracket']
        for code, on in (('HBLFS6', '0'), ('HBLFSB8-SET', '0'), ('HBLFS6-SEC', '0'), ('HBLFS6-C', '1'), ('hblfsb8-c', '1'), ('HBLFS8-C-SEC', '1')):
            reply, refusal = reader.parse(code)
            self.assertIsNone(refusal)
            self.assertEqual(reply['parameters']['cover'], on, code)
            self.assertEqual('M5 cover tap' in reply['properties']['description'], on == '1', code)

    def test_the_description_names_what_a_set_code_leaves_out(self):
        reader = rhai_reader.readers(GEN)['hblfs-bracket']
        for row in bracket.ACCESSORIES.values():
            for option in ('', '-C'):
                code = f"HBLFS{row['size']}{option}-{row['suffix']}"
                reply, refusal = reader.parse(code)
                self.assertIsNone(refusal)
                self.assertIn(f"not modeled: {row['screw_qty']} x {row['screw']} and {row['nut_qty']} x {row['nut']}.", reply['properties']['description'], code)
        for code in ('HBLFS6', 'HBLFSB8-C'):
            self.assertNotIn('of the set', reader.parse(code)[0]['properties']['description'], code)

    def test_the_proof_pages_do_not_deny_the_taps(self):
        for size in ('6', '8'):
            text = (GEN/f'PROOF-HBLFS{size}.md').read_text(encoding='utf-8')
            self.assertNotIn('cover taps at 12 from heel are not modeled', text)
            self.assertIn('Option C: M5 cover taps at 12 from heel go through each side wall', text)

    def test_the_checker_passes_two_taps_through_the_walls(self):
        for code, size in (('HBLFS6-C', '6'), ('HBLFSB8-C', '8')):
            rows = cover(code, *drawn(size))
            self.assertEqual({r[0] for name, r in rows.items() if 'bore' not in name}, {True}, rows)
            self.assertEqual([r for name, r in rows.items() if 'bore' in name], [('GAP', '4.2000')]*2)

    def test_the_checker_fails_the_released_part_with_option_c(self):
        for code in ('HBLFS6-C', 'HBLFS8-C'):
            rows = cover(code, [], [])
            self.assertEqual({r[0] for r in rows.values()}, {False}, rows)

    def test_the_checker_fails_a_missing_moved_short_or_wrong_tap(self):
        faces, threads = drawn('8')
        for name, bad in (('threads in all', threads[:1]), ('right cover tap thread', threads[:1]),
                          ('left cover tap thread', [thread(0, 4.4, size='M6'), threads[1]]),
                          ('left cover tap to', [thread(0, 3), threads[1]]),
                          ('right cover tap from', [threads[0], thread(27, 30)]),
                          ('left cover tap from the base face', [thread(0, 4.4, at=(-12, 12.01)), threads[1]]),
                          ('left cover tap thread', [thread(0, 4.4, at=(-15, 12)), threads[1]])):
            self.assertFalse(cover('HBLFS8-C', faces, bad)[name][0], name)

    def test_the_checker_fails_threads_that_run_through_both_walls(self):
        """The two bores share one axis: a thread of full extent on either one covers both walls and the pocket between them."""
        for code, size in (('HBLFS6-C', '6'), ('HBLFS8-C', '8')):
            width, (faces, _) = check.SPEC[size]['width'], drawn(size)
            back = {'designation': 'M5', 'axis': [-1, 0, 0], 'axis_point': [width, -12, 12], 'start': 0, 'end': width}
            rows = cover(code, faces, [thread(0, width), back])
            self.assertEqual({name for name, r in rows.items() if r[0] is True}, {'threads in all'}, rows)

    def test_a_thread_given_from_its_far_side_reads_the_same(self):
        faces, (left, _) = drawn('8')
        right = {'designation': 'M5', 'axis': [-1, 0, 0], 'axis_point': [30, -12, 12], 'start': 0, 'end': 4.4}
        self.assertEqual(cover('HBLFS8-C', faces, [left, right]), cover('HBLFS8-C', *drawn('8')))

    def test_a_bracket_without_option_c_has_no_taps(self):
        heel_round = bore(15, d=6)                               # the 8 series has its inner heel round on the axis of the taps
        for code, size in (('HBLFS6', '6'), ('HBLFS8-SEC', '8')):
            self.assertEqual(cover(code, [heel_round], []), {'cover taps (option C not ordered)': (True, '0')})
            self.assertEqual(cover(code, *drawn(size))['cover taps (option C not ordered)'][0], False)
        faces, threads = drawn('8')
        self.assertEqual(cover('HBLFS8-C', [heel_round, *faces], threads), cover('HBLFS8-C', faces, threads))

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
