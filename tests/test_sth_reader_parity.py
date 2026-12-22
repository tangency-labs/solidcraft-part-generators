"""The four STH code readers and the checker give one verdict and one message for a code.

The size follows the type with nothing between them: the ordering keys print STHR10 - MB and STHRL20 - MB (2019 US p.294), STHRBN10 - MB and
STHRBNL12 - MB (p.296). tests/sth_rhai_reader.py runs the readers; SolidCraft itself reads the codes.txt codes in tools/check.
"""
import importlib
from pathlib import Path
import unittest

from tests import sth_rhai_reader

support = importlib.import_module('vendors.misumi.sth.flanged-shaft-support.src.support')
ROOT = Path(support.__file__).resolve().parents[1]
FAMILIES = ((support.TYPES, support.SIZES, support.AVAILABILITY, 'sth-round'),
            (support.SQUARE_TYPES, support.SQUARE_SIZES, support.SQUARE_AVAILABILITY, 'sth-square'),
            (support.THICK_TYPES, support.THICK_SIZES, support.THICK_AVAILABILITY, 'sth-thick-round'),
            (support.THICK_SQUARE_TYPES, support.THICK_SQUARE_SIZES, support.THICK_SQUARE_AVAILABILITY, 'sth-thick-square'))
# Every printed size of the four tables, and sizes just outside and between them.
SIZES = sorted({*support.SIZES, *support.THICK_SIZES, '0', '2', '7', '9', '11', '14', '17', '19', '21', '49', '51', '12M', '012', '100'})


def checker(code):
    try:
        support.parse(code)
    except ValueError as error:
        return str(error)
    return None


class ReaderParity(unittest.TestCase):
    def alike(self, code):
        """-> the common refusal, or None when both accept."""
        design, refusal = sth_rhai_reader.read(ROOT, code)
        expected = checker(code)
        self.assertEqual(refusal, expected, code)
        return refusal

    def test_every_example_of_codes_txt(self):
        for line in (ROOT / 'codes.txt').read_text().splitlines():
            if not line or line.startswith('#'):
                continue
            code, _, reason = line.partition('  # ')
            with self.subTest(code=code):
                self.assertEqual(self.alike(code.lstrip('!')), reason if code.startswith('!') else None)

    def test_every_type_at_every_printed_size_and_beside_it(self):
        accepted = 0
        for types, sizes, availability, design in FAMILIES:
            for typ in types:
                for size in SIZES:
                    for suffix in ('', '-MB'):
                        code = typ + size + suffix
                        with self.subTest(code=code):
                            refusal = self.alike(code)
                            sold = size in availability[typ] and bool(sizes[size]['hole_d'])
                            self.assertEqual(refusal is None, sold)
                            if sold:
                                accepted += 1
                                self.assertEqual(sth_rhai_reader.read(ROOT, code)[0], design)
        self.assertEqual(accepted, 2 * sum(bool(sizes[s]['hole_d']) for _, sizes, a, _ in FAMILIES for listed in a.values() for s in listed))

    def test_types_that_are_not_modeled_or_not_printed(self):
        for typ in sorted(support.KNOWN_TYPES):
            for size in ('12', '7', '12-MB', '12-XX'):
                with self.subTest(code=typ + size):
                    self.assertEqual(self.alike(typ + size), 'valid type, not modeled')
        for typ in ('SSTHRB', 'STHSBT', 'BTHRL', 'ATHSL', 'STHRX', 'STHWZ'):
            with self.subTest(type=typ):
                self.assertEqual(self.alike(typ + '12'), 'unknown shaft-support type')

    def test_economy_codes(self):
        for code, standard in support.REFUSED.items():
            with self.subTest(code=code):
                self.assertEqual(self.alike(code), 'not sold on MISUMI US (2019 US catalog); US standard code: ' + standard)
        for code in ('E-STHRB7', 'C-STHRB12', 'E-ATHR10', 'C-SSTHS20-MB'):
            with self.subTest(code=code):
                self.assertEqual(self.alike(code), 'not sold on MISUMI US (2019 US catalog)')

    def test_malformed_codes(self):
        rule = 'ordering rule: type followed by catalog size; alterations not modeled'
        for code in ('STHRB', 'STHR-MB', 'STHR-BL12', 'STHR-N15', 'STHRB12T', 'STHR20MB', 'STHRBN12A', 'STHS-B12', 'STHRB-12M-', 'STHR12MM'):
            with self.subTest(code=code):
                refusal = self.alike(code)
                self.assertTrue(refusal.startswith('ordering rule: '), refusal)
        self.assertEqual(self.alike('STHR-BL12'), rule)
        for types, _, _, design in FAMILIES:
            page = '297' if 'thick' in design else '295'
            for typ in types:
                for tail in ('-', '-XX', '-MB-MB', '--MB', '-MBX'):
                    with self.subTest(code=typ + '20' + tail):
                        self.assertEqual(self.alike(typ + '20' + tail),
                                         f'ordering rule: only one MB accessory alteration is available (US p.{page})')


class Separator(unittest.TestCase):
    def test_a_separator_before_the_size_is_refused_with_the_right_code(self):
        self.assertEqual(checker('STHR-20'), 'STHR-20: did you mean STHR20?')
        for types, sizes, availability, _ in FAMILIES:
            for typ in types:
                for size in availability[typ]:
                    for separator in ('-_/. ' if size == '20' else '-'):
                        for suffix in ('', '-MB'):
                            code, right = typ + separator + size + suffix, typ + size + suffix
                            message = f'{code}: did you mean {right}?' if sizes[size]['hole_d'] else support.D1_GAP
                            with self.subTest(code=code):
                                self.assertEqual(sth_rhai_reader.read(ROOT, code), (None, message))
                                self.assertEqual(checker(code), message)

    def test_only_a_code_that_exists_is_suggested(self):
        for code, plain in (('STHR-7', 'STHR7'), ('STHRL-50', 'STHRL50'), ('ATHS-8M', 'ATHS8M'), ('STHRBK-12', 'STHRBK12'),
                            ('STHWRB-10', 'STHWRB10'), ('STHR-20-XX', 'STHR20-XX')):
            with self.subTest(code=code):
                message = checker(plain)
                self.assertNotIn('did you mean', message)
                self.assertEqual(sth_rhai_reader.read(ROOT, code), (None, message))
                self.assertEqual(checker(code), message)

    def test_lower_case_and_a_saved_part(self):
        self.assertEqual(checker(' sthr-20 '), 'STHR-20: did you mean STHR20?')
        self.assertEqual(sth_rhai_reader.read(ROOT, 'sthr-20'), (None, 'STHR-20: did you mean STHR20?'))
        reader = sth_rhai_reader.readers(ROOT)['sth-round']
        # 0.1.0 stored the plain code for a part inserted as STHR-20: its fields print and read as the printed code.
        fields = reader.call('fields', '20', {'code': 'STHR20'})
        self.assertEqual(reader.templates.templates[0].print(fields), 'STHR20')
        self.assertIsNone(reader.parse('STHR20')[1])


if __name__ == '__main__':
    unittest.main()
