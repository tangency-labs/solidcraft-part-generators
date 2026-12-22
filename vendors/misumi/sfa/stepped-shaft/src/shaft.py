"""Ordering-code reader of the checker: MISUMI 2019 US stepped shafts (pp.246-255) and shafts with ring grooves (p.272).

It reads data/*.csv only, never the design tables. The rules run in the same order as in parametric/*/generator.rhai, so both name the
same one. Axes: the D section runs from x = 0 to x = L; the F step ends at x = -F and the T step at x = L + T. On a grooved shaft L runs
between the inner groove walls, as p.272 draws it, so the shaft ends are at x = -N and x = L + N.
"""
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
import csv
import re

from runtime import hyphen

DATA = Path(__file__).resolve().parent.parent / 'data'


def read(name):
    with (DATA / name).open(newline='') as stream:
        return list(csv.DictReader(stream))


def keyed(name):
    return {row['key']: row for row in read(name)}


TYPES, SIZES, GROOVES = keyed('types.csv'), keyed('sizes.csv'), keyed('grooves.csv')
TOLERANCES, THREADS = keyed('tolerances.csv'), keyed('threads.csv')
RULES = {key: Decimal(row['value']) for key, row in keyed('rules.csv').items()}
GROUP = {'G': 'ONE', 'C': 'ONE', 'H': 'BOTH', 'J': 'BOTH', 'A': 'END', 'NA': 'END'}      # one printed ordering table each
ORDER = {'G': 'FPM', 'C': 'FP', 'H': 'FPMT', 'J': 'FPT', 'A': 'FPMN', 'NA': 'FPN'}       # the letters after L, as printed
TENTH = Decimal('0.1')
WHOLE = re.compile('0|[1-9][0-9]*')


class NotPrinted(ValueError):
    """The code is not written as the catalog prints it; one more hyphen may make it a real code."""


@dataclass(frozen=True)
class Shaft:
    code: str
    part_type: str
    family: str
    d: int
    length: float
    f: int = 0          # left step length
    p: int = 0          # step diameter
    t: int = 0          # right step length
    m: int = 0          # thread in the step end(s)
    n: int = 0          # thread in the plain end
    lkc: bool = False
    nwc: bool = False   # grooved shaft with a groove at the left end only

    @property
    def grooved(self):
        return self.family == 'R'

    @property
    def row(self):
        return GROOVES[str(self.d)] if self.grooved else SIZES[GROUP[self.family] + str(self.d)]

    @property
    def tolerance(self):
        return TYPES[self.part_type]['tolerance']

    @property
    def x_min(self):
        return -float(self.row['end_n']) if self.grooved else -self.f

    @property
    def x_max(self):
        if self.grooved:
            return self.length + (0 if self.nwc else float(self.row['end_n']))
        return self.length + self.t

    @property
    def right_thread(self):
        return self.n or (self.m if self.t else 0)


def usage(typ):
    row = TYPES[typ]
    if row['family'] == 'R':
        return f'{typ} is ordered as {typ}<D>-<L>[-NWC], L in whole millimeters (US p.272)'
    letters = ''.join(f'-{c}<{c}>' for c in ORDER[row['family']])
    return f'{typ} is ordered as {typ}<D>-<L>{letters}[-LKC], whole numbers after the letters (US p.{int(row["page"]) + 1})'


def plain(value):
    text = format(value, 'f')
    return text.rstrip('0').rstrip('.') if '.' in text else text


def parse(code, **opts):
    if opts:
        raise ValueError('these shafts have no order options')
    return hyphen.parse(code, read_code, NotPrinted)


def read_code(code):
    code = code.strip().upper()
    head = re.match('[A-Z]+', code)
    typ = head[0] if head else ''
    if typ not in TYPES:
        raise ValueError('not a type of the US stepped or grooved shafts (US pp.246-255, 272)')
    rest = code[len(typ):]
    if TYPES[typ]['family'] == 'R':
        return read_grooved(typ, rest)
    return read_stepped(typ, rest)


def size_and_length(typ, rest):
    """(D, L, what follows) of <D>-<L>[-...]"""
    match = re.fullmatch(r'([1-9][0-9]*)-([0-9]+(?:\.[0-9]+)?)(?:-(.*))?', rest)
    if not match:
        raise NotPrinted(usage(typ))
    return int(match[1]), Decimal(match[2]), [] if match[3] is None else match[3].split('-')


def read_grooved(typ, rest):
    if re.match('[0-9]+-LLC', rest):
        raise ValueError('LLC is not modeled: its drawing moves N to the outer groove wall and no length range is printed for it (US p.272)')
    d, length, options = size_and_length(typ, rest)
    row = GROOVES.get(str(d))
    if row is None:
        raise ValueError(f'D{d} is not listed for {typ} (US p.272)')
    if TOLERANCES[str(d)][TYPES[typ]['tolerance'] + '_upper'] == 'NONE':
        raise ValueError(f'D{d} is not listed for {typ}: f8 types need D of 6 or more (US p.272)')
    nwc = False
    for option in options:
        if option != 'NWC':
            raise NotPrinted(f'alteration {option} is not modeled for {typ}; only NWC (US p.272)')
        if nwc:
            raise ValueError('duplicate NWC')
        nwc = True
    if length % 1:
        raise ValueError('L takes 1 mm steps (US p.272)')
    low, high = Decimal(row['l_min']), Decimal(row['l_max'])
    if typ == 'RSFAR':
        high = min(high, RULES['black_l_max'])
    if not low <= length <= high:
        raise ValueError(f'L must be {low} to {high} for {typ}{d} (US p.272)')
    return Shaft(f'{typ}{d}-{plain(length)}' + ('-NWC' if nwc else ''), typ, 'R', d, float(length), nwc=nwc)


