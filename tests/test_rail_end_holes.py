"""No rail ends in a cut mounting hole: E is more than half the widest hole for every length a generator accepts, and HIWIN RG refuses
the others with the nearest lengths that work."""
import importlib
import json
import math
import re
import unittest

from tests import hiwin_rhai as rhai

FOLDER = 'vendors/hiwin/rg/guideway'
RELEASED = '1d14a8d5'           # hiwin.rg.guideway 0.2.3: accepted every length from 100 to 4000 mm
SAVED_ROW = 'RGH25CA4R1021.5ZBSPIII+KK/E2+RC'
# code: (E, hole, the lengths the refusal names)
REFUSED = {
    'RGR25R995': ('2.5', '11 mm counterbore', '990 mm or 1000 mm'),
    'RGR25R1001': ('5.5', '11 mm counterbore', '1000 mm or 1002 mm'),
    'RGR25T995': ('2.5', 'M6 thread', '990 mm or 997 mm'),
    'RGR45R1000': ('1.25', '20 mm counterbore', '997.5 mm or 1018 mm'),
    'RGR65R1000': ('12.5', '26 mm counterbore', '975 mm or 1002 mm'),
    'RGR65R100': ('12.5', '26 mm counterbore', '102 mm'),
    'RGR65R4000': ('12.5', '26 mm counterbore', '3975 mm'),
    'RGH25CA3R1119.5Z0PII+ZZ/E2+RC': ('4.75', '11 mm counterbore', '1110 mm or 1120 mm'),
    SAVED_ROW: ('0.75', '11 mm counterbore', '1020 mm or 1030 mm'),
}
STANDARD = {                    # printed p.165, Table 2-9-29
    '15': (160, 220, 340, 460, 580, 700, 940, 1120, 1360, 4000), '20': (220, 280, 340, 460, 640, 820, 1000, 1180, 1360, 4000),
    '25': (220, 280, 340, 460, 640, 820, 1000, 1240, 1600, 4000), '30': (280, 440, 600, 760, 1000, 1640, 2040, 2520, 3000, 4000),
    '35': (280, 440, 600, 760, 1000, 1640, 2040, 2520, 3000, 4000), '45': (570, 885, 1200, 1620, 2040, 2460, 2985, 3090, 3982.5),
    '55': (780, 1020, 1260, 1500, 1980, 2580, 2940, 3060, 3960), '65': (1270, 1570, 2020, 2620, 3970)}


def module(folder, name):
    return importlib.import_module(f'vendors.{folder}.src.{name}')


rg = module('hiwin.rg.guideway', 'catalogue')


def widest(rail, mount):
    return rail['D'] if mount == 'R' else rail['tap']


