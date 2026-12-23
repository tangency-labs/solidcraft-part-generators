"""The accepted codes are the ones 2019 US pp.307-308 print, and every reader refuses the others for the same reason.

The validation part of each Rhai reader is transliterated to Python and run on that design's own tables, so a change in a
reader that the checker does not share fails here. SolidCraft itself still runs the readers in CI.
"""
import csv
import re
import tomllib
import unittest

from test_shf import GEN, holder
from runtime.fieldtemplate import load

NUMBERS = 'D and H must be plain numbers without signs, exponents or leading zeros; H has at most one decimal digit'
USAGE = 'Order SHST or SHWT type and D, then -H; alterations are not supported'
RANGE = 'H outside the printed configurable range (0.1 mm increments)'
ELSEWHERE = ': drawn by another design of this generator'


class Refused(Exception):
    pass


def expression(text):
    """One Rhai expression of the readers' small subset, as Python."""
    parts = re.split(r'("[^"]*")', text)
    for i in range(0, len(parts), 2):
        s = parts[i].replace('== ()', 'is None').replace('!= ()', 'is not None')
        s = s.replace('.to_string()', '').replace('.chars()', '').replace('.starts_with(', '.startswith(')
        s = s.replace('&&', ' and ').replace('||', ' or ').replace('parse_float(', 'float(').replace('parse_int(', 'int(')
        s = re.sub(r'!(?!=)', ' not ', s)
        parts[i] = re.sub(r'\b(true|false)\b', lambda m: m[1].title(), s)
    s = ''.join(parts)
    s = re.sub(r'(\w+(?:\[\w+\])?)\.len\(\)', r'len(\1)', s)
    s = re.sub(r'("[^"]*"|\w+)\.contains\(', r'contains(\1, ', s)
    return re.sub(r'(\w+(?:\[\w+\])?)\.sub_string\(', r'substring(\1, ', s).strip()


def transliterate(source):
    """The reader's functions up to the point where a code is accepted, as Python source."""
    source = source[:source.index('    let params = #{')] + '    typ\n}\n'
    source = re.sub(r'^\s*//.*$', '', source, flags=re.M)
    out, depth = [], 0
    for text, end in re.findall(r'((?:"[^"]*"|[^"{};])*)([{};])', source):
        text = ' '.join(text.split())
        pad = '    ' * depth
        if end == '{':
            head = re.sub(r'^fn ', 'def ', text)
            head = re.sub(r'^else if ', 'elif ', head)
            keyword = head.split(' ', 1)[0]
            if keyword in ('if', 'elif'):
                head = keyword + ' ' + expression(head[len(keyword):])
            elif keyword == 'for':
                head = expression(head)
            out.append(pad + head + ':')
            depth += 1
            continue
        if text:
            mutation = re.fullmatch(r'(\w+)\.(trim|make_upper)\(\)', text)
            if mutation:
                out.append(f"{pad}{mutation[1]} = {mutation[1]}.{ {'trim': 'strip', 'make_upper': 'upper'}[mutation[2]] }()")
            elif end == '}':        # a block's last expression is its value
                out.append(pad + 'return ' + expression(text))
            else:
                out.append(pad + expression(re.sub(r'^let ', '', text)))
        if end == '}':
            depth -= 1
    return '\n'.join(out)


class Fields:
    def __init__(self, code):
        self.code = code


def reader(design):
    tables = {}
    for path in (design/'tables').glob('*.csv'):
        with path.open(newline='') as stream:
            tables[path.stem] = {r['key']: r for r in csv.DictReader(stream)}

    def refuse(kind, message):
        raise Refused(message)

    scope = dict(refuse=refuse, contains=lambda whole, part: part in whole,
                 table=lambda name, key, column: tables[name].get(key, {}).get(column),
                 substring=lambda text, start, count=None: text[start:] if count is None else text[start:start+count])
    exec(transliterate((design/'generator.rhai').read_text()), scope)
    templates = load(design)

    def run(code):
        matched = templates.match(code)
        if matched is None:
            return None             # SolidCraft refuses it before the reader runs
        try:
            return True, scope['resolve'](Fields(matched[1]['code']))
        except Refused as ex:
            return False, str(ex)
    return run


READERS = {p.parent.name: reader(p.parent) for p in sorted(GEN.glob('parametric/*/generator.rhai'))}


def checker(code):
    try:
        return True, holder.parse(code).part_type
    except ValueError as ex:
        return False, str(ex)


def refusal(code):
    accepted, message = checker(code)
    return None if accepted else message


