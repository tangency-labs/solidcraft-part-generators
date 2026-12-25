"""A wrong ordering code is answered with a sentence, never with a raw script error of the code reader (generator.rhai).

parse_int() and parse_float() stop the script on letters, on an empty text and, for parse_int(), on more than 18 digits or so. A template
field is no protection: a text field with escape = "[0-9]" takes letters too (runtime/fieldtemplate.py), and a field for a code without its
hyphens takes long runs of digits. Three tests, all without SolidCraft:
- every parse call on text from the code has a digit check in front of it, in its function or in every function that calls it;
- damaged forms of listed codes never end in a script error;
- the inputs that did, and the sentence that answers them now.
"""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import registry
from runtime.rhai_static import _strip
from tests import hiwin_rhai, rhai_reader

PARSE = re.compile(r'\bparse_(?:int|float)\s*\(')
DIGITS = re.compile(r'"0123456789|>= "0"')           # how the readers look at one character
READS_TABLE = re.compile(r'\b(?:table|cell)\s*\(')
NAME = re.compile(r'[A-Za-z_]\w*')

# Readers without a digit check, looked at by hand: (generator, function) and why the text it parses is always a number.
REVIEWED = {
    ('hiwin.ag.guideway', 'rail_length'): 'the length field is an int of the template, not text',
    ('hiwin.ag.guideway', 'resolve'): 'block_count is an int of the template, not text',
    ('misumi.atp.timing-pulley', 'check_family'): 'the teeth are in the printed table before they are parsed',
    ('misumi.atp.timing-pulley', 'resolve'): 'check_family() refused teeth that are not in the printed table',
    ('misumi.spj.hollow-shaft', 'size_problem'): 'the size is in the printed list before it is parsed',
    ('misumi.sseb.miniature-guide', 'cut_problem'): 'split_rest() lets only digits and one point through',
    ('misumi.sseb.miniature-guide', 'range_problem'): 'split_rest() lets only digits and one point through',
    ('misumi.sseb.miniature-guide', 'length_problem'): 'split_rest() lets only digits and one point through',
    ('misumi.aroe.aluminum-roller', 'range_fault'): 'every number field is an int of the template, not text',
    ('misumi.aroe.aluminum-roller', 'limit_fault'): 'every number field is an int of the template, not text',
    ('misumi.aroe.aluminum-roller', 'resolve'): 'every number field is an int of the template, not text',
    ('misumi.rolla.pipe-roller', 'cut_fault'): 'every number field is an int of the template, not text',
    ('misumi.rolla.pipe-roller', 'resolve'): 'every number field is an int of the template, not text',
    ('misumi.rols.roller', 'length_fault'): 'every number field is an int of the template, not text',
    ('misumi.rols.roller', 'resolve'): 'every number field is an int of the template, not text',
    ('misumi.rolsn.tapped-roller', 'length_fault'): 'every number field is an int of the template, not text',
    ('misumi.rolsn.tapped-roller', 'resolve'): 'every number field is an int of the template, not text',
    ('misumi.ronus.set-screw-roller', 'resolve'): 'every number field is an int of the template, not text',
    ('misumi.rorb.bearing-roller', 'length_fault'): 'every number field is an int of the template, not text',
    ('misumi.rorb.bearing-roller', 'resolve'): 'every number field is an int of the template, not text',
    ('misumi.rorla.bearing-pipe-roller', 'cut_fault'): 'every number field is an int of the template, not text',
    ('misumi.rorla.bearing-pipe-roller', 'resolve'): 'every number field is an int of the template, not text',
    ('misumi.rorpos.plastic-roller', 'range_fault'): 'every number field is an int of the template, not text',
    ('misumi.rorpos.plastic-roller', 'resolve'): 'every number field is an int of the template, not text',
    ('misumi.rorusp.bearing-roller', 'length_fault'): 'every number field is an int of the template, not text',
    ('misumi.rorusp.bearing-roller', 'resolve'): 'every number field is an int of the template, not text',
    ('misumi.rousp.press-fit-roller', 'length_fault'): 'every number field is an int of the template, not text',
    ('misumi.rousp.press-fit-roller', 'resolve'): 'every number field is an int of the template, not text',
}
# fields() writes the code of a part that is already inserted: its arguments are the design's own values, never what a user typed.
OWN_VALUES = {'fields', 'wrench_letters'}

