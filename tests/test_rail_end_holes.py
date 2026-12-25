"""No rail ends in a cut mounting hole: E is more than half the widest hole for every length a generator accepts. HIWIN RG gets there by
taking one hole fewer where the pitch would put the end holes into the end faces."""
import importlib
import math
import re
import unittest

from tests import hiwin_rhai as rhai

FOLDER = 'vendors/hiwin/rg/guideway'
# code: (holes, E before the correction, holes, E now)
FEWER = {
    'RGR25R995': (34, 2.5, 33, 17.5), 'RGR25R1001': (34, 5.5, 33, 20.5), 'RGR25T995': (34, 2.5, 33, 17.5), 'RGR45R1000': (20, 1.25, 19, 27.5),
    'RGR65R1000': (14, 12.5, 13, 50), 'RGR65R4000': (54, 12.5, 53, 50), 'RGH25CA3R1119.5Z0PII+ZZ/E2+RC': (38, 4.75, 37, 19.75),
    'RGH25CA4R1021.5ZBSPIII+KK/E2+RC': (35, 0.75, 34, 15.75),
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

    def test_square_and_wide_rails(self):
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
                self.whole(f'WER{size}{mount}', hole, [(length, part.end) for length, part in parts])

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
    def test_a_cut_end_hole_costs_one_hole(self):
        for code, (count, end, fewer, farther) in FEWER.items():
            with self.subTest(code=code):
                part = rg.parse(code)
                self.assertEqual(rg.holes_for(part.rail_length, part.rail['P'], part.rail['Es']), (count, end))
                self.assertEqual((part.holes, part.end_distance), (fewer, farther))
                self.assertIn(f'E = {farther:g} mm, above the {part.rail["P"] / 2:g} mm (P/2) that p.165 gives as the maximum', part.notes[0])

    def test_every_length_has_whole_holes_and_all_others_stay(self):
        for size, rail in rg.RAILS.items():
            for mount in 'RT':
                hole, refused = widest(rail, mount), []
                for step in range(200, 8001):
                    length = step / 2
                    count, end = rg.holes_for(length, rail['P'], rail['Es'])
                    try:
                        part = rg.parse(f'RGR{size}{mount}{length:g}')
                    except rg.NotModelled:
                        refused.append(length)
                        continue
                    self.assertAlmostEqual((part.holes - 1) * rail['P'] + 2 * part.end_distance, length)
                    self.assertGreaterEqual(part.holes, 2)
                    self.assertGreater(part.end_distance, hole / 2)
                    self.assertEqual((part.holes, bool(part.notes)), (count, False) if end > hole / 2 else (count - 1, True), (size, mount, length))
                self.assertEqual(refused, [100, 100.5, 101] if (size, mount) == ('65', 'R') else [])

    def test_a_rail_without_room_for_two_holes_is_refused(self):
        for code in ('RGR65R100', 'RGR65R101'):
            with self.assertRaisesRegex(rg.NotModelled, 'no room for two whole mounting holes'):
                rg.parse(code)

    def test_every_printed_standard_length_stays(self):
        for size, lengths in STANDARD.items():
            for length in lengths:
                for mount in 'RT':
                    part = rg.parse(f'RGR{size}{mount}{length:g}')
                    self.assertEqual((part.end_distance, part.notes), (rg.RAILS[size]['Es'], []))


# Printed: pitch P, standard E, widest hole at the end (counterbore D from the top, thread from the bottom).
# EG pp.56-59, QW pp.128-130, WE pp.72-75.
EQUAL_ENDS = {
    'eg': (56, 'EGR{}R{}', {'15': (60, 20, 6), '20': (60, 20, 9.5), '25': (60, 20, 11), '30': (80, 20, 11), '35': (80, 20, 14)}),
    'qw': (128, 'QWH{}CA1R{}ZAC', {'17': (40, 15, 7.5), '21': (50, 15, 7.5), '27': (60, 20, 7.5), '35': (80, 20, 11)}),
    'we top': (72, 'WER{}R{}C', {'17': (40, 15, 7.5), '21': (50, 15, 7.5), '27': (60, 20, 7.5), '35': (80, 20, 11), '50': (80, 20, 14)}),
    'we bottom': (72, 'WER{}T{}C', {'17': (40, 15, 4), '21': (50, 15, 4), '27': (60, 20, 5), '35': (80, 20, 6), '50': (80, 20, 8)}),
}


def expected(length, pitch, standard, hole):
    """(holes, E, one hole fewer) from the printed numbers alone."""
    if (length - 2 * standard) % pitch == 0:
        return (length - 2 * standard) // pitch + 1, standard, False
    count = math.ceil(length / pitch)
    end = (length - (count - 1) * pitch) / 2
    return (count, end, False) if end > hole / 2 else (count - 1, end + pitch / 2, True)


def placed(name, part):
    """(holes, E, note) the checker reads."""
    if name == 'eg':
        return part.holes, part.end_distance, ''.join(part.notes)
    return part.rail_layout() if name == 'qw' else (part.stations, part.end, part.note)


class EqualEndRails(unittest.TestCase):
    """EG, QW and WE: every length from 100 to 4000 mm is accepted, with whole holes, and only the cut ones lose a hole."""
    def test_every_length(self):
        for name, (page, code, sizes) in EQUAL_ENDS.items():
            parse = module(f'hiwin.{name[:2]}.guideway', 'catalogue').parse
            for size, (pitch, standard, hole) in sizes.items():
                fewer = 0
                for length in range(150, 4001):
                    count, end, short = expected(length, pitch, standard, hole)
                    got = placed(name, parse(code.format(size, length)))
                    self.assertEqual(got[:2], (count, end), (name, size, length))
                    self.assertGreater(end, hole / 2)
                    self.assertGreaterEqual(count, 2)
                    self.assertEqual((count - 1) * pitch + 2 * end, length)
                    note = f'E = {end:g} mm, above the {pitch / 2:g} mm (P/2) that p.{page} gives as the maximum'
                    self.assertEqual((bool(got[2]), note in got[2]), (short, short), (name, size, length))
                    fewer += short
                self.assertGreater(fewer, 0, (name, size))

    def test_short_rails(self):
        for name, code in (('eg', 'EGR{}R{}'), ('qw', EQUAL_ENDS['qw'][1]), ('we top', 'WER{}R{}C'), ('we bottom', 'WER{}T{}C')):
            parse = module(f'hiwin.{name[:2]}.guideway', 'catalogue').parse
            for size, printed in EQUAL_ENDS[name][2].items():
                for length in range(100, 150):
                    try:
                        part = parse(code.format(size, length))
                    except ValueError as error:                     # QW: only the block, never the holes, may refuse a short rail
                        self.assertTrue(name == 'qw' and size != '17' and 'do not fit on this rail length' in str(error), (name, size, length, error))
                        continue
                    self.assertEqual(placed(name, part)[:2], expected(length, *printed)[:2], (name, size, length))

    def test_codes_txt_builds_a_shortened_rail_of_each_design(self):
        for series, codes in (('eg', ['EGR25R1025']), ('qw', ['QWH35CA1R171ZAC']), ('we', ['WER17R121C', 'WER17T121C'])):
            catalogue, lines = module(f'hiwin.{series}.guideway', 'catalogue'), (rhai.ROOT / f'vendors/hiwin/{series}/guideway/codes.txt').read_text().split('\n')
            for code in codes:
                self.assertIn(code, lines)
                self.assertTrue(placed(series, catalogue.parse(code))[2], code)

    def test_reader_and_checker_agree(self):
        codes = {'eg': ['EGR25R1025', 'EGR15R100', 'EGR35R1205.5C', 'EGR20R1008', 'EGH20CA2R1005ZAH', 'EGW35SA1R970ZAC', 'EGR25R640', 'EGR30R1000'],
                 'qw': ['QWH35CA1R171ZAC', 'QWH35CA1R172ZAC', 'QWH17CA1R121ZAC', 'QWW27CC2R1207ZAP+KK', 'QWW21CC1R580ZAC'],
                 'we': ['WER17R121C', 'WER17T121C', 'WER17T125C', 'WER50R1610P+RC', 'WEW27CC2R1207ZAP', 'WEH35CA1T965ZAC', 'WER27R1000C', 'WEW17CC2R1000ZBUPII+KK+RC']}
        names = {'eg': ('rail_count', 'rail_end'), 'qw': ('hole_count', 'end_distance'), 'we': ('hole_count', 'end_distance')}
        for series, some in codes.items():
            parse = module(f'hiwin.{series}.guideway', 'catalogue').parse
            for code in some:
                with self.subTest(code=code):
                    holes, end, note = placed(series, parse(code))
                    got, refusal = rhai.read(rhai.ROOT / f'vendors/hiwin/{series}/guideway', code)
                    self.assertIsNone(refusal)
                    count, ending = (got['parameters'][key].removesuffix(' mm') for key in names[series])
                    self.assertEqual((int(count), float(ending)), (holes, end))
                    self.assertEqual(got['properties'].get('rail_end_note', ''), note)


class CodeReaders(unittest.TestCase):
    def test_reader_and_checker_agree(self):
        codes = [*FEWER, 'RGR15R1235.5', 'RGR20T3004', 'RGR25R1000.5', 'RGR30R1010', 'RGR35T1601.5H', 'RGR45T2102', 'RGR55R3961P+RC', 'RGR65T3975.5',
                 'RGH25CA1R1001ZAP', 'RGW45CC2R1477ZAP', 'RGH65HA4R1505ZBP', 'RGW30HC3T1204Z0H+KK', 'RGW55CC4R1501ZAP+DD',
                 'RGR25R990', 'RGR25R1000', 'RGR25R1002', 'RGR45R997.5', 'RGR65R102', 'RGH25CA3R1120ZAP']
        for code in codes:
            with self.subTest(code=code):
                part = rg.parse(code)
                got, refusal = rhai.read(rhai.ROOT / FOLDER, code)
                self.assertIsNone(refusal)
                self.assertEqual(int(got['parameters']['rail_holes']), part.holes)
                self.assertAlmostEqual(float(got['parameters']['rail_end']), part.end_distance)
                self.assertEqual(got['properties'].get('rail_end_note'), part.notes[0] if part.notes else None)

    def test_both_refuse_in_the_same_words(self):
        with self.assertRaises(rg.NotModelled) as raised:
            rg.parse('RGR65R100')
        self.assertEqual(rhai.read(rhai.ROOT / FOLDER, 'RGR65R100'), (None, str(raised.exception)))


if __name__ == '__main__':
    unittest.main()
