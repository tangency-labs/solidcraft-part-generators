"""Mirror qh-guideway/generator.rhai; never use checker tables in the reader."""
import importlib
from pathlib import Path
import re
import unittest

from runtime import fieldtemplate
from runtime.table import read_csv

ROOT = Path(__file__).resolve().parents[1] / 'vendors/hiwin/qh/guideway'
DESIGN = ROOT / 'parametric/qh-guideway'
g = importlib.import_module('vendors.hiwin.qh.guideway.src.guideway')


class Reader:
    def __init__(self):
        self.templates = fieldtemplate.load(DESIGN)
        self.tables = {p.stem: {r['key']: r for r in read_csv(p)}
                       for p in (DESIGN / 'tables').glob('*.csv')}

    def num(self, table, key, column):
        return float(self.tables[table][key][column])

    def read(self, code):
        match = self.templates.match(code)
        if match is None:
            raise ValueError(fieldtemplate.default_no_match(code, 'HIWIN QH guideway'))
        fields = match[1]
        code = (fields['series'] + fields['ordering_code']).upper().strip()
        groups = code.split('+')
        def refuse(message):
            raise ValueError(message)
        if len(groups) > 3 or any(not x for x in groups):
            refuse('p.94: empty or excess accessory group')
        options = groups[1] if len(groups) > 1 else ''
        tokens = options.split('/') if options else []
        if any(t not in ('ZZ', 'KK', 'DD', 'E2', 'RC') for t in tokens) or len(set(tokens)) != len(tokens):
            refuse('p.94: unknown or repeated dust/lubrication/cap option')
        if sum(t in ('ZZ', 'KK', 'DD') for t in tokens) > 1:
            refuse('p.94: choose one dust-protection option')
        if 'RC' in tokens and len(tokens) > 1:
            refuse('p.94: RC requires a separate +RC group')
        if len(groups) == 3:
            if groups[2] != 'RC' or options == 'RC':
                refuse('p.94: final accessory group must be +RC once')
            tokens.append('RC')
        base = groups[0]
        grammar = 'p.94: expected QHH/QHW block or QHR rail with a listed size'
        rule = 'p.94: interchangeable block requires Z0/ZA and C/H/P; assembly requires count, mounting, length, preload and accuracy'
        size, block, length, count = '', '', 0, 0
        mounting = material = axes = preload = ''
        special = False
        if base.startswith("QHR"):
            m = re.fullmatch(r'QHR(15|20|25|30|35|45)(R|T)([1-9][0-9]{0,5})(E?)(C|H|P)(M?)', base)
            if not m:
                refuse(grammar)
            size, mounting, length, special, accuracy, material = m.groups()
            length, kind = int(length), 'rail'
        else:
            m = re.fullmatch(r'(QH[HW](15|20|25|30|35|45)[CH][ABC])(E?)(.*)', base)
            if not m:
                refuse(grammar)
            block, size, special, tail = m.groups()
            if block not in self.tables['blocks']:
                refuse('pp.103-106: this block/load/mounting combination is not listed')
            if tail[:1].isdigit():
                m = re.fullmatch(r'([1-9][0-9]{0,5})(R|T)([1-9][0-9]{0,5})(E?)(Z0|ZA|ZB)(SP|UP|C|H|P)(M?)(II|III|IV)?', tail)
                if not m:
                    refuse(rule)
                count, mounting, length, rail_special, preload, accuracy, material, axes = m.groups()
                count, length, kind = int(count), int(length), 'assembly'
                special = special or rail_special
            else:
                m = re.fullmatch(r'(Z0|ZA)(C|H|P)(M?)', tail)
                if not m:
                    refuse(rule)
                preload, accuracy, material = m.groups()
                kind = 'block'
        if kind == 'rail' and (tokens and options != 'RC' or len(tokens) > 1):
            refuse('p.94: interchangeable rail option is RC only')
        if kind == 'block' and 'RC' in tokens:
            refuse('p.94: RC is a rail option, not an interchangeable block option')
        if kind == 'assembly' and size == '15' and preload == 'ZB':
            refuse('p.101 tables 2-5-19/20: QH15 has no ZB entry')
        if kind != 'block' and not 100 <= length <= 4000:
            refuse('p.95 table 2-5-3: rail length must be 100-4000 mm')
        if material and size not in ('15', '20', '25'):
            refuse('p.94 note 4: stainless steel is available only for QH15/20/25')
        for condition, message in (
            (special, 'p.94: special block or rail E has no printed dimensions; not modeled'),
            (mounting == 'T', 'p.94: rail mounting T: chapter 2-5 prints no bottom-mounted hole dimensions; not modeled'),
            (axes, 'p.94 note 1: matched multi-rail axis sets are not modeled'),
            ('E2' in tokens, 'p.94: E2 self-lubrication unit: chapter 2-5 prints no dimensions; not modeled'),
            ('RC' in tokens, 'p.94: RC reinforced cap is not modeled')):
            if condition:
                refuse(message)
        if kind != 'block':
            span = length - 2 * self.num('rails', size, 'E')
            if span < 0 or span % self.num('rails', size, 'P') > .000001:
                refuse('p.103: rail length must be 2E + nP; other end cuts are not modeled')
        if kind == 'rail':
            return code, 'rail'
        family = 'h' if block.startswith('QHH') else 'wa' if block[-1] == 'A' else 'wp'
        if kind == 'block':
            return code, 'block-' + family
        dust = next((t for t in tokens if t in ('ZZ', 'KK', 'DD')), 'SS')
        overall = self.num('lengths', size + block[5], dust)
        if count > 4:
            refuse('p.94: the design models at most 4 blocks per rail')
        nipple = self.num('blocks', block, 'G')
        gap = nipple + self.num('drawn', 'block_gap', 'value')
        if count * overall + (count - 1) * gap + 2 * nipple > length:
            refuse('p.94: the ordered blocks with their grease nipples do not fit on the rail')
        return code, f'set-{family}{count}'


