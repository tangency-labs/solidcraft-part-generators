"""Independent US catalogue reader. Dimensions are read from data, never design tables."""
from dataclasses import dataclass
from pathlib import Path
from decimal import Decimal, InvalidOperation
import csv
import re
DATA = Path(__file__).resolve().parent.parent / 'data'
def read(name):
    with (DATA / name).open(newline='') as stream:
        return list(csv.DictReader(stream))
SIZES = {r['key']: r for r in read('sizes.csv')}
TYPES = {r['key']: r for r in read('types.csv')}
REFUSALS = {r['key']: r for r in read('refusals.csv')}
@dataclass(frozen=True)
class Shaft:
    code: str
    part_type: str
    size: str
    length: float
    precision: bool
    @property
    def spec(self):
        return SIZES[self.size]

def parse(code, **opts):
    code = code.strip().upper()
    if code.startswith(('E-', 'C-')):
        row = REFUSALS.get(code, {})
        message = 'not sold on MISUMI US (2019 US catalogue)'
        if row.get('standard', 'NONE') != 'NONE':
            message += '; US standard code: ' + row['standard']
        raise ValueError(message)
    match = re.fullmatch(r'([A-Z]+)([0-9]+)-([0-9]+(?:\.[0-9]+)?)(?:-(.*))?', code)
    if not match:
        raise ValueError('expected TYPEdiameter-length[-LKC]')
    typ, size, length, alt = match.groups()
    if typ not in TYPES:
        if typ in {'RSFJ','ZSFJ','PSFG','PSSFG','SFJT','SSFJT','PSFJT','PSSFJT','SFJC','SSFJC','PSFJC','PSSFJC','SFJW','SSFJW','PSFJW','PSSFJW','SFJZ','SSFJZ','PSFJZ','PSSFJZ','SFPG','SSFPG','PSFPG','PSSFPG','SFPH','SSFPH','PSFPH','PSSFPH','PFPGH'}:
            raise ValueError('valid type, not modelled')
        raise ValueError('type not listed in the modelled US tables')
    if size not in SIZES:
        raise ValueError('diameter not listed on US p.202')
    if alt not in (None, 'LKC'):
        raise ValueError('alteration not modelled; only LKC is supported (US p.203)')
    try:
        value = Decimal(length)
    except InvalidOperation as exc:
        raise ValueError('length must be decimal millimetres') from exc
    increment = Decimal('.1') if alt else Decimal(1)
    if value % increment:
        raise ValueError('L requires 1 mm increments, or 0.1 mm with LKC (US pp.202–203)')
    spec = SIZES[size]
    if not Decimal(spec['l_min']) <= value <= Decimal(spec['l_max']):
        raise ValueError('L outside diameter-specific US p.202 range')
    return Shaft(code, typ, size, float(value), bool(alt))