NINES = '9' * 20                                     # parse_int() reads up to 9223372036854775807
FAILED = {                                           # generator: the codes that ended in a script error, and part of the answer now
    'misumi.pjl.spring-plunger': [
        ('PJLH8-AB', 'stroke AB is not offered for PJLH8 (2019 US catalog p.1760-1761); offered: 3, 5'),
        ('PJLR12-AB', 'stroke AB is not offered for PJLR12 (2019 US catalog p.1760-1761); offered: 5, 10, 15'),
        ('PJHTP12-1A', 'stroke 1A is not offered for PJHTP12 (2019 US catalog p.1760-1761); offered: 15, 20'),
        ('JJPPNAB-1.5', 'MAB is not offered for JJPPN (2019 US catalog p.1760); offered: 2, 3, 4, 5'),
    ],
    'misumi.shsc.shaft-support': [
        ('SHSBB25' + NINES, 'expected a code like SHSBB8-15'),
        ('SHSBB25HC' + NINES, 'expected a code like SHSBB8-15'),
        ('SHSC25' + NINES, 'expected a code like SHSC'),
    ],
    'misumi.rtwn.ring-and-pin': [('NSPN5-AB', 'L AB mm is not listed for No. 5 (')],
    'misumi.sseb.miniature-guide': [('SSEB8-1.2.3', 'is not a MISUMI miniature linear guide ordering code')],
    'hiwin.eg.guideway': [(f'EGH15CA{NINES}R280ZAC', 'at most two blocks per rail')],
    'hiwin.hg.guideway': [(f'HGH20CA{NINES}R1000ZAC', 'block count: write how many blocks one rail carries')],
    'hiwin.qe.guideway': [(f'QEH15CA1R{NINES}ZAC', 'p.109: rail length must be 100–4000 mm')],
    'hiwin.rg.guideway': [(f'RGH15CA{NINES}R340ZAP', 'the designs cover 1 to 4 blocks (p.152)')],
}


def closing(text, at):
    """The place of the bracket that closes the one at `at`."""
    pairs = {'(': ')', '{': '}'}
    opened, closed, depth = text[at], pairs[text[at]], 0
    for i in range(at, len(text)):
        depth += (text[i] == opened) - (text[i] == closed)
        if depth == 0:
            return i
    raise ValueError(f'no closing {closed}')


class Script:
    """The functions of one reader, and where each parse call gets its text."""

    def __init__(self, source):
        clean = _strip(source)                       # strings and comments blanked, positions kept
        self.source, self.functions = source, {}
        for found in re.finditer(r'\bfn\s+(\w+)\s*\(([^)]*)\)\s*\{', clean):
            end = closing(clean, found.end() - 1)
            code = clean[found.end():end]
            texts = re.sub(r'//[^\n]*', lambda m: ' ' * len(m[0]), source[found.end():end])
            self.functions[found[1]] = (NAME.findall(found[2]), code, texts, found.end())
        self.checks = {name for name, (_, _, texts, _) in self.functions.items() if DIGITS.search(texts)}
        grown = True
        while grown:                                 # a function that calls a digit check is one too: problem(), pieces(), shaped()
            more = {name for name in self.functions if name not in self.checks and self.called(name, self.checks)}
            self.checks |= more
            grown = bool(more)
        direct = {name for name, (_, code, _, _) in self.functions.items() if READS_TABLE.search(code)}
        self.tables = direct | {'table', 'cell'}

    def called(self, name, names, before=None):
        code = self.functions[name][1][:before]
        return any(found[1] in names for found in re.finditer(r'\b(\w+)\s*\(', code))

    def checked(self, name, at):
        return bool(DIGITS.search(self.functions[name][2][:at])) or self.called(name, self.checks, at)

    def argument(self, name, call):
        """The text inside the brackets, or the receiver of a method call: text.parse_int()."""
        code = self.functions[name][1]
        opened = code.index('(', call.start())
        inside = code[opened + 1:closing(code, opened)].strip()
        if inside:
            return inside
        before = re.search(r'([\w.]+(?:\([^()]*\))?(?:\[[^\]]*\])?)\.$', code[:call.start()])
        return before[1] if before else ''

    def from_table(self, name, text, at, depth=4):
        """The text is a table cell, or a variable that holds one."""
        if any(found[1] in self.tables for found in re.finditer(r'\b(\w+)\s*\(', text)):
            return True
        first = NAME.search(text)
        if not first or not depth:
            return False
        code = self.functions[name][1][:at]
        made = list(re.finditer(rf'\b(?:let\s+{first[0]}\s*=|for\s+{first[0]}\s+in\b)([^;{{]*)', code))
        return bool(made) and self.from_table(name, made[-1][1], made[-1].start(), depth - 1)

    def fine(self, name, text, at, seen=()):
        if name in OWN_VALUES or self.checked(name, at) or self.from_table(name, text, at):
            return True
        if name in seen:
            return False
        calls = [(other, call) for other, (_, code, _, _) in self.functions.items()
                 for call in re.finditer(rf'(?<!\.)\b{name}\s*\(', code)]
        return bool(calls) and all(self.fine(other, self.argument(other, call), call.start(), (*seen, name)) for other, call in calls)

    def unchecked(self):
        """-> (function, line) of each parse call without a digit check in front of it."""
        for name, (_, code, _, start) in self.functions.items():
            for call in PARSE.finditer(code):
                if not self.fine(name, self.argument(name, call), call.start()):
                    yield name, self.source.count('\n', 0, start + call.start()) + 1


