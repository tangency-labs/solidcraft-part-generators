"""The shaft generator accepts the codes the catalog offers and no others, and its two readers agree (US pp.202-211, 248-253).

The Rhai side runs in tests/sfj_rhai.py; tools/parity repeats the comparison with SolidCraft's own reader in CI.
"""
import csv
from pathlib import Path
import random
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from runtime import registry
from runtime.parity_codes import misumi_sfj_shaft as maker
import sfj_rhai

GENERATOR = registry.find('SFJ20-300')
ROOT = Path(GENERATOR.dir)


def rows(name):
    with (ROOT / name).open(newline='') as stream:
        return {row['key']: row for row in csv.DictReader(stream)}


def checker(code):
    """-> (part, None) or (None, message)."""
    try:
        return GENERATOR.parse(code), None
    except ValueError as refusal:
        return None, str(refusal)


class OfferedCodes(unittest.TestCase):
    def assert_same(self, code):
        """One design accepts what the checker accepts; every design that reads a refused code gives the checker's message.
        -> (part, message, {design: reply or message})"""
        part, message = checker(code)
        accepted, refused = sfj_rhai.read(ROOT, code)
        if part is None:
            self.assertEqual(accepted, {}, code)
            self.assertEqual(set(refused.values()) or {message}, {message}, code)
        else:
            self.assertEqual(len(accepted), 1, (code, refused))
        return part, message, accepted or refused

    def assert_refused(self, code, words):
        """Both readers refuse the code with these words, and a design does read it: the user sees the reason."""
        _, message, refused = self.assert_same(code)
        self.assertIsNotNone(message, code)
        self.assertRegex(message, words)
        self.assertTrue(refused, code + ': no code template fits, so SolidCraft shows no reason')

    def test_codes_txt_names_the_message_of_both_readers(self):
        for line in (ROOT / 'codes.txt').read_text().splitlines():
            if not line.strip() or line.startswith('#'):
                continue
            code, _, comment = line.partition('#')
            with self.subTest(line=line):
                _, message, _ = self.assert_same(code.strip().lstrip('!'))
                self.assertEqual(message, comment.strip() if line.startswith('!') else None)

    def test_every_rule_with_a_refused_example_is_still_there(self):
        text = (ROOT / 'codes.txt').read_text()
        for words in ('require T (US p.252)', 'have no T (US p.248)', 'D - P <= 2', 'only LKC (US pp.249, 253)', '2 <= F', '2 <= T',
                      'RSFPG and RSFPH require', 'stepped shaft range', 'exceeds the printed maximum', 'MD is not modeled', 'SC comes before LKC'):
            with self.subTest(rule=words):
                self.assertIn(words, text)

    def test_types_the_pages_list_and_no_design_draws(self):
        listed = rows('data/unmodelled.csv')
        self.assertEqual(len(listed), 58)
        for typ in listed:
            with self.subTest(typ=typ):
                self.assert_refused(typ + '12-100-M4', '^valid type, not modeled$')

    def test_thread_alterations_are_offered_but_not_modeled(self):
        for code in ('SFJT10-100-MD6', 'SFJT30-250-MSC14', 'SFJC30-250-MSC14-SC5', 'SFJW30-250-M12-ND12',
                     'SFJZ30-250-MSC14-NSC14-SC5', 'SFPG25-400-F20-P16-MD10-SC30', 'SFPH25-400-F20-P16-MD10-T20-SC30'):
            with self.subTest(code=code):
                self.assert_refused(code, 'not modeled')

    def test_other_alterations_are_offered_but_not_modeled(self):
        # The printed ordering codes of pp.203-211, 249 and 253, one per alteration.
        for code in ('SFJ30-250-RC10', 'SFJ30-250-WRC10', 'SFJ30-250-VC8', 'SFJ30-250-WVC180-F8', 'SFJ30-250-KC10-G10',
                     'SFJ30-250-WKC10-C8-KC10-G10', 'SFJ30-250-WSC12-X8', 'SFJT30-250-M12-FC10-E8', 'SFJT30-250-M12-WFC8-A8-E4',
                     'SFJC30-250-M12-SC10-SX15', 'SFJC20-300-M10-SC5-E20-FC40', 'SFJW30-250-M8-N8-WSC12-X8',
                     'SFPG30-400-F25-P16-M10-SC10-FC10-E8', 'SFPH30-400-F25-P16-M10-T20-SC10-LFC10-A0-RFC10-E0',
                     'SFJ30-250-FC10-A8-SC100', 'ZSFJ20-300-SC5', 'ZSFJ20-300-LKC'):
            with self.subTest(code=code):
                self.assert_refused(code, 'not modeled')

    def test_wsc_is_a_conflict_only_where_it_is_offered(self):
        for code in ('SFJ10-100-WSC12-X8', 'SFJW10-100-M5-N4-WSC12-X8'):    # pp.203, 209
            self.assert_refused(code, r'^CONFLICT: US pp\.203, 209 print')
        for code in ('SFJT10-100-M5-WSC12-X8', 'SFJC10-100-M5-SC0-WSC12-X8', 'SFJZ10-100-M5-N4-SC0-WSC12-X8'):    # pp.205, 207, 211
            self.assert_refused(code, '^alteration not modeled for tapped shafts')

    def test_economy_codes_reach_the_reason(self):
        self.assert_refused('E-PSFJT12-60-M6', 'not sold on MISUMI US .*US standard code: PSFJT12-60-M6$')
        self.assert_refused('C-SFJ6-20', r'not sold on MISUMI US \(2019 US catalog\)$')

    def test_a_code_keeps_its_printed_separators(self):
        for code in ('SFJ620', 'SFJ6.20', 'SFJ6 20', 'SFJ6-100LKC', 'SFJT10-100M5', 'SFPG20-100F10-P16-M10-SC5'):
            with self.subTest(code=code):
                self.assertIsNotNone(self.assert_same(code)[1])

    def test_one_way_to_write_a_step_value(self):
        for code, words in (('SFJ6-100-SC05', 'SC requires 1 mm'), ('SFJ6-100-FC05-A0', 'FC requires 1 mm'),
                            ('SFJ6-100-WFC5-A02-E0', 'A requires 1 mm'), ('SFJ6-100-SC1.5', 'SC requires 1 mm'),
                            ('SFPG20-100-F010-P16-M10-SC5', 'ordered L-F-P-M-SC'), ('SFJC10-100-M5-SC05', 'alteration not modeled')):
            with self.subTest(code=code):
                self.assert_refused(code, words)

    def test_sc_stands_before_the_alterations_of_a_tapped_shaft(self):
        # Key of pp.207 and 211: L - M - (N) - SC - (H) - (LKC...).
        self.assert_refused('SFJC12-200-M6-LKC-SC0', '^SC comes before LKC')
        self.assert_refused('SFJZ12-200-M6-N6-LKC-SC0', '^SC comes before LKC')
        self.assertIsNone(self.assert_same('SFJC12-200-M6-SC0-LKC')[1])
        # p.203 prints (LKC / SC...etc.) for straight shafts: no order.
        for code in ('SFJ12-200-LKC-SC0', 'SFJ12-200-SC0-LKC'):
            self.assertIsNone(self.assert_same(code)[1])

    def test_no_text_in_a_code_stands_for_an_absent_field(self):
        self.assert_refused('SFJT12-100-M5-NNONE', 'take M only')
        self.assert_refused('SFJ6-20-NONE', '^alteration not modeled')
        self.assert_refused('SFPG20-100-F10-P16-M10-SC5-NONE', '^alteration not modeled')

    def test_d35_steps_take_no_m30(self):
        """The 30 in the D35 row of pp.248 and 252 is the wrench flat width W; the M selection ends at 24. D40 and D50 have M30."""
        for table in ('data/step.csv', 'parametric/end-stepped-shaft/tables/step.csv'):
            step = rows(table)
            for family in ('PG', 'PH'):
                self.assertEqual(step[family + '35']['m_options'].split('|')[-1], '24')
                self.assertEqual({step[family + size]['m_options'].split('|')[-1] for size in ('40', '50')}, {'30'})
        self.assertEqual(rows('data/flats.csv')['35']['width'], '30')
        self.assert_refused('SFPG35-100-F10-P32-M30-SC0', 'M30 is not in the thread selection')

    def test_limits_outside_every_table_still_name_the_limit(self):
        for code, words in (('SFJ60-100', 'diameter not listed'), ('SFJ30-1501', 'L outside'), ('SFJT60-100-M8', 'diameter not listed'),
                            ('SFPG40-100-F301-P37-M10-SC0', '2 <= F'), ('SFPG50-100-F10-P61-M10-SC0', 'P outside'), ('SFJT6-30', 'thread after L'),
                            ('SFPG20-500', 'ordered L-F-P-M-SC'), ('SFHU20-500', 'ordered L-F-P-M-T-SC'), ('ZSFJ10-200', 'stocked fixed')):
            with self.subTest(code=code):
                self.assert_refused(code, words)

    def test_the_straight_readers_share_one_set_of_rules(self):
        shared = set()
        for design in ('straight-shaft', 'wrench-shaft', 'set-flat-shaft', 'two-set-flat-shaft'):
            text = (ROOT / 'parametric' / design / 'generator.rhai').read_text()
            found = re.findall(r'(?ms)^// ---- The rules of .*?^// ---- End of the shared rules\. ----$', text)
            self.assertEqual(len(found), 1, design)
            shared.add(found[0])
        self.assertEqual(len(shared), 1)
        shared = {re.findall(r'(?ms)^// ---- A code that lacks one hyphen.*?^// ---- End of the missing hyphen\. ----$', path.read_text())[0]
                  for path in (ROOT / 'parametric').glob('*/generator.rhai')}
        self.assertEqual(len(shared), 1)

    def test_readers_agree_at_the_printed_limits(self):
        """Each limit and its neighbor, for every type and size, with the parameters each accepted code gives the model."""
        pick = random.Random(20261221)
        codes = set()
        sizes, stock, tap, step = (rows(f'data/{name}.csv') for name in ('sizes', 'stock', 'tap', 'step'))
        flats = rows('data/flats.csv')
        for typ in rows('data/types.csv'):
            for size, row in sizes.items():
                row = {**row, **stock.get(typ + size, {})}
                low, high, d = int(row['l_min']), int(row['l_max']), int(size)
                ell = int(flats[size]['flat_length']) if size in flats else 0
                codes.update(f'{typ}{size}-{length}' for length in (low - 1, low, high, high + 1))
                codes.update((f'{typ}{size}-{low}.1-LKC', f'{typ}{size}-{low}.1', f'{typ}{size}-100-SC{100 - ell}', f'{typ}{size}-100-SC{101 - ell}',
                              f'{typ}{size}-200-FC{3 * d}-A2', f'{typ}{size}-200-FC{3 * d + 1}-A0', f'{typ}{size}-200-FC5-A{pick.choice((1, 195, 196))}',
                              f'{typ}{size}-200-WFC5-A0-E{pick.choice((1, 187, 188))}'))
        for typ in ('SFJ', 'SFU', 'RSFJ'):
            for key, row in tap.items():
                threads = row['m_options'].split('|')
                for low in {int(row['l_min']), int(row['l_min_g6'])}:
                    for length in (low - 1, low, 500, 501, int(row['l_max']), int(row['l_max']) + 1):
                        n = f'-N{pick.choice(threads)}' if key[0] in 'WZ' else ''
                        sc = f'-SC{pick.choice((0, length - int(flats[key[1:]]["flat_length"])))}' if key[0] in 'CZ' else ''
                        codes.add(f'{typ}{key}-{length}-M{pick.choice(threads)}{n}{sc}{pick.choice(("", "-LKC"))}')
        for typ, entry in rows('data/step-types.csv').items():
            for key, row in step.items():
                if key[:2] != entry['family']:
                    continue
                for p in {int(row['p_min_g6']) - 1, int(row['p_min_g6']), int(row['p_min']), int(row['p_max']), int(row['p_max']) + 1}:
                    f = pick.choice((1, 2, 4 * p, 4 * p + 1, 5 * p, 5 * p + 1))
                    t = f'-T{pick.choice((1, 2, 4 * p, 5 * p + 1))}' if key[:2] == 'PH' else ''
                    codes.add(f'{typ}{key[2:]}-{pick.choice((24, 25, 100, 500, 501, row["l_max"]))}-F{f}-P{p}'
                              f'-M{pick.choice(row["m_options"].split("|"))}{t}-SC{pick.choice((0, 15))}{pick.choice(("", "-LKC"))}')
        valid = 0
        for code in sorted(codes):
            with self.subTest(code=code):
                part, _, replies = self.assert_same(code)
                if part is None:
                    continue
                valid += 1
                got = next(iter(replies.values()))
                want = maker.expected(part)
                self.assertEqual(got['configuration'], want['configuration'])
                for name, value in want['parameters'].items():
                    same = str if name == 'part_type' else float
                    self.assertEqual(same(got['parameters'][name]), same(value), name)
        self.assertGreater(valid, 700)
        self.assertGreater(len(codes) - valid, 700)


if __name__ == '__main__':
    unittest.main()