class EveryRailGenerator(unittest.TestCase):
    def accepted(self, parse, lengths):
        """[(length, what the checker reads)] of the lengths it accepts."""
        found = []
        for length in lengths:
            try:
                found.append((length, parse(length)))
            except ValueError:
                continue
        self.assertGreater(len(found), 1)
        return found

    def whole(self, name, diameter, ends):
        for length, end in ends:
            self.assertGreater(end, diameter / 2, f'{name}, {length} mm')

    def test_rails_with_a_free_length(self):
        eg, hg = module('hiwin.eg.guideway', 'catalogue'), module('hiwin.hg.guideway', 'catalogue')
        mgn, mgw = module('hiwin.mg.rail-set', 'catalogue'), module('hiwin.mg.rail-set', 'mgw')
        ldo = module('ldo.mgn.rail-set', 'catalogue')
        steel = {size: 'M' if rail['steel'] == 'stainless' else '' for size, rail in mgw.RAILS.items()}
        codes = [(eg, 'EGR{}R{}', eg.RAILS, 'D'), (hg, 'HGR{}R{}', hg.RAILS, 'D'), (hg, 'HGR{}T{}', hg.RAILS, 'D'),
                 (rg, 'RGR{}R{}', rg.RAILS, 'D'), (rg, 'RGR{}T{}', rg.RAILS, 'tap'), (mgn, 'MGN{}C1R{}Z0C', mgn.RAILS, 'D'),
                 (ldo, 'SLR{}C-1R-{}', ldo.RAILS, 'D')]
        for reader, code, rails, hole in codes:
            for size, rail in rails.items():
                with self.subTest(code=code, size=size):
                    parts = self.accepted(lambda length: reader.parse(code.format(size, length)), range(30, 700))
                    self.whole(code, rail[hole], [(length, part.end_distance) for length, part in parts])
        for size, rail in mgw.RAILS.items():
            with self.subTest(code='MGW', size=size):
                parts = self.accepted(lambda length: mgw.parse(f'MGW{size}C1R{length}Z0C{steel[size]}'), range(30, 700))
                self.whole('MGW', rail['D'], [(length, part.end_distance) for length, part in parts])

    def test_rails_that_refused_cut_ends_before(self):
        qe, qw, we = module('hiwin.qe.guideway', 'guideway'), module('hiwin.qw.guideway', 'catalogue'), module('hiwin.we.guideway', 'catalogue')
        for key in ('QEH15CA', 'QEH20CA', 'QEH25CA', 'QEH30CA', 'QEH35CA'):
            hole, pitch = float(qe.BLOCKS[key]['D']), float(qe.BLOCKS[key]['P'])
            self.whole(key, hole, self.accepted(lambda length: qe.rail_layout(length, pitch, hole)[1], range(100, 700)))
        for size in qw.RAILS:
            hole = float(next(r['value'] for r in qw.DIMENSIONS if r['model'] == f'QWH{size}CA' and r['label'] == 'D'))
            self.whole(f'QW{size}', hole, self.accepted(lambda length: qw.parse(f'QWH{size}CA1R{length}ZAC').rail_holes()[0], range(100, 700)))
        for size in we.LENGTHS:
            holes = {'R': float(we.BLOCKS[f'WEH{size}CA']['D']), 'T': float(re.match(r'M([0-9.]+)', we.BOTTOM[size]['S'])[1])}
            for mount, hole in holes.items():
                parts = self.accepted(lambda length: we.parse(f'WER{size}{mount}{length}C'), range(100, 700))
                self.whole(f'WER{size}{mount}', hole, [(length, we.rail_layout(size, length)[1]) for length, _ in parts])

    def test_rails_with_the_printed_end_distance_only(self):
        for folder, name in (('hiwin.cg.guideway', 'guideway'), ('hiwin.crg.guideway', 'guideway'), ('hiwin.qh.guideway', 'catalogue'),
                             ('hiwin.qr.guideway', 'guideway')):
            for size, rail in module(folder, name).RAILS.items():
                self.assertGreater(float(rail['E']), float(rail['D']) / 2, f'{folder} {size}')
        ag = module('hiwin.ag.guideway', 'catalogue')
        for model, spec in ag.SIZES.items():
            self.assertGreater(float(ag.LENGTHS[model[2:4]]['end']), float(spec['D']) / 2, model)

    def test_misumi_rails_cut_to_length_and_with_a_cut_end(self):
        guide = module('misumi.sselb.miniature-guide', 'catalogue')
        for size, row in guide.SIZES.items():
            tapped, cut = guide.OPTIONS[size]['MC'], guide.OPTIONS[size]['cut']
            for code, hole in ((f'SSELB{size}-{{}}', row['d2']), (f'SSELBL{size}-{{}}', row['d2']), (f'SSELBL{size}-{{}}-MC', float(tapped[1:])),
                               (f'SSELB{size}-{{}}-LLC', row['d2']), (f'SSELB{size}-{{}}-RLC', row['d2'])):
                if cut is None and code.endswith('LC'):
                    continue
                with self.subTest(code=code):
                    parts = self.accepted(lambda length: guide.parse(code.format(length)), range(30, 701))
                    self.whole(code, hole, [(length, min(part.end_left, part.end_right)) for length, part in parts])


class RollerGuideway(unittest.TestCase):
    def refusal(self, code):
        with self.assertRaises(rg.NotModelled) as raised:
            rg.parse(code)
        return str(raised.exception)

    def test_only_lengths_with_cut_end_holes_are_refused(self):
        for size, rail in rg.RAILS.items():
            for mount in 'RT':
                hole = widest(rail, mount)
                for step in range(200, 8001):
                    length = step / 2
                    beyond = math.fmod(length, rail['P'])         # what is left past the last whole pitch: 2E of a length that is not standard
                    standard = math.fmod(length - 2 * rail['Es'], rail['P']) == 0
                    try:
                        rg.parse(f'RGR{size}{mount}{length:g}')
                        refused = False
                    except rg.NotModelled:
                        refused = True
                    self.assertEqual(refused, 0 < beyond <= hole and not standard, f'RGR{size}{mount}{length:g}')

    def test_the_refusal_names_the_end_distance_and_the_nearest_lengths(self):
        for code, (end, hole, near) in REFUSED.items():
            with self.subTest(code=code):
                message = self.refusal(code)
                self.assertTrue(message.startswith('p.165: on a '))
                self.assertIn(f'E = {end} mm from the rail ends, so the {hole} runs into the end face; nearest rail length that works: {near};', message)
                for length in re.findall(r'[\d.]+(?= mm)', near):
                    rg.parse(code[:5] + re.sub(r'([RT])[\d.]+', rf'\g<1>{length}', code[5:], count=1))

    def test_no_nearer_whole_length_works(self):
        for size, rail in rg.RAILS.items():
            for mount in 'RT':
                for length in range(100, 4001):
                    count, end = rg.holes_for(length, rail['P'], rail['Es'])
                    if end > widest(rail, mount) / 2:
                        continue
                    near = rg.working_lengths(length, rail, mount)
                    self.assertTrue(near)
                    for good in near:
                        self.assertGreater(rg.holes_for(good, rail['P'], rail['Es'])[1], widest(rail, mount) / 2, (size, mount, length, good))
                    low, high = min([*near, length]), max([*near, length])
                    for between in range(math.floor(low) + 1, math.ceil(high)):
                        self.assertLessEqual(rg.holes_for(between, rail['P'], rail['Es'])[1], widest(rail, mount) / 2, (size, mount, length, between))

    def test_a_named_length_holds_the_ordered_blocks(self):
        rail = rg.RAILS['25']
        self.assertEqual(rg.working_lengths(995, rail, 'R', 980), [990, 1000])
        self.assertEqual(rg.working_lengths(995, rail, 'R', 992), [1000])

    def test_one_hole_less_is_no_way_out(self):
        for size, rail in rg.RAILS.items():
            for length in range(150, 4001):
                count, end = rg.holes_for(length, rail['P'], rail['Es'])
                if end <= rail['D'] / 2:
                    self.assertGreater((length - (count - 2) * rail['P']) / 2, rail['P'] / 2, (size, length))

    def test_every_printed_standard_length_stays(self):
        for size, lengths in STANDARD.items():
            for length in lengths:
                for mount in 'RT':
                    self.assertEqual(rg.parse(f'RGR{size}{mount}{length:g}').end_distance, rg.RAILS[size]['Es'])


