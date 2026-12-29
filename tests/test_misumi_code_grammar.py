"""The MISUMI generators read an ordering code only as the catalog prints it: the hyphens are part of the code, a number has no leading
zero, and a printed option that is not drawn is refused with its reason. Each case failed before the fix it covers."""
import sys
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from runtime import fieldtemplate, model, registry
from tests import rhai_reader

GENERATORS = {g.id: g for g in registry.generators()}
REST = tuple('misumi.' + name for name in ('hfbcm.extrusion-screw',
                                           'sfj.shaft',
                                           'sfa.stepped-shaft',
                                           'lbnr.nut-washer-shim',
                                           'ofb.oil-free-bushing',
                                           'sfr.rotary-shaft',
                                           'cb.cap-screw',
                                           'cbbt.cover-screw',
                                           'gbn.belt-2gt',
                                           'gpa.timing-pulley',
                                           'shsp.bottom-mount-support'))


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
                ('misumi.hfs.extrusion', 'HFS6-3030-500', 'HFS63030-500'),
                ('misumi.fxhc.cantilever-shaft', 'FXHC12-20-F30-MA8', 'FXHC12-20F30-MA8')):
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
                ('misumi.sfj.shaft', 'SFJ20300', 'SFJ20-300'),
                ('misumi.sfj.shaft', 'SFJ10-100LKC', 'SFJ10-100-LKC'),
                ('misumi.sfj.shaft', 'SFJ20-100-FC5A0', 'SFJ20-100-FC5-A0'),
                ('misumi.sfj.shaft', 'SFJT10-100M5', 'SFJT10-100-M5'),
                ('misumi.sfj.shaft', 'SFJW10-100-M5N4', 'SFJW10-100-M5-N4'),
                ('misumi.sfj.shaft', 'SFJC10-100-M5SC0', 'SFJC10-100-M5-SC0'),
                ('misumi.sfj.shaft', 'SFPG20-100-F10P16-M10-SC5', 'SFPG20-100-F10-P16-M10-SC5'),
                ('misumi.sfa.stepped-shaft', 'SFAG20400-F25-P16-M10', 'SFAG20-400-F25-P16-M10'),
                ('misumi.sfa.stepped-shaft', 'SFAH20-400-F25-P16M10-T20', 'SFAH20-400-F25-P16-M10-T20'),
                ('misumi.sfa.stepped-shaft', 'SFAR20300-NWC', 'SFAR20-300-NWC'),
                ('misumi.lbnr.nut-washer-shim', 'CIMRS36-0.5', 'CIMRS3-6-0.5'),
                ('misumi.lbnr.nut-washer-shim', 'CIMRS3-60.5', 'CIMRS3-6-0.5'),
                ('misumi.clbs.bearing-spacer', 'CLBS1925.4', 'CLBS19-25.4'),
                ('misumi.clbs.bearing-spacer', 'CLBS19-25.4LKC', 'CLBS19-25.4-LKC'),
                ('misumi.abg.angular-housing', 'ABGC7005R-100', 'ABGC7005-R-100'),
                ('misumi.abg.angular-housing', 'ABGC7005-R100', 'ABGC7005-R-100'),
                ('misumi.clbu.bearing-spacer', 'CLBU1017-33.5', 'CLBU10-17-33.5'),
                ('misumi.wfspring.round-wire-spring', 'WF1360', 'WF13-60'),
                ('misumi.bltb.spacer-block', 'BLTB438-25', 'BLTB4-38-25'),
                ('misumi.stn.stand-post', 'STN12100', 'STN12-100'),
                ('misumi.stn.stand-post', 'STN8-100MTC3', 'STN8-100-MTC3'),
                ('misumi.sws.metal-washer', 'SWSC-GHD10-V4-T1', 'SWSC-GH-D10-V4-T1'),
                ('misumi.sws.metal-washer', 'SWMC-GH-D10-V4-T1TSB', 'SWMC-GH-D10-V4-T1-TSB'),
                ('misumi.snc.metal-collar', 'SNCS-GHV10-D25-L50.5', 'SNCS-GH-V10-D25-L50.5'),
                ('misumi.snc.metal-collar', 'SNCS-GH-V10-D25-L50LCB', 'SNCS-GH-V10-D25-L50-LCB'),
                ('misumi.fncl.metal-collar', 'FNCLB-V10.5D19.5-L50.5', 'FNCLB-V10.5-D19.5-L50.5'),
                ('misumi.fncl.metal-collar', 'FNCLC-V10-D30-L40WCC2.5', 'FNCLC-V10-D30-L40-WCC2.5'),
                ('misumi.tcl.flanged-collar', 'TCLSS30-4010', 'TCLSS30-40-10'),
                ('misumi.tcl.flanged-collar', 'FTCLB-V10.5D20-H30-T4-L23.8', 'FTCLB-V10.5-D20-H30-T4-L23.8'),
                ('misumi.wba.screw-hole-washer', 'WBAB30V8-Q18-T3', 'WBAB30-V8-Q18-T3'),
                ('misumi.wba.screw-hole-washer', 'WBAS40-V10-Q25-T10FC3', 'WBAS40-V10-Q25-T10-FC3'),
                ('misumi.wsr.countersunk-washer', 'WSRB255', 'WSRB25-5'),
                ('misumi.wsr.countersunk-washer', 'FWSRC-D20-V5E3-T5', 'FWSRC-D20-V5-E3-T5'),
                ('misumi.wta.tapped-washer', 'WTAB12-65', 'WTAB12-6-5'),
                ('misumi.wta.tapped-washer', 'FWTAC-D15M6-T15', 'FWTAC-D15-M6-T15'),
                ('misumi.wz.counterbored-washer', 'WZAS1510', 'WZAS15-10'),
                ('misumi.wz.counterbored-washer', 'FWZSC-D20V10-P5-H5.5-T15', 'FWZSC-D20-V10-P5-H5.5-T15'),

                ('misumi.jba.locating-bushing', 'JBA1210', 'JBA12-10'),
                ('misumi.jba.locating-bushing', 'JBHF12-P6.00L12.0', 'JBHF12-P6.00-L12.0'),
                ('misumi.sntrc.nut', 'NTFL610', 'NTFL6-10'),
                ('misumi.pcwn.clamp-plate', 'PCWN5020-100', 'PCWN50-20-100'),
                ('misumi.pcwn.clamp-plate', 'CPWC50-275', 'CPWC50-2-75'),
                ('misumi.pcwn.clamp-plate', 'SGKA12100', 'SGKA12-100'),
                ('misumi.sntrc.nut', 'FRNT8-3010', 'FRNT8-30-10'),
                ('misumi.clbu.bearing-spacer', 'CLBU10-17-26.3LKC', 'CLBU10-17-26.3-LKC'),
                ('misumi.sfrhp.stepped-rotary-shaft', 'SFRHP25-200F25-P15', 'SFRHP25-200-F25-P15'),

                ('misumi.hnfjn.compact-mounts', 'HFDANK6SET', 'HFDANK6-SET'),
                ('misumi.anb.stopper-screw', 'ANB840', 'ANB8-40'),
                ('misumi.sjk.leveling-screw', 'LVW1220', 'LVW12-20'),
                ('misumi.sjk.leveling-screw', 'SJKS24-10NR', 'SJKS24-10-NR'),
                ('misumi.afbd.idler', 'AFBD920', 'AFBD9-20'),
                ('misumi.afbd.idler', 'AFDF11.525', 'AFDF11.5-25'),
                ('misumi.afbd.idler', 'AFDF2640W', 'AFDF26-40W'),

                ('misumi.fxca.cantilever-shaft', 'FXCA1212-F15-G6', 'FXCA12-12-F15-G6'),

                ('misumi.tbc.belt-clamp', 'TBCSXL025', 'TBCS-XL025'),
                ('misumi.kbyk.post-clamp', 'KBYMS15250', 'KBYMS15-250'),

                ('misumi.agtf.toothed-idler', 'AGTFW30-GT20605', 'AGTFW30-GT2060-5'),
                ('misumi.agtf.toothed-idler', 'AGTFW30GT2060-5', 'AGTFW30-GT2060-5'),

                ('misumi.se.cable-carrier', 'SE14F-3048-20', 'SE14F-3-048-20'),

                ('misumi.hfbcm.extrusion-screw', 'HFBCM410', 'HFBCM4-10'),
                ('misumi.hfbcm.extrusion-screw', 'HCBM512-SET1', 'HCBM5-12-SET1'),
                ('misumi.hfbcm.extrusion-screw', 'HBCBM620', 'HBCBM6-20'),
                ('misumi.hfbcm.extrusion-screw', 'HFBCM4-10SET1', 'HFBCM4-10-SET1'),

                ('misumi.azf.counterbored-bumper', 'AZFSD22-V5-H10-G10-L38-N', 'AZFS-D22-V5-H10-G10-L38-N'),
                ('misumi.azf.counterbored-bumper', 'AZFS-D22-V5-H10-G10-L38N', 'AZFS-D22-V5-H10-G10-L38-N'),

                ('misumi.shsp.bottom-mount-support', 'SHSPB1025', 'SHSPB10-25'),
                ('misumi.shsp.bottom-mount-support', 'SHSWB20HC41.5', 'SHSWB20-HC41.5'),

                ('misumi.dnr.din-rail', 'ETB64', 'ETB6-4'),
                ('misumi.dnr.din-rail', 'SERCC200', 'SERCC-200'),

                ('misumi.hinge.leaf-hinge', 'HHPNLK845', 'HHPNLK8-45'),
                ('misumi.hinge.leaf-hinge', 'HHPNRK8-S', 'HHPNRK-S8'),

                ('misumi.nhxc.countersunk-magnet', 'NHXCC83', 'NHXCC8-3'),
                ('misumi.kncl.metal-collar', 'NCLB35-10', 'NCLB3-5-10'),
                ('misumi.kncl.metal-collar', 'NCLCH6-12-25.5', 'NCLCH-V6-D12-L25.5'),

                ('misumi.mts.lead-screw', 'MTSRK16456-F37-R10-T20-Q12-S10-E9', 'MTSRK16-456-F37-R10-T20-Q12-S10-E9'),
                ('misumi.mts.lead-screw', 'MTSWKA16-456-F37-R10-T20-Q12-S10E9-X150', 'MTSWKA16-456-F37-R10-T20-Q12-S10-E9-X150'),

                ('misumi.bssc.ball-screw', 'BSSC1004200', 'BSSC1004-200'),
                ('misumi.bssc.ball-screw', 'BSSCK0802-200-F10P4.5', 'BSSCK0802-200-F10-P4.5'),
                ('misumi.sseb.miniature-guide', 'SSEB10275', 'SSEB10-275'),
                ('misumi.sseb.miniature-guide', 'SSE2BSL16-450MC', 'SSE2BSL16-450-MC'),
                ('misumi.sselb.miniature-guide', 'SSELB10275', 'SSELB10-275'),
                ('misumi.sselb.miniature-guide', 'SSELBMX10-275', 'SSELB-MX10-275'),
                ('misumi.sselb.miniature-guide', 'SSEL2BL16-450MC', 'SSEL2BL16-450-MC'),
                ('misumi.sp25b.sprocket', 'SP25B16N-10', 'SP25B16-N-10'),
                ('misumi.sp25b.sprocket', 'SSP35B17-S11', 'SSP35B17-S-11'),
                ('misumi.bvgh.v-guide', 'BVGBS1E', 'BVGBS1-E'),
                ('misumi.bvgh.v-guide', 'BVGTNL1640', 'BVGTNL1-640'),
                ('misumi.bvgh.v-guide', 'BVGTNL1MTC740', 'BVGTNL1-MTC740'),
                ('misumi.bvgh.v-guide', 'BVGUR2590', 'BVGUR25-90'),
                ('misumi.bvgh.v-guide', 'BVGU25L840', 'BVGU25L-840'),
                ('misumi.bvgh.v-guide', 'BV2GU25840', 'BV2GU25-840'),
                ('misumi.ofb.oil-free-bushing', 'MPTZ1020', 'MPTZ10-20'),
                ('misumi.ofb.oil-free-bushing', 'MPBZ20A9', 'MPBZ20A-9'),
                ('misumi.sfr.rotary-shaft', 'SFR560', 'SFR5-60'),
                ('misumi.sfr.rotary-shaft', 'SFR5-60FC1-G20', 'SFR5-60-FC1-G20'),
                ('misumi.sfr.rotary-shaft', 'SFR5-60-FC1G20', 'SFR5-60-FC1-G20'),
                ('misumi.cb.cap-screw', 'CB312', 'CB3-12'),
                ('misumi.cb.cap-screw', 'PACK-SFB26', 'PACK-SFB2-6'),
                ('misumi.cbbt.cover-screw', 'CBBT520', 'CBBT5-20'),
                ('misumi.cbbt.cover-screw', 'GUTBG53-16', 'GUTBG5-3-16'),
                ('misumi.cbbt.cover-screw', 'FRNCS6-820', 'FRNCS6-8-20'),
                ('misumi.cb.cap-screw', 'PACKSFB2-6', 'PACK-SFB2-6'),
                ('misumi.gbn.belt-2gt', 'GBN1882GT-60', 'GBN188-2GT-60'),
                ('misumi.gbn.belt-2gt', 'GBN188-2GT60', 'GBN188-2GT-60'),
                ('misumi.gpa.timing-pulley', 'GPA20GT2060A-H5', 'GPA20GT2060-A-H5'),
                ('misumi.gpa.timing-pulley', 'GPA20GT2060-AH5', 'GPA20GT2060-A-H5'),
                ('misumi.sfj.shaft', 'SFJ10100.1-LKC', 'SFJ10-100.1-LKC'),
                (hfs, 'HFS5-2020800', 'HFS5-2020-800'),
                (hfs, 'HFS5-202050', 'HFS5-2020-50'),
                (hfs, 'HFS5-2020-800-LTPRTP', 'HFS5-2020-800-LTP-RTP'),
                (hfs, 'HFSP5-2020-500-LTPRTP', 'HFSP5-2020-500-LTP-RTP'),
                (hfs, 'KHFS5-20204000', 'KHFS5-2020-4000'),
                (hfs, 'HFS5-40402050', 'HFS5-4040-2050 or HFS5-404020-50')):      # a size of each design
            with self.subTest(code=loose):
                self.answers(generator, loose, f'{loose}: did you mean {meant}?')

    def test_a_fine_u_nut_code_spelled_with_its_thread_is_answered(self):
        for loose, meant in (('FUNTM10', 'FUNT10'), ('FUNT08', 'FUNT8'), ('FUNTS20X1.0', 'FUNTS20')):
            with self.subTest(code=loose):
                self.answers('misumi.funt.fine-u-nut', loose, f'{loose}: did you mean {meant}?')

    def test_a_precision_lock_nut_code_spelled_with_its_thread_is_answered(self):
        for loose, meant in (('PLNM20', 'PLN20'), ('PLNY08', 'PLNY8'), ('PLN-Y8', 'PLNY8'), ('PLNY20X1.0', 'PLNY20')):
            with self.subTest(code=loose):
                self.answers('misumi.pln.precision-lock-nut', loose, f'{loose}: did you mean {meant}?')

    def test_a_mold_bearing_code_without_its_hyphen_is_answered(self):
        for loose, meant in (('UMBBR2565', 'UMBBR25-65'), ('SUMBBR3X12', 'SUMBBR3-12'), ('UMSWR8-030', 'UMSWR8-30')):
            with self.subTest(code=loose):
                self.answers('misumi.umbbr.mold-bearing', loose, f'{loose}: did you mean {meant}?')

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
        for generator, code in (('misumi.sfj.shaft', 'SFJ10100LKC'), ('misumi.lbnr.nut-washer-shim', 'CIMRS360.5'), ('misumi.ofb.oil-free-bushing', 'MPTZ1021'),
                                ('misumi.sfr.rotary-shaft', 'SFR5060'), ('misumi.sfr.rotary-shaft', 'SFR560FC1-G20'), ('misumi.cb.cap-screw', 'CB3012'),
                                ('misumi.cb.cap-screw', 'PACKSFB2-8'), ('misumi.gbn.belt-2gt', 'GBN1872GT-60'), ('misumi.gpa.timing-pulley', 'GPA20GT2060B-H5')):
            with self.subTest(code=code):
                with self.assertRaises(ValueError) as caught:
                    GENERATORS[generator].parse(code)
                accepted, message = rhai_reader.read(GENERATORS[generator].dir, code)
                self.assertIsNone(accepted)
                self.assertNotIn('did you mean', str(caught.exception) + message)
        # A specific reason stays, also when a hyphen is missing further on.
        self.answers('misumi.sfj.shaft', 'SFJ7-100-FC5A0', 'diameter not listed on US p.202')
        self.answers('misumi.sfj.shaft', 'SFJ10-100-M5LKC', 'a thread applies to the tapped types only (T, C, W, Z; US pp.204-211)')
        self.answers('misumi.sfj.shaft', 'SFJT10-100-M7', 'M7 is not in the thread selection for T10 (US pp.204-211)')
        self.answers('misumi.hfs.extrusion', 'HFS5-2080', 'a length is required: the last number before the alterations, in mm')

    def test_every_example_code_without_one_of_its_hyphens(self):
        for generator in ('misumi.hnt.nut', 'misumi.hblfs.bracket', 'misumi.scs.collar', 'misumi.hfs.extrusion', *REST):
            folder = GENERATORS[generator].dir
            codes = [line.split()[0] for line in (folder / 'codes.txt').read_text().splitlines() if line.strip() and line[0] not in '!#']
            if generator in ('misumi.sfj.shaft', 'misumi.sfa.stepped-shaft'):
                codes = codes[::4]            # long readers with every rule of the catalog: a quarter keeps the test short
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

    def test_these_readers_stay_inside_the_limits_too(self):
        for generator in REST:
            for name, reader in rhai_reader.readers(GENERATORS[generator].dir).items():
                self.assertLess(len((reader.design / 'generator.rhai').read_bytes()), 32 * 1024, name)
        for code in ('SFJ10-100-LKC' + '-FC5-A0' * 7 + 'LKC', 'SFJZ10-100-M5-N4SC0-LKC', 'SFPH20-100-F12-P12-M6-T12-SC0LKC'):
            for name, reader in rhai_reader.readers(GENERATORS['misumi.sfj.shaft'].dir).items():
                reader.parse(code)
                self.assertLess(reader.operations, 50_000, name)

    def test_every_reader_lists_all_the_codes_one_hyphen_away(self):
        """No code of these generators can stand for two today, so the real-code test of each reader is replaced."""
        for generator in REST:
            for name, reader in rhai_reader.readers(GENERATORS[generator].dir).items():
                if 'suggest' not in reader.functions:
                    self.assertIn(name, ('hex-nut', 'flat-washer'))          # their codes have no hyphen
                    continue
                for real, meant in ((('1-234',), 'T1-234'), (('1-234', '12-34'), 'T1-234 or T12-34'),
                                    (('1-234', '12-34', '123-4'), 'T1-234, T12-34 or T123-4')):
                    with self.subTest(design=name, meant=meant), \
                            mock.patch.dict(reader.functions, {'is_code': (['kind', 'rest'], [('return', ('op', 'in', ('name', 'rest'), ('list', [('text', r) for r in real])))])}):
                        reader.operations = 0
                        with self.assertRaises(rhai_reader.Refused) as caught:
                            reader.call('suggest', 'T', '1234')
                        self.assertEqual(caught.exception.message, f'T1234: did you mean {meant}?')

    def test_a_leading_zero_is_not_a_size(self):
        for generator, code in (('misumi.sfr.rotary-shaft', 'SFR5-060'), ('misumi.gbn.belt-2gt', 'GBN0188-2GT-60'),
                                ('misumi.cb.cap-screw', 'CB6-020')):
            with self.subTest(code=code):
                self.assertIsNone(rhai_reader.read(GENERATORS[generator].dir, code)[0])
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
