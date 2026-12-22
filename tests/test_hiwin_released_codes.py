"""Codes a released HIWIN version accepted: refused now only for a printed reason, and drawn without overlapping blocks."""
import random
import unittest

from tests import hiwin_code_audit as audit
from tests import hiwin_rhai as rhai

# One code or more for each kind that the released version accepted and the catalog forbids -> part of the reason, with its page.
REFUSED_NOW = {
    'hg': {'HGR15R60': 'p.24 Table 2-1-1', 'HGR20R59.5C': 'p.24 Table 2-1-1', 'HGR15T60': 'p.24 Table 2-1-1',
           'HGH25HA1R110Z0C+KK': 'S7 pp.23,34,38-42,213', 'HGH25HA1R105Z0C+ZZ': 'S7 pp.23,34,38-42,213',
           'HGH25HA1R107Z0C+DD': 'S7 pp.23,34,38-42,213', 'HGH25HA1R120Z0C+E2': 'S7 pp.23,34,38-42,213',
           'HGH25CA2R180Z0C+KK': 'S7 pp.23,34,38-42,213'},
    'mg': {'MGN9C1R195ZFH': 'p.81 table 2-4-6', 'MGN9H1R195ZFPM': 'p.81 table 2-4-6', 'MGN7C1R25Z0C': 'p.79 table 2-4-1',
           'MGN9C1R29': 'p.79 table 2-4-1'},
}
FITTING = {'hg': ['HGH25CA2R178Z0C', 'HGH25CA2R179Z0C'], 'eg': ['EGH20SA2R111', 'EGW35CA2R227'],
           'qe': ['QEH15SA3R130ZAC', 'QEH15CA4R247ZAC', 'QEH30SA4R310ZAC'], 'we': ['WEH17CA2R103ZAC']}


def number(text):
    return float(text.removesuffix(' mm'))


class ReleasedCodes(unittest.TestCase):
    def current(self, name, code):
        """The current reader's answer; the checker must agree."""
        got, refusal = rhai.read(rhai.ROOT / audit.GENERATORS[name].folder, code)
        try:
            audit.checker(name).parse(code)
        except ValueError as error:
            self.assertIsNotNone(refusal, f'{code}: only the checker refuses: {error}')
            self.assertEqual(refusal, str(error), code)
        else:
            self.assertIsNone(refusal, f'{code}: only the reader refuses')
        return got, refusal

    def accepted_before(self, name, code):
        generator = audit.GENERATORS[name]
        return rhai.read(rhai.released(generator.folder, generator.commit), code)[1] is None

    def test_each_newly_refused_kind_names_its_page(self):
        for name, codes in REFUSED_NOW.items():
            for code, page in codes.items():
                with self.subTest(code=code):
                    self.assertIn(page, self.current(name, code)[1] or 'accepted')

    def test_a_grease_fitting_refuses_no_set(self):
        for name, codes in FITTING.items():
            for code in codes:
                with self.subTest(code=code):
                    self.assertIsNone(self.current(name, code)[1])

    @unittest.skipUnless(all(rhai.has_commit(g.commit) for g in audit.GENERATORS.values()), 'needs the released commits')
    def test_the_released_versions_accepted_them_all(self):
        for table in (REFUSED_NOW, FITTING):
            for name, codes in table.items():
                for code in codes:
                    with self.subTest(code=code):
                        self.assertTrue(self.accepted_before(name, code))

    @unittest.skipUnless(all(rhai.has_commit(g.commit) for g in audit.GENERATORS.values()), 'needs the released commits')
    def test_a_sample_of_all_codes_is_refused_only_for_a_printed_reason(self):
        """python3 -m tests.hiwin_code_audit reads every code; this reads about a hundred for each generator."""
        for name in audit.GENERATORS:
            wanted = random.Random(name).sample(list(audit.fit(name, True)), 60) + random.Random(name).sample(list(audit.grammar(name, True)), 40)
            problems = [p for p in audit.summary(name, audit.judge(name, wanted))[2] if not p.startswith('no code of the kind')]
            self.assertEqual(problems, [], name)


class Spacing(unittest.TestCase):
    """The gap is G plus 5 mm where the rail has room, otherwise the room there is: blocks never overlap or leave the rail."""

    def parameters(self, name, code):
        got, refusal = rhai.read(rhai.ROOT / audit.GENERATORS[name].folder, code)
        self.assertIsNone(refusal, code)
        return got['parameters']

    def test_hg(self):
        module = audit.checker('hg')
        cases = [('HGH25CA', '', n, length) for n in (1, 2, 3) for length in (280, 289, 1000)]
        cases += [('HGH25CA', '', 2, 168), ('HGH25CA', '', 2, 178), ('HGH30CA', '', 3, 292.2), ('HGW20HC', '+KK/E2', 2, 235), ('HGH65HA', '', 2, 529)]
        for key, options, count, length in cases:
            code = f'{key}{count}R{length:g}Z0C{options}'
            with self.subTest(code=code):
                values = self.parameters('hg', code)
                ordered = module.ordered_length(key[3:5], key[5], options[1:])
                step, first = number(values['block_step']), number(values['block0_centre'])
                gap = module.block_gap(key, ordered, count, length)
                self.assertAlmostEqual(step, ordered + gap)
                if count > 1:
                    self.assertAlmostEqual(gap, min(module._GREASE[key] + 5, max(0, length - count * ordered) / (count - 1)))
                self.assertGreaterEqual(first - ordered / 2, -1e-9)
                self.assertLessEqual(first + (count - 1) * step + ordered / 2, length + 1e-9)

    def test_eg(self):
        module = audit.checker('eg')
        for key, length in (('EGH20SA', 101), ('EGH20SA', 111), ('EGH20SA', 640), ('EGW35CA', 220), ('EGW35CB', 1000), ('EGH15CA', 120)):
            with self.subTest(key=key, length=length):
                values = self.parameters('eg', f'{key}2R{length}')
                block = module.block_dims(key[2], key[3:5], key[5], key[6])['L']
                first, second = number(values['centre1']), number(values['centre2'])
                self.assertAlmostEqual(second - first, module.block_step(key[2], key[3:5], block, 2, length))
                self.assertGreaterEqual(second - first, block - 1e-9)
                self.assertGreaterEqual(first - block / 2, -1e-9)
                self.assertAlmostEqual(first + second, length)

    def test_we(self):
        for key, row in audit.checker('we').BLOCKS.items():
            printed = audit.checker('we').PROTECTION[int(key[3:5])]
            block, longest, fitting = float(printed['SS']), float(printed['SS_max']), float(row['G'])
            for count in (1, 2, 3):
                for length in range(100, 700, 37):
                    if rhai.read(rhai.ROOT / audit.GENERATORS['we'].folder, f'{key}{count}R{length}ZAC')[1]:
                        continue
                    with self.subTest(key=key, count=count, length=length):
                        values = self.parameters('we', f'{key}{count}R{length}ZAC')
                        first, last = number(values['block_y']), length - number(values['block_y'])
                        self.assertGreaterEqual(first - longest / 2, -1e-9)
                        if count > 1:
                            pitch = number(values['block_pitch'])
                            self.assertAlmostEqual(first + (count - 1) * pitch, last)
                            widest = (length - longest) / (count - 1)
                            self.assertAlmostEqual(pitch, max(length / count, min(block + fitting + 5, widest)))
                            self.assertGreaterEqual(pitch, longest - 1e-9)


if __name__ == '__main__':
    unittest.main()