class CodeReaders(unittest.TestCase):
    def test_reader_and_checker_give_the_same_words(self):
        # those after REFUSED are not in codes.txt, so no tables/refusals.csv has them: the reader works the message out
        codes = [*REFUSED, 'RGR15R1235.5', 'RGR20T3004', 'RGR25R1000.5', 'RGR30R1010', 'RGR35T1601.5H', 'RGR45T2102', 'RGR55R3961P+RC', 'RGR65T3975.5',
                 'RGH25CA1R1001ZAP', 'RGW45CC2R1477ZAP', 'RGH65HA4R1505ZBP', 'RGW30HC3T1204Z0H+KK', 'RGW55CC4R1501ZAP+DD']
        for code in codes:
            with self.subTest(code=code):
                with self.assertRaises(rg.NotModelled) as raised:
                    rg.parse(code)
                answers = [reader.parse(code) for reader in rhai.readers(rhai.ROOT / FOLDER).values()]
                answers = [answer for answer in answers if answer is not None]
                self.assertTrue(answers)
                self.assertEqual({answer[1] for answer in answers}, {str(raised.exception)})      # whichever design is asked first

    def test_the_lengths_next_to_them_are_built(self):
        for code in ('RGR25R990', 'RGR25R1000', 'RGR25R1002', 'RGR25T997', 'RGR45R997.5', 'RGR45R1018', 'RGR65R975', 'RGR65R1002', 'RGH25CA3R1120ZAP'):
            with self.subTest(code=code):
                got, refusal = rhai.read(rhai.ROOT / FOLDER, code)
                self.assertIsNone(refusal)
                self.assertAlmostEqual(float(got['parameters']['rail_end']), rg.parse(code).end_distance)

    @unittest.skipUnless(rhai.has_commit(RELEASED), 'needs the released commit')
    def test_the_released_version_accepted_them(self):
        for code in REFUSED:
            with self.subTest(code=code):
                self.assertIsNone(rhai.read(rhai.released(FOLDER, RELEASED), code)[1])


class SavedParts(unittest.TestCase):
    """A part in a design is rebuilt from its row and parameters, without the code reader: the row must stay."""

    def test_the_row_named_after_a_refused_length_stays(self):
        recipe = json.loads((rhai.ROOT / FOLDER / 'parametric/rg-set-4/rg-set-4.recipe.json').read_text())
        rows = [c['params']['name'] for c in recipe['commands'] if c['command'] == 'config.row']
        self.assertEqual(rows, [SAVED_ROW, 'RGW45CC4T1500ZBP'])
        self.assertEqual(rhai.read(rhai.ROOT / FOLDER, 'RGH25CA4R4000ZAP')[0]['configuration'], SAVED_ROW)

    def test_editing_it_starts_from_a_code_that_is_accepted(self):
        for name in ('rg-set-1', 'rg-set-2', 'rg-set-3', 'rg-set-4'):
            recipe = json.loads((rhai.ROOT / FOLDER / f'parametric/{name}/{name}.recipe.json').read_text())
            for row in [c['params']['name'] for c in recipe['commands'] if c['command'] == 'config.row']:
                with self.subTest(design=name, row=row):
                    fields = rhai.readers(rhai.ROOT / FOLDER)[name].function('fields', [row, {}])
                    rg.parse(fields['series'] + fields['ordering_code'])


if __name__ == '__main__':
    unittest.main()
