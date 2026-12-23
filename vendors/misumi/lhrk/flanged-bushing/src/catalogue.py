"""MISUMI flanged linear bushings (compact single, standard double, opposite counterbored): ordering-code reader and catalog rows.

Source S1: MISUMI FA catalog 2019 US, pp.380-381; the black chrome sizes of the double types are on p.374 (S2). Every number is in
data/*.csv. This module never reads the design's tables.

Code: <type><dr>[L|G|H]. The L, G and H grease letters are the ones of the part number examples (p.380 prints its own example list
one line off; pp.374 and 381 print L, G, H against L, G, H).
"""
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / 'data'
TYPES = {r['key']: r for r in read_csv(DATA / 'types.csv')}
SINGLE = {r['key']: r for r in read_csv(DATA / 'single_sizes.csv')}
DOUBLE = {r['key']: r for r in read_csv(DATA / 'double_sizes.csv')}
COMPACT_OVER_D = float({r['key']: r for r in read_csv(DATA / 'drawing.csv')}['compact_over_d']['value'])
TYPE = re.compile('(%s)(.+)' % '|'.join(sorted(map(re.escape, TYPES), key=len, reverse=True)))
REST = re.compile(r'([0-9]{1,3})(?:[ \-_/.]?([LGH]))?')
FORM = ': a code here is the type, the shaft size dr and at most one grease letter L, G or H (2019 US catalog pp.380-381)'


@dataclass(frozen=True)
class Bushing:
    code: str
    part_type: str
    size: str
    grease: str
    shape: str          # round, square or compact
    style: str          # single, double or opposite (double with the counterbores toward the body)
    design_name: str

    @property
    def spec(self):
        return (SINGLE if self.style == 'single' else DOUBLE)[self.size]

    @property
    def kind(self):
        return TYPES[self.part_type]

    @property
    def holes(self):
        if self.shape != 'compact':
            return 4
        return 4 if self.spec['compact_f'] else 2


def problem(typ, size):
    """Why the catalog does not offer the type in this size, or ''. The readers give the same words."""
    number = size.lstrip('0') or '0'
    row = TYPES[typ]
    if number not in row['sizes'].split('|'):
        return (f"{typ}{number}: {typ} is printed for dr {row['printed']} mm (2019 US catalog p.{row['citation']})")
    if number != size:
        return f'{typ}{size}: write the shaft size without a leading zero: {typ}{number}'
    return ''


def parse(code, **opts):
    if opts:
        raise ValueError('MISUMI flanged linear bushings have no order options')
    text = code.strip().upper()
    found = TYPE.fullmatch(text)
    if not found:
        raise ValueError(f'`{text}` is not a MISUMI flanged linear bushing ordering code')
    typ, rest = found.groups()
    if rest[:1] and rest[0] in ' -_/.':
        rest = rest[1:]
    parts = REST.fullmatch(rest)
    if not parts:
        raise ValueError(typ + rest + FORM)
    size, grease = parts.groups()
    if message := problem(typ, size):
        raise ValueError(message)
    row = TYPES[typ]
    shape, style = row['shape'], row['style']
    design = ('single_' if style == 'single' else 'double_') + shape
    if shape == 'compact':
        table = SINGLE if style == 'single' else DOUBLE
        design += '4' if table[size]['compact_f'] else '2'
    return Bushing(typ + size + (grease or ''), typ, size, grease or 'NONE', shape, style, design)