def even_product(axes, cap=12000):
    """Even mixed-radix sample including both endpoints, without a huge list."""
    total = 1
    for axis in axes:
        total *= len(axis)
    for i in range(min(total, cap)):
        index = i if total <= cap else i * (total - 1) // (cap - 1)
        values = []
        for axis in reversed(axes):
            index, remainder = divmod(index, len(axis))
            values.append(axis[remainder])
        yield tuple(reversed(values))


class QHReader(unittest.TestCase):
    def test_fieldtemplate_reader_matches_checker(self):
        reader = Reader()
        samples = {}
        for line in (ROOT / 'codes.txt').read_text().splitlines():
            code, _, message = line.partition('#')
            code = code.strip()
            if code:
                samples[code.lstrip('!')] = (not code.startswith('!'), message.strip())
        # p.94 fields; dust choices come from the p.100 generated length columns.
        dust = ['', *('+' + c for c in reader.tables['lengths']['15C']
                       if c in ('ZZ', 'KK', 'DD'))]
        accessories = dust + ['+E2', '+RC'] + [d + '/E2' for d in dust if d]
        accessories += [a + '+RC' for a in accessories if a and a != '+RC']
        blocks = list(reader.tables['blocks'])
        sizes = list(reader.tables['rails'])
        for block, preload, accuracy, material, special, option in even_product(
                [blocks, ['Z0', 'ZA'], ['C', 'H', 'P'], ['', 'M'], ['', 'E'], accessories]):
            samples.setdefault(f'{block}{special}{preload}{accuracy}{material}{option}', (None, ''))
        for block, count, mount, length, preload, accuracy, material, special, axes, option in even_product(
                [blocks, ['1', '2', '3', '4', '5'], ['R', 'T'],
                 ['99', '100', '101', '340', '360', '465', '1620', '4000', '4001'],
                 ['Z0', 'ZA', 'ZB'], ['C', 'H', 'P', 'SP', 'UP'], ['', 'M'], ['', 'E'],
                 ['', 'II', 'III', 'IV'], accessories]):
            samples.setdefault(f'{block}{count}{mount}{length}{special}{preload}{accuracy}{material}{axes}{option}', (None, ''))
        for prefix, size, mount, length, special, accuracy, material, option in even_product(
                [["QHR"], sizes, ['R', 'T'], ['99', '100', '101', '340', '360', '465', '1620', '4000', '4001'],
                 ['', 'E'], ['C', 'H', 'P'], ['', 'M'], accessories]):
            samples.setdefault(f'{prefix}{size}{mount}{length}{special}{accuracy}{material}{option}', (None, ''))
        def outcome(parse, code):
            try:
                return True, parse(code)
            except ValueError as error:
                return False, str(error)
        for code, (valid, message) in samples.items():
            for spelling in (code, code.lower()):
                with self.subTest(code=spelling):
                    expected = outcome(lambda c: (g.parse(c).code, g.parse(c).configuration), spelling)
                    actual = outcome(reader.read, spelling)
                    if code.startswith('HGR'):
                        # The ordering template never matches an HGR rail, so only the checker names its generator.
                        self.assertFalse(actual[0])
                        self.assertEqual(expected, (False, message))
                        continue
                    self.assertEqual(actual, expected)
                    if valid is not None:
                        self.assertEqual(actual[0], valid)
                    if message:
                        self.assertEqual(actual, (False, message))