class Agreement(unittest.TestCase):
    def agree(self, code):
        wanted = checker(code)
        answers = {name: a for name, run in READERS.items() if (a := run(code)) is not None}
        if not answers:             # no template fits: the checker only has to refuse it too
            self.assertFalse(wanted[0], code)
        elif wanted[0]:             # one design draws it, the others say so
            self.assertEqual([a for a in answers.values() if a[0]], [wanted], code)
            self.assertTrue(all(a[1].endswith(ELSEWHERE) for a in answers.values() if not a[0]), code)
        else:                       # every design gives the checker's reason
            self.assertEqual(set(answers.values()), {wanted}, code)
        return wanted

    def test_every_type_and_size_near_each_height(self):
        tails = ('', 'B', 'BH', 'BK', 'BN', 'M', 'MH', 'MK', 'MN', 'S', 'SH', 'SK', 'SN', 'A', 'AH', 'AK', 'AN',
                 'D', 'DH', 'DK', 'DN', 'BHN', 'NB', 'X', 'BCL', 'MCL', 'SCL')
        sizes = ('1', '3', '4', '5', '6', '8', '08', '10', '12', '13', '15', '16', '18', '20', '25', '30', '35', '40', '50', '60')
        heights = ('9.9', '10', '10.0', '15', '20', '20.1', '25', '030', '30', '40', '40.1', '50', '60', '60.1', '80', '80.1')
        accepted = 0
        for prefix in ('SHST', 'SHWT'):
            for tail in tails:
                for size in sizes:
                    for height in heights:
                        accepted += self.agree(f'{prefix}{tail}{size}-{height}')[0]
        self.assertGreater(accepted, 1000)

    def test_malformed_codes(self):
        for prefix in ('SHST', 'SHWT'):
            for tail in ('', 'B', 'B8', 'B8-', 'B-25', 'B8-25-TAP', 'B8--25', 'B8.0-25', 'BH8-25.', 'BH8-.5', 'BH8-25.05',
                         'BH8-2e1', 'BH8-0.5', 'BH8-0', 'BH0-25', 'B8 -25', 'B8/25', 'BH8-+25', '8-25', '-8-25', 'B8-25X',
                         'BCL20-30-M', 'BCL20', 'B.8-25'):
                self.agree(prefix+tail)

    def test_spelling_the_template_normalizes(self):
        """SolidCraft's templates ignore case and one separator after the literal prefix; the part number is canonical."""
        for code in ('shstm8-25', ' SHSTM8-25 ', 'SHST-M8-25', 'SHST M8-25'):
            self.assertTrue(self.agree(code)[0], code)
            self.assertEqual(holder.parse(code).code, 'SHSTM8-25')
        for code in ('SHST--M8-25', 'SHSTM-8-25', 'S-HSTM8-25', '\u017fhstm8-25'):
            self.assertFalse(self.agree(code)[0], code)

    def test_reader_fields_print_the_ordering_code_once(self):
        """The template prints the prefix, so fields() must not return it again."""
        for name in READERS:
            design = GEN/'parametric'/name
            source = (design/'generator.rhai').read_text()
            found = re.search(r'let code = parameters\.code;\s*#\{ code: code\.sub_string\((\d+)\) \}', source)
            self.assertIsNotNone(found, name)
            for line in (GEN/'codes.txt').read_text().splitlines():
                answer = None if line.startswith(('#', '!')) else READERS[name](line)
                if answer and answer[0]:
                    printed = load(design).templates[0].print({'code': line[int(found[1]):]})
                    self.assertEqual(printed, line)


class PrintedAvailability(unittest.TestCase):
    """Typed from the ordering tables of pp.307-308, not read from data/."""
    LOW = {3: 10, 4: 10, 5: 10, 6: 10, 8: 10, 10: 10, 12: 10, 13: 15, 15: 15, 16: 15, 18: 20, 20: 20, 25: 20, 30: 25,
           35: 25, 40: 30, 50: 40}
    STANDARD = {3: 20, 4: 20, 5: 25, 6: 25, 8: 40, 10: 30, 12: 30, 13: 30, 15: 30, 16: 40, 18: 60, 20: 60, 25: 60, 30: 60,
                35: 60, 40: 80, 50: 80}
    IN_PARENTHESES = (8, 10, 12, 13, 15, 16, 25, 35)        # the lowest H, not for the dowel hole types
    WIDE = {8: 40, 10: 60, 12: 60, 13: 60, 15: 60, 16: 60, 20: 80, 25: 80, 30: 80, 35: 80, 40: 80, 50: 80}
    STEPS = (10, 15, 20, 25, 30, 40, 50, 60, 80)

    def offered(self):
        def heights(size, top): return [h for h in self.STEPS if self.LOW[size] <= h <= top]
        out = set()
        for size, top in self.STANDARD.items():
            for h in heights(size, top):
                out |= {f'SHST{t}{size}-{h}' for t in 'BMSAD'}
                if size >= 8 and not (size in self.IN_PARENTHESES and h == self.LOW[size]):
                    out |= {f'SHST{t}K{size}-{h}' for t in 'BMS'}
                if size >= 8 and size not in (15, 18, 50):
                    out |= {f'SHWT{t}{size}-{h}' for t in 'BMSA'}
        for size, top in self.WIDE.items():
            for h in heights(size, top):
                out |= {f'SHST{t}N{size}-{h}' for t in 'BMSA'}
                if size < 50 and not (size == 40 and h == 30):      # p.308 prints no H 30 for the wide D 40
                    out |= {f'SHWT{t}N{size}-{h}' for t in 'BMSA'}
        return out

    def test_selectable_heights_are_exactly_the_printed_ones(self):
        accepted = {f'{p}{t}{size}-{h}' for p in ('SHST', 'SHWT') for t in
                    [a+b for a in 'BMSADX' for b in ('', 'K', 'N')] for size in range(1, 61) for h in range(5, 91)
                    if refusal(f'{p}{t}{size}-{h}') is None}
        self.assertEqual(accepted, self.offered())

    def test_configurable_ranges_are_the_printed_ones(self):
        for prefix, letters, sizes in (('SHST', 'BMSAD', set(self.STANDARD)),
                                       ('SHWT', 'BMSA', set(self.STANDARD)-{3, 4, 5, 6, 15, 18, 50})):
            for letter in letters:
                for size in range(1, 61):
                    accepted = [t for t in range(50, 901) if refusal(f'{prefix}{letter}H{size}-{t//10}.{t%10}') is None]
                    wanted = list(range(self.LOW[size]*10, self.STANDARD[size]*10+1)) if size in sizes else []
                    self.assertEqual(accepted, wanted, (prefix, letter, size))