def read_stepped(typ, rest):
    kind = TYPES[typ]
    family, page = kind['family'], int(kind['page'])
    d, length, parts = size_and_length(typ, rest)
    if kind['modeled'] != '1':
        raise ValueError(f'{typ} is a precision type: valid, but not modeled, its grinding undercuts have only upper limits (US p.{page})')
    row = SIZES.get(GROUP[family] + str(d))
    if row is None:
        raise ValueError(f'D{d} is not listed for {typ} (US p.{page})')
    values = dict.fromkeys('FPMTN', 0)
    order = ORDER[family]
    for at, letter in enumerate(order):
        part = parts[at] if at < len(parts) else ''
        if not part.startswith(letter) or not WHOLE.fullmatch(part[1:]):
            raise NotPrinted(usage(typ))
        values[letter] = int(part[1:])
    lkc = False
    for option in parts[len(order):]:
        if option[:1] in tuple('FPMTN') and WHOLE.fullmatch(option[1:]):
            raise NotPrinted(usage(typ))
        if option != 'LKC':
            raise NotPrinted(f'alteration {option} is not modeled for {typ}; only LKC (US p.{page + 1})')
        if lkc:
            raise ValueError('duplicate LKC')
        lkc = True
    limits(typ, family, page, row, d, length, values, lkc)
    f, p, m, t, n = (values[c] for c in 'FPMTN')
    code = f'{typ}{d}-{plain(length)}' + ''.join(f'-{c}{values[c]}' for c in order) + ('-LKC' if lkc else '')
    return Shaft(code, typ, family, d, float(length), f, p, t, m, n, lkc)


def limits(typ, family, page, row, d, length, values, lkc):
    """Every printed limit, then the shapes the page leaves open."""
    f, p, m, t, n = (values[c] for c in 'FPMTN')
    g6 = TYPES[typ]['tolerance'] == 'g6'
    low, high = int(row['p_min_g6' if g6 else 'p_min']), int(row['p_max'])
    if not low <= p <= high:
        raise ValueError(f'P must be {low} to {high} for {typ}{d} (US p.{page})')
    if 'M' in ORDER[family]:
        sold(f'M{m}', str(m), row['m_options'], d, page)
        if m + RULES['step_wall'] > p:
            raise ValueError(f'M{m} needs P of {m + RULES["step_wall"]} or more: M + 3 <= P (US p.{page})')
    if 'N' in ORDER[family]:
        sold(f'N{n}', str(n), row['n_options'], d, page)
        if not g6 and row['n_g6_only'] == str(n):
            raise ValueError(f'N{n} at D{d} is for g6 types only (US p.{page})')
    factor = int(row['f_factor_g6' if g6 else 'f_factor'])
    for letter in 'FT':
        if letter in ORDER[family] and not RULES['step_min'] <= values[letter] <= factor * p:
            raise ValueError(f'{letter} must be 2 to P x {factor} = {factor * p} for {typ}{d} (US p.{page})')
    if length % (TENTH if lkc else 1):
        raise ValueError(f'L takes 1 mm steps, or 0.1 mm steps with LKC (US p.{page + 1})')
    if lkc and d - p <= RULES['lkc_step']:
        raise ValueError(f'LKC does not apply when D - P is 2 or less (US p.{page + 1})')
    low, high = Decimal(row['l_min']), Decimal(row['l_max'])
    if typ.startswith('RSF'):
        if d > RULES['black_d_max']:
            raise ValueError(f'{typ} is printed for D of 30 or less (US p.{page})')
        high = min(high, RULES['black_l_max'])
    if not low <= length <= high:
        raise ValueError(f'L must be {low} to {high} for {typ}{d} (US p.{page})')
    total = f + length + t
    if total > Decimal(row['y_max']):
        raise ValueError(f'the overall length Y = F + L + T must be {row["y_max"]} or less for D{d} (US p.{page})')
    if family == 'NA' and n * RULES['n_length'] > length:
        raise ValueError(f'N{n} needs L of {n * 3} or more: N x 3 <= L (US p.254)')
    threads = m + n + (m if t else 0)
    if RULES['thread_depth'] * threads > total:
        raise ValueError(f'the overall length Y must hold every thread at twice its size (US p.{page})')
    bores = RULES['pilot_depth'] * threads
    if family == 'A' and bores + 2 * RULES['pilot_margin'] >= total:
        raise ValueError('not modeled: at M x 2.5 + 4 + N x 2.5 + 4 >= Y the smaller thread may be shorter by an amount that is not printed (US p.254)')
    if bores >= total:
        raise ValueError(f'not modeled: the tap pilot holes would go through (US p.{page})')
    if RULES['pilot_depth'] * n >= length:
        raise ValueError(f'not modeled: the pilot hole of N{n} would run into the step, and the page does not say what is left of it (US p.{page})')


def sold(name, value, options, d, page):
    listed = options.split('|')
    if value not in listed:
        raise ValueError(f'{name} is not listed for D{d} (US p.{page}): {", ".join(listed)}')
