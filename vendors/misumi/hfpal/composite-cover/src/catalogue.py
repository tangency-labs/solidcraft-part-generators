"""Independent catalog reader for standard rectangular parts; no design tables are read."""
from dataclasses import dataclass
from pathlib import Path
import re
from runtime.table import read_csv
from runtime.fieldtemplate import default_no_match

DATA = Path(__file__).resolve().parent.parent / 'data'
TYPES = {r['key']: r for r in read_csv(DATA / 'types.csv')}
SIZES = {r['key']: r for r in read_csv(DATA / 'sizes.csv')}
NAME = "MISUMI standard composite cover panels"
LAYOUT = "TAB"
REFUSALS = {r['key']: r['message'] for r in read_csv(DATA / 'refusals.csv')} if (DATA / 'refusals.csv').exists() else {}
def split_code(shown):
    """Read the family's type and tail, with a required standard separator.

    Longer type names are tried first. Only after standard forms fail is the
    joined form considered, solely to explain a refusal.
    """
    names = sorted(set(TYPES) | set(REFUSALS), key=len, reverse=True)
    def fits(tail):
        return 1 <= len(tail) <= 96 and re.fullmatch(r'[A-Z0-9.\-]+', tail)
    def boundary(tail):
        if tail and tail[0] in ' -_/.':
            if len(tail) == 1 or tail[1] in ' -_/.':
                return ''
            return tail[1:]
        return tail
    text = shown.upper()
    for typ in names:
        if not text.startswith(typ):
            continue
        tail = text[len(typ):]
        if LAYOUT == 'T_AB':
            tail = boundary(tail)
        elif tail.startswith('-'):
            tail = tail[1:]
            if tail and tail[0] in ' -_/.':
                continue
        else:
            continue
        if fits(tail):
            return typ, tail, False
    if LAYOUT != 'T_AB':
        for typ in names:
            if text.startswith(typ):
                tail = boundary(text[len(typ):])
                if fits(tail):
                    return typ, tail, True
    return None


def whole(text):
    return bool(re.fullmatch(r'(?:0|[1-9][0-9]*)', text))


def thickness(text):
    if not re.fullmatch(r'(?:0|[1-9][0-9]*)(?:\.[0-9])?', text):
        return None
    return format(float(text), 'g')


@dataclass
class Plate:
    code: str
    type: str
    A: float
    B: float
    T: float
    t_tol: float | None
    material: str
    surface: str
    source: str
    page: str
    row: str

    @property
    def ab_tol(self):
        row = TYPES[self.type]
        if row['large_ab_above'] and max(self.A, self.B) > float(row['large_ab_above']):
            return float(row['large_ab_tol'])
        return float(row['ab_tol'])


def problem(typ, rest):
    """Same refusals as the package reader, in the same order."""
    row = TYPES[typ]
    values = rest.split('-')
    count = 4 if typ == 'MPBD' else 3
    if len(values) != count:
        return 'Only the unmachined standard rectangle is modeled; use ' + row['example']
    if typ == 'MPBD' and values[3] != 'S':
        return 'MPBD color must be S (gray); use ' + row['example']
    if LAYOUT == 'ABT':
        a, b, t = values[:3]
    else:
        t, a, b = values[:3]
    if not whole(a) or not whole(b):
        return 'A and B must be whole millimeters without leading zeros; use ' + row['example']
    key = thickness(t)
    if key is None or f'{typ}-{key}' not in SIZES:
        return 'T is not offered for ' + typ + '; printed T values: ' + row['thicknesses']
    if not int(row['a_min']) <= int(a) <= int(row['a_max']):
        return 'A is outside the printed range ' + row['a_min'] + ' to ' + row['a_max'] + ' mm'
    if not int(row['b_min']) <= int(b) <= int(row['b_max']):
        return 'B is outside the printed range ' + row['b_min'] + ' to ' + row['b_max'] + ' mm'
    if row['ordered'] == 'yes' and int(a) < int(b):
        return 'The catalog requires A >= B; exchange A and B'
    return ''


def parse(code, **opts):
    if opts:
        raise ValueError('No insert options are offered')
    shown = code.strip()
    if len(shown) > 128:
        raise ValueError('code longer than 128 characters')
    match = split_code(shown)
    if not match:
        raise ValueError(default_no_match(shown, NAME))
    typ, rest, joined = match
    if typ in REFUSALS:
        raise ValueError(REFUSALS[typ])
    if joined:
        raise ValueError('Only the unmachined standard rectangle is modeled; use ' + TYPES[typ]['example'])
    wrong = problem(typ, rest)
    if wrong:
        raise ValueError(wrong)
    values = rest.split('-')
    a, b, t = values[:3] if LAYOUT == 'ABT' else (values[1], values[2], values[0])
    t = thickness(t)
    row = SIZES[f'{typ}-{t}']
    number = f'{typ}-{a}-{b}-{t}' if LAYOUT == 'ABT' else f'{typ}-{t}-{a}-{b}'
    if LAYOUT == 'T_AB':
        number = f'{typ}{t}-{a}-{b}' + ('-S' if typ == 'MPBD' else '')
    return Plate(number, typ, float(a), float(b), float(t), float(row['t_tol']) if row['t_tol'] else None,
                 TYPES[typ]['material'], TYPES[typ]['surface'], row['source'], row['page'], row['key'])
