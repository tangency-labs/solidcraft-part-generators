"""Independent US catalog reader. Dimensions are read from data, never design tables."""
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
FLATS = {r['key']: r for r in read('flats.csv')}
STOCK = {r['key']: r for r in read('stock.csv')}
TYPES = {r['key']: r for r in read('types.csv')}
DEPTHS = {r['key']: r for r in read('set-flats.csv')}
REFUSALS = {r['key']: r for r in read('refusals.csv')}
@dataclass(frozen=True)
class Shaft:
    code: str
    part_type: str
    size: str
    length: float
    precision: bool
    flat_at: float | None = None
    flat_length: float | None = None
    flat_start: float | None = None
    flat_end: float | None = None
    @property
    def spec(self):
        return spec_for(self.part_type, self.size)

def spec_for(typ, size):
    if size not in SIZES:
        raise ValueError('diameter not listed on US p.202')
    spec = dict(SIZES[size])
    if typ in ('RSFJ', 'ZSFJ'):
        stock = STOCK.get(typ + size)
        if stock is None:
            raise ValueError('diameter not listed for ' + typ + ' on US p.202')
        spec.update(stock)
    return spec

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
        if typ in {'PSFG','PSSFG','SFJT','SSFJT','PSFJT','PSSFJT','SFJC','SSFJC','PSFJC','PSSFJC','SFJW','SSFJW','PSFJW','PSSFJW','SFJZ','SSFJZ','PSFJZ','PSSFJZ','SFPG','SSFPG','PSFPG','PSSFPG','SFPH','SSFPH','PSFPH','PSSFPH','PFPGH'}:
            raise ValueError('valid type, not modelled')
        raise ValueError('type not listed in the modelled US tables')
    spec = spec_for(typ, size)
    if typ == 'ZSFJ' and alt is not None:
        raise ValueError('ZSFJ stocked fixed dimensions only (US p.202); alterations not modelled')
    options = [] if alt is None else alt.split('-')
    if any(v.startswith('WSC') for v in options):
        raise ValueError('CONFLICT: US p.203 prints WSC+W+l1+2<L but the drawing locates two l1 cuts using WSC and X; WSC not modelled pending source clarification')
    precision = 'LKC' in options
    sc = [v for v in options if re.fullmatch(r'SC[0-9]+', v)]
    fc = [v for v in options if re.fullmatch(r'FC[0-9]+', v)]
    wfc = [v for v in options if re.fullmatch(r'WFC[0-9]+', v)]
    ends = [v for v in options if re.fullmatch(r'E[0-9]+', v)]
    starts = [v for v in options if re.fullmatch(r'A[0-9]+', v)]
    if wfc or ends:
        if len(wfc) != 1 or len(ends) != 1 or len(starts) != 1 or fc or sc:
            raise ValueError('WFC requires one length, A and E; FC/SC combination not modelled (US p.203)')
    if fc or (starts and not wfc):
        if len(fc) != 1 or len(starts) != 1 or sc:
            raise ValueError('FC requires one FC length and one A position; SC combination not modelled (US p.203)')
    if len(options) != len(set(options)) or len(sc) > 1:
        raise ValueError('duplicate alteration')
    if any(v != 'LKC' and v not in sc + fc + starts + wfc + ends for v in options):
        raise ValueError('alteration not modelled; only LKC, SC, FC-A and WFC-A-E are supported (US p.203)')
    try:
        value = Decimal(length)
    except InvalidOperation as exc:
        raise ValueError('length must be decimal millimetres') from exc
    increment = Decimal('.1') if precision else Decimal(1)
    if value % increment:
        raise ValueError('L requires 1 mm increments, or 0.1 mm with LKC (US pp.202–203)')
    if not Decimal(spec['l_min']) <= value <= Decimal(spec['l_max']):
        raise ValueError('L outside diameter-specific US p.202 range')
    if typ == 'ZSFJ' and value not in {Decimal(v) for v in spec['fixed_lengths'].split('|')}:
        raise ValueError('ZSFJ requires a stocked fixed length (US p.202)')
    flat_at = None
    if sc:
        if size not in FLATS:
            raise ValueError('SC requires D>=6 (US p.203)')
        flat_at = int(sc[0][2:])
        if flat_at + int(FLATS[size]['flat_length']) > value:
            raise ValueError('SC + l1 must be <= L (US p.203)')
    cut_length = start = None
    if fc or wfc:
        cut_length, start = int(wfc[0][3:] if wfc else fc[0][2:]), int(starts[0][1:])
        diameter = int(size)
        if cut_length <= 0 or cut_length > 3*diameter:
            raise ValueError('FC must be positive and <= 3xD (US p.203)')
        if 2*cut_length > 3*diameter and (4 if wfc else 2)*cut_length > value:
            raise ValueError('when 1.5xD < WFC, 2WFC must be <= L/2 (US p.203)' if wfc else
                             'when 1.5xD < FC, FC must be <= L/2 (US p.203)')
        if start == 1 or start + cut_length > value:
            raise ValueError('A must be 0 or >=2, and A+FC <= L (US p.203)')
    end = int(ends[0][1:]) if wfc else None
    if end is not None:
        if end == 1 or start + 2*cut_length + end + 2 >= value:
            raise ValueError('A and E must be 0 or >=2; machined areas require >2 mm separation (US p.203)')
    return Shaft(code, typ, size, float(value), precision, flat_at, cut_length, start, end)