class Refusals(unittest.TestCase):
    def test_messages(self):
        for code, message in {
            'SHSTB8-025': NUMBERS, 'SHSTB08-25': NUMBERS, 'SHSTBH8-25.05': NUMBERS, 'SHWTBH8-10.01': NUMBERS,
            'SHSTB8-25.0': 'H must be a printed selectable height for SHSTB8 in the 2019 US p.307 table',
            'SHSTBK8-10': 'H must be a printed selectable height for SHSTBK8 in the 2019 US p.307 table',
            'SHWTB8-11': 'H must be a printed selectable height for SHWTB8 in the 2019 US p.308 table',
            'SHSTBH8-40.1': RANGE, 'SHWTBH8-9.9': RANGE,
            'SHSTBK5-15': 'D must be a size in the 2019 US p.307 table for SHSTBK',
            'SHWTB15-20': 'D must be a size in the 2019 US p.308 table for SHWTB',
            'SHSTAK8-20': 'SHSTAK is not a type in the 2019 US p.307 table',
            'SHSTDN8-20': 'SHSTDN is not a type in the 2019 US p.307 table',
            'SHWTD8-20': 'SHWTD is not a type in the 2019 US p.308 table',
            'SHWTBK8-20': 'SHWTBK is not a type in the 2019 US p.308 table',
            'SHWTB8-25-TAP': USAGE, 'SHSTBK8-20-TAP': USAGE, 'SHTX8-25': USAGE, 'SHAZ10': USAGE,
        }.items():
            with self.subTest(code=code):
                self.assertEqual(refusal(code), message)

    def test_offered_types_without_a_design_say_not_modeled(self):
        for code, page in {'SHSTBCL20-30-M': 312, 'SHSTMCL8-40-B': 312, 'SHTB8-25': 306, 'SHTMK8-25': 306, 'SHPTM8-25': 309,
                           'SHA10': 303, 'SHATN20': 303, 'SHFTL16': 302, 'SHTCS2025': 304, 'SHTDT1320': 305}.items():
            with self.subTest(code=code):
                here = ' here; misumi.shtb.set-screw-support makes it' if page == 306 else ''
                self.assertEqual(refusal(code), f'{code}: valid type, not modeled{here} (2019 US p.{page})')

    def test_refused_samples_carry_the_exact_reason(self):
        lines = [x for x in (GEN/'codes.txt').read_text().splitlines() if x and not x.startswith('#')]
        self.assertLessEqual(sum(not x.startswith('!') for x in lines), 200)
        for line in lines:
            if line.startswith('!'):
                code, message = line[1:].split('  # ', 1)
                with self.subTest(code=code):
                    self.assertEqual(refusal(code), message)

    def test_manifest_patterns_follow_the_ordering_key(self):
        patterns = [re.compile(m['pattern'], re.I) for m in
                    tomllib.loads((GEN/'generator.toml').read_text())['declares']['matches']]
        def claims(code): return sum(bool(p.search(code)) for p in patterns)
        for code in ('SHSTM8-25', 'SHSTMH8-25.6', 'SHSTMN20-30', 'SHSTMK8-20', 'SHWTM8-25', 'SHWTMH8-25.6', 'SHWTSN30-40'):
            self.assertEqual(claims(code), 1, code)
        for code in ('SHSTM8-25.6', 'SHSTM8-025', 'SHSTMN20-30.0', 'SHSTMK08-20', 'SHWTM8-25.0', 'SHWTSN30-040'):
            self.assertEqual(claims(code), 0, code)


if __name__ == '__main__':
    unittest.main()
