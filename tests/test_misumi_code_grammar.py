"""The MISUMI generators read an ordering code only as the catalog prints it: the hyphens are part of the code, a number has no leading
zero, and a printed option that is not drawn is refused with its reason. Each case failed before the fix it covers."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from runtime import fieldtemplate, model, registry
from tests import rhai_reader

GENERATORS = {g.id: g for g in registry.generators()}


def designs(generator, code):
    """The designs whose template reads the code: SolidCraft asks only these."""
    return [d.name for d in model.package_dirs(GENERATORS[generator]) if fieldtemplate.load(d).match(code) is not None]


def scripts(generator):
    return '\n'.join((d / 'generator.rhai').read_text() for d in model.package_dirs(GENERATORS[generator]))


class Grammar(unittest.TestCase):
    def answers(self, generator, code, message):
        """The checker and the design's own reader refuse the code with exactly this message."""
        with self.assertRaises(ValueError) as caught:
            GENERATORS[generator].parse(code)
        self.assertEqual(str(caught.exception), message)
        self.assertEqual(rhai_reader.read(GENERATORS[generator].dir, code), (None, message))

    def refused(self, generator, code, message):
        with self.assertRaises(ValueError) as caught:
            GENERATORS[generator].parse(code)
        self.assertIn(message, str(caught.exception))

    def test_the_printed_hyphens_are_required(self):
        for generator, printed, loose in (
                ('misumi.hnt.nut', 'HNTT6-6', 'HNTT66'),
                ('misumi.hnt.nut', 'HNTA8-8', 'HNTA88'),
                ('misumi.hblfs.bracket', 'HBLFS6-C', 'HBLFS6C'),
                ('misumi.scs.collar', 'SCSG6-8', 'SCSG68'),
                ('misumi.scs.collar', 'SCSG10-12', 'SCSG1012'),
                ('misumi.hfs.extrusion', 'HFS5-2020-800', 'HFS52020-800'),
                ('misumi.hfs.extrusion', 'HFS5-2020-800-LTP', 'HFS5-2020-800LTP'),
                ('misumi.hfs.extrusion', 'HFS6-3030-500', 'HFS63030-500')):
            with self.subTest(code=loose):
                self.assertTrue(designs(generator, printed))
                GENERATORS[generator].parse(printed)
                self.answers(generator, loose, f'{loose}: did you mean {printed}?')

    def test_a_missing_hyphen_is_answered_with_the_code_it_stands_for(self):
        hfs = 'misumi.hfs.extrusion'
        for generator, loose, meant in (
                ('misumi.hnt.nut', 'PACKHNTT6-6', 'PACK-HNTT6-6'),
                ('misumi.hnt.nut', 'SHNTU86', 'SHNTU8-6'),
                ('misumi.hblfs.bracket', 'HBLFS6-CSET', 'HBLFS6-C-SET'),
                ('misumi.scs.collar', 'SCS610', 'SCS6-10'),
                (hfs, 'HFS5-2020800', 'HFS5-2020-800'),
                (hfs, 'HFS5-202050', 'HFS5-2020-50'),
                (hfs, 'HFS5-2020-800-LTPRTP', 'HFS5-2020-800-LTP-RTP'),
                (hfs, 'HFSP5-2020-500-LTPRTP', 'HFSP5-2020-500-LTP-RTP'),
                (hfs, 'KHFS5-20204000', 'KHFS5-2020-4000'),
                (hfs, 'HFS5-40402050', 'HFS5-4040-2050 or HFS5-404020-50')):      # a size of each design
            with self.subTest(code=loose):
                self.answers(generator, loose, f'{loose}: did you mean {meant}?')

    def test_no_code_is_suggested_when_none_is_one_hyphen_away(self):
        for generator, code in (('misumi.hnt.nut', 'HNTT69'), ('misumi.hblfs.bracket', 'HBLFS6X'), ('misumi.scs.collar', 'SCS999'),
                                ('misumi.hfs.extrusion', 'HFS5-20209999'), ('misumi.hfs.extrusion', 'HFS52020800'),
                                ('misumi.hfs.extrusion', 'HFS5-40400800')):         # 0800 is not how a length is printed
            with self.subTest(code=code):
                with self.assertRaises(ValueError) as caught:
                    GENERATORS[generator].parse(code)
                accepted, message = rhai_reader.read(GENERATORS[generator].dir, code)
                self.assertIsNone(accepted)
                self.assertNotIn('did you mean', str(caught.exception) + message)
        self.answers('misumi.hfs.extrusion', 'HFS5-2080', 'a length is required: the last number before the alterations, in mm')

    def test_every_example_code_without_one_of_its_hyphens(self):
        for generator in ('misumi.hnt.nut', 'misumi.hblfs.bracket', 'misumi.scs.collar', 'misumi.hfs.extrusion'):
            folder = GENERATORS[generator].dir
            codes = [line.split()[0] for line in (folder / 'codes.txt').read_text().splitlines() if line.strip() and line[0] not in '!#']
            for code in codes:
                accepted, message = rhai_reader.read(folder, code)
                self.assertIsNone(message, code)
                for at in [i for i, letter in enumerate(code) if letter == '-']:
                    loose = code[:at] + code[at + 1:]
                    with self.subTest(code=loose):
                        with self.assertRaises(ValueError) as caught:
                            GENERATORS[generator].parse(loose)
                        accepted, message = rhai_reader.read(folder, loose)
                        self.assertIsNone(accepted)
                        self.assertEqual(message, str(caught.exception))
                        self.assertIn(code, message.split(': did you mean ')[1])

    def test_the_readers_stay_inside_the_limits_of_solidcraft(self):
        folder = GENERATORS['misumi.hfs.extrusion'].dir
        long = 'HFS5-4040-2050' + '-LCHRCH' + '-FL-FR-SC-X5' * 5
        for name, reader in rhai_reader.readers(folder).items():
            self.assertLess(len((reader.design / 'generator.rhai').read_bytes()), 32 * 1024, name)
            reader.parse(long)
            self.assertLess(reader.operations, 50_000, name)

    def test_a_leading_zero_is_not_a_size(self):
        for generator, code in (('misumi.sfr.rotary-shaft', 'SFR5-060'), ('misumi.gbn.belt-2gt', 'GBN0188-2GT-60'),
                                ('misumi.cb.cap-screw', 'CB6-020')):
            with self.subTest(code=code):
                self.assertEqual(designs(generator, code), [])
                with self.assertRaises(ValueError):
                    GENERATORS[generator].parse(code)

    def test_an_extrusion_length_has_one_spelling_in_the_part_number(self):
        for spelling in ('HFS5-2020-800', 'HFS5-2020-800.0', 'HFS5-2020-0800'):
            self.assertEqual(GENERATORS['misumi.hfs.extrusion'].parse(spelling).code, 'HFS5-2020-800')
        self.refused('misumi.hfs.extrusion', 'HFS5-2020-0', 'a length is required')

    def test_the_grease_letter_is_one_of_the_printed_ones(self):
        for code in ('LMUT60', 'LMUT6-N', 'LHFR12-N', 'LMUT6X'):
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    GENERATORS['misumi.lb.linear-bushing'].parse(code)
                self.assertEqual(designs('misumi.lb.linear-bushing', code), [])

    def test_printed_types_that_are_not_drawn_say_so(self):
        for code, page in (('HNTTV5-5', 2710), ('HNTTSN6-6', 2756), ('PACK-HNTTSN8-8', 2796), ('HNST5', 2711)):
            with self.subTest(code=code):
                self.refused('misumi.hnt.nut', code, f'valid type, not modeled (2019 US p.{page})')
                self.assertEqual(len(designs('misumi.hnt.nut', code)), 1)

    def test_m2_5_nut_and_tenth_millimeter_shaft_give_the_reason(self):
        self.refused('misumi.lbnr.nut-washer-shim', 'LBNR2.5', '')
        self.assertEqual(len(designs('misumi.lbnr.nut-washer-shim', 'LBNR2.5')), 1)
        self.refused('misumi.sfr.rotary-shaft', 'SFR5-60.5', 'lengths in 0.1 mm steps are not modeled')

    def test_extrusion_alterations(self):
        hfs, text = 'misumi.hfs.extrusion', scripts('misumi.hfs.extrusion')
        for side in 'LR':
            for direction in 'ABCD':
                self.refused(hfs, f'HFS5-2020-500-{side}{direction}T45', '45 degree cut: valid (S2 p.757), not modeled')
        self.refused(hfs, 'HFS5-2020-500-LET45', 'unknown or unsupported')
        for code in ('HFS30A5-20', 'HFS45A5-20', 'HFS60A5-20', 'HFSR5-2020'):       # a dash in every column of the p.759 table
            self.refused(hfs, code + '-500-LCH', f'LCH: wrench access holes are not offered on the {code} (S3 p.759)')
        self.refused(hfs, 'HFS5-404020-500-LCH', 'valid, but not modeled yet')
        self.assertEqual(text.count('45 degree cut: valid (S2 p.757), not modeled'), 2)
        self.assertIn('wrench access holes are not offered on the ${typ}-${size} (S3 p.759)', text)

    def test_bushing_refusals_name_the_size_and_the_page(self):
        ofb = 'misumi.ofb.oil-free-bushing'
        self.refused(ofb, 'SHTZ13-25', 'SHTZ13: size not listed on 2019 US p.450')
        self.refused(ofb, 'MPTP6-20', 'MPTP6: L must be one of ')
        self.refused(ofb, 'MPBZ6-11', 'mm (2019 US p.442)')
        text = scripts(ofb)
        self.assertEqual(text.count('key + ": size not listed on 2019 US p." + page'), 8)
        self.assertEqual(text.count('key + ": L must be one of "'), 8)

    def test_a_hole_count_belongs_to_one_bushing_design(self):
        from runtime.table import read_csv
        base = GENERATORS['misumi.ofb.oil-free-bushing'].dir / 'parametric'
        for family in ('ofb-round', 'ofb-compact'):
            for mine, other in (('2', '4'), ('4', '2')):
                skipped = {r['key'] for r in read_csv(base / f'{family}-{mine}/tables/other_hole_count.csv')}
                self.assertEqual(skipped, {r['key'] for r in read_csv(base / f'{family}-{other}/tables/sizes.csv')})

    def test_collar_refusals_list_the_printed_widths(self):
        scs = 'misumi.scs.collar'
        self.refused(scs, 'SCSG12-999', 'B must be one of 10, 12, 15 for D12 (2019 US p.337)')
        text = scripts(scs)
        for page in (334, 337, 338, 347):
            self.assertIn(f' (2019 US p.{page})"', text)
        # "SCS" + "G12" is not a slit collar with the bore G12: every reader leaves such a code to the design that owns the type.
        self.assertEqual(text.count('!plain_number(bore) || !plain_number(width)'), len(model.package_dirs(GENERATORS[scs])))


if __name__ == '__main__':
    unittest.main()
