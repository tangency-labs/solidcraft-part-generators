"""Catalog grammar and the checker's own reading of a code (never the design's tables)."""
import csv
import math
import re
from pathlib import Path
from dataclasses import dataclass
DATA = Path(__file__).resolve().parents[1] / 'data'
def read(name):
    with (DATA / name).open() as stream:
        return list(csv.DictReader(stream))
SIZES = {r['model']: r for r in read('dimensions.csv')}
DESIGNS = tuple('ag-' + model[2:].lower() for model in SIZES)
LENGTHS = {r['size']: r for r in read('lengths.csv')}
def station(spec):
    """Spacing of neighboring block stations: a layout choice, not a catalog value."""
    return math.ceil(float(spec['L']) + 2 * float(spec['G']) + 20)


@dataclass(frozen=True)
class CatalogueCode:
    code: str
    model: str
    blocks: int
    x_length: int
    y_length: int
    preload: str
    options: str
    x_mounting: str
    y_mounting: str
    matched_rails: int

def parse_catalogue(code):
    code = code.strip().upper()
    match = re.fullmatch(r'AG(20|25|30)(C|H)(E?)([0-9]+)(R|T)([0-9]+)(E?)/(R|T)([0-9]+)(E?)(Z0|ZA|ZB)P([IVXLCDM]+)?(?:\+([A-Z0-9/+]+))?', code)
    if not match:
        raise ValueError('p.203: AG requires size, load, block count, two rail mounting types and lengths, preload Z0/ZA/ZB, precision P and, for two rails per axis, the numeral II')
    size, load, special, count, xm, xl, xe, ym, yl, ye, preload, rails, opts = match.groups()
    model = 'AG' + size + load
    if model not in SIZES:
        raise ValueError('p.210: AG20C is not in the dimension table')
    if special or xe or ye:
        raise ValueError('p.203: special block or rail (E) needs manufacturer dimensions; not modeled')
    if opts:
        raise ValueError('p.203/207: dust protection and lubrication options are not dimensioned for AG; not modeled')
    if (xm, ym) != ('R', 'R'):
        raise ValueError('p.204: bottom-mounted (T) rail dimensions are in the HG chapter; not modeled')
    if not 1 <= int(count) <= 2:
        raise ValueError('p.203: this generator models 1 or 2 blocks per rail')
    if int(count) == 1 and rails == 'I':
        # p.203 does not define the single-rail form; pp.45, 62, 78, 94 and 120 (EG, WE, MG, QH, QW) print no symbol for it.
        raise ValueError(f'p.203: a single rail per axis has no numeral, as in the other HIWIN series: order {code[:-1]}')
    rails = rails or 'I'
    if not re.fullmatch(r'M*(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})', rails):
        raise ValueError('p.203: the number of rails per axis is a canonical Roman numeral')
    roman_values = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100, 'D': 500, 'M': 1000}
    matched_rails = sum(-roman_values[v] if i+1 < len(rails) and roman_values[v] < roman_values[rails[i+1]]
                        else roman_values[v] for i, v in enumerate(rails))
    if matched_rails != int(count):
        raise ValueError('p.202/203: each block sits where an X rail crosses a Y rail, so rails per axis must equal blocks per rail')
    for length in (int(xl), int(yl)):
        row = LENGTHS[size]
        if length > int(row['maximum']) or length < 100:
            raise ValueError('p.203/209: rail length is 100 to 1200 mm; the AG30 entries 1640 and 2040 exceed the printed maximum')
        if (length - 2*int(row['end'])) % int(row['pitch']):
            raise ValueError('p.209: the standard end distance 20 mm needs L = (n-1)P + 40; other end distances are not in the code')
    spec = SIZES[model]
    overall = float(spec['L']) + 2 * float(spec['G'])
    needed = (station(spec) if int(count) == 2 else 0) + overall
    if min(int(xl), int(yl)) < needed:
        raise ValueError('p.210: the blocks (length L plus nipples) do not fit on a rail this short')
    return CatalogueCode(code, model, int(count), int(xl), int(yl), preload, opts or '', xm, ym, matched_rails)

def parse(code, **opts):
    """Return the independent specification for the insertion."""
    return parse_catalogue(code)