def damaged(code):
    """The code with one run of digits made unreadable: letters, too many digits, nothing, two points, zero."""
    for run in re.finditer(r'[0-9]+', code):
        for text in ('AB', NINES, '', '1.2.3', '0'):
            yield code[:run.start()] + text + code[run.end():]
    yield re.sub(r'-(?=[0-9])', '', code)
    yield code + NINES


class Evaluator(unittest.TestCase):
    def test_parse_calls_fail_where_rhai_fails(self):
        self.assertEqual((rhai_reader.parse_int('007'), rhai_reader.parse_int(str(2**63 - 1))), (7, 2**63 - 1))
        self.assertEqual((rhai_reader.parse_float('5.'), rhai_reader.parse_float('.5'), rhai_reader.parse_float(NINES)), (5.0, 0.5, 1e20))
        for parse, texts in ((rhai_reader.parse_int, ('', 'AB', '1A', '1.5', '1_0', NINES, 5, None)),
                             (rhai_reader.parse_float, ('', 'AB', '1.2.3', '.', '1_0', 'nan', 5.0, None))):
            for text in texts:
                with self.subTest(parse=parse.__name__, text=text), self.assertRaises(rhai_reader.ScriptError):
                    parse(text)


class DigitChecks(unittest.TestCase):
    def test_every_parse_call_on_code_text_has_a_digit_check_before_it(self):
        found, used = [], set()
        for generator in registry.generators():
            for path in sorted(generator.dir.glob('parametric/*/generator.rhai')):
                for name, line in Script(path.read_text(encoding='utf-8')).unchecked():
                    if (generator.id, name) in REVIEWED:
                        used.add((generator.id, name))
                    else:
                        found.append(f'{path.relative_to(ROOT)}:{line}: {name}() parses text no digit check has seen')
        self.assertEqual(found, [], 'check the digits first and refuse with the listed values, or add the function to REVIEWED with the reason')
        self.assertEqual(used, set(REVIEWED), 'a reviewed exception that is no longer needed')

    def test_the_rule_finds_the_missing_check(self):
        body = 'fn near(listed, wanted) { let n = parse_float(wanted); n }\nfn resolve(fields) { %s near([], fields.size) }\n'
        check = 'fn digits(text) { for c in text.split("") { if !"0123456789".contains(c) { return false; } } true }\n'
        self.assertEqual(list(Script(body % '').unchecked()), [('near', 1)])
        self.assertEqual(list(Script(check + body % '').unchecked()), [('near', 2)])
        self.assertEqual(list(Script(check + body % 'if !digits(fields.size) { refuse("invalid", "no"); }').unchecked()), [])
        self.assertEqual(list(Script('fn n(key) { let v = table("a", key, "b"); parse_float(v.to_string()) }').unchecked()), [])
        self.assertEqual(list(Script('fn resolve(fields) { fields.size.parse_int() }').unchecked()), [('resolve', 1)])


class Answers(unittest.TestCase):
    def test_the_codes_that_ended_in_a_script_error(self):
        generators = {g.id: g for g in registry.generators()}
        for name, cases in FAILED.items():
            for code, sentence in cases:
                with self.subTest(code=code):
                    accepted, message = hiwin_rhai.read(generators[name].dir, code)
                    self.assertIsNone(accepted)
                    self.assertIn(sentence, message)

    def test_leading_zeros_of_a_shaft_support_still_read_as_the_listed_height(self):
        generator = next(g for g in registry.generators() if g.id == 'misumi.shsc.shaft-support')
        _, message = hiwin_rhai.read(generator.dir, 'SHSBB25-030')
        self.assertIn('order SHSBB25-30', message)

    def test_damaged_codes_never_end_in_a_script_error(self):
        found, unread = [], []
        for generator in registry.generators():
            codes = [line.code for line in generator.codes() if line.valid and not line.opts]
            for path in sorted(generator.dir.glob('parametric/*/generator.rhai')):
                try:
                    reader = hiwin_rhai.Reader(path.parent)
                except SyntaxError:                  # a construct the evaluator does not know; the digit rule above still covers it
                    unread.append(generator.id)
                    continue
                for code in {text for listed in codes[:1] + codes[-1:] for text in damaged(listed)}:
                    try:
                        reader.parse(code)
                    except (rhai_reader.ScriptError, IndexError) as error:
                        found.append(f'{path.parent.relative_to(ROOT)}: {code}: {type(error).__name__} {error}')
                    except (AttributeError, KeyError, NameError, RuntimeError, SyntaxError, TypeError):
                        continue                     # the evaluator's own limits, not proof of an error in SolidCraft
        self.assertEqual(found, [])
        self.assertFalse(set(FAILED) & set(unread))


if __name__ == '__main__':
    unittest.main()
