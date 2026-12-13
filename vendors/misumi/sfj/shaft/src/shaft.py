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
UNMODELLED = {r['key']: r for r in read('unmodelled.csv')}
REFUSALS = {r['key']: r for r in read('refusals.csv')}
TAP = {r['key']: r for r in read('tap.csv')}
THREADS = {r['key']: r for r in read('threads.csv')}
STEP = {r['key']: r for r in read('step.csv')}
STEP_TYPES = {r['key']: r for r in read('step-types.csv')}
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
    family: str = ''
    threads: tuple = ()
    step_p: int = 0
    step_f: int = 0
    step_t: int = 0
    base: str = ''
    @property
    def total(self):
        """Printed overall length (Y)."""
        return self.length + self.step_f + self.step_t
    @property
    def base_type(self):
        return self.base or (self.part_type[:-1] if self.family else self.part_type)
    @property
    def wrench(self):
        return self.flat_at is not None
    def pilot(self, thread):
        """(bore diameter, bore depth, thread depth) of one tapped end."""
        m = float(thread)
        return float(THREADS[thread]['pilot']), min(2.5 * m, self.total), 2 * m
    @property
    def spec(self):
        return spec_for(self.base_type, self.size)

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

def split_tapped(typ):
    """('SFJ', 'T') for a modelled tapped type, else None."""
    if len(typ) > 1 and typ[-1] in 'TCWZ' and typ[:-1] in TYPES and typ[:-1] != 'ZSFJ':
        return typ[:-1], typ[-1]
    return None

def parse_tapped(code, typ, base, family, size, length, rest):
    row = TAP.get(family + size)
    if row is None:
        raise ValueError('diameter not listed for this tapped type (US pp.204-211)')
    both, flat = family in 'WZ', family in 'CZ'
    parts = [] if rest is None else rest.split('-')
    if not parts or not re.fullmatch(r'M[0-9.]+', parts[0]):
        raise ValueError('tapped types need a thread after L, for example -M4 (US pp.204-211)')
    threads = [parts.pop(0)[1:]]
    second = bool(parts) and re.fullmatch(r'N[0-9.]+', parts[0]) is not None
    if second:
        threads.append(parts.pop(0)[1:])
    if both and not second:
        raise ValueError('both ends tapped types require M and N (US pp.208-211)')
    if second and not both:
        raise ValueError('one end tapped types take M only (US pp.204-207)')
    for thread in threads:
        if thread not in row['m_options'].split('|'):
            raise ValueError(f'M{thread} is not in the thread selection for {family}{size} (US pp.204-211)')
        if TYPES[base]['tolerance'] == 'h5' and row['m_g6_only'] == thread:
            raise ValueError(f'M{thread} applies to g6 diameter tolerance only (US p.204 note)')
    precision, sc = False, None
    for option in parts:
        if option == 'LKC':
            if precision:
                raise ValueError('duplicate LKC')
            precision = True
        elif flat and re.fullmatch(r'SC[0-9]+', option):
            if sc is not None:
                raise ValueError('duplicate SC')
            sc = int(option[2:])
        elif option.startswith('WSC'):
            raise ValueError('CONFLICT: US p.203 prints WSC+W+l1+2<L but the drawing locates two l1 cuts using WSC and X; WSC not modelled pending source clarification')
        else:
            raise ValueError('alteration not modelled for tapped shafts; only LKC, and SC on wrench flat types (US pp.204-211)')
    if flat and sc is None:
        raise ValueError('wrench flat types require SC (US pp.206, 210)')
    value = Decimal(length)
    if value % (Decimal('.1') if precision else Decimal(1)):
        raise ValueError('L requires 1 mm increments, or 0.1 mm with LKC (US pp.204-211)')
    minimum = Decimal(row['l_min_g6'] if TYPES[base]['tolerance'] == 'g6' else row['l_min'])
    maximum = Decimal(row['l_max'])
    if base == 'RSFJ':
        if int(size) > 30:
            raise ValueError('RSFJ tapped types require D <= 30 (US pp.204-211)')
        maximum = min(maximum, Decimal(500))
    if not minimum <= value <= maximum:
        raise ValueError('L outside diameter-specific US tapped shaft range (pp.204-211)')
    total = sum(Decimal(t) for t in threads)
    if 2 * total > value:
        raise ValueError('L requires M x 2 + N x 2 <= L (US pp.204-211)')
    if both and Decimal('2.5') * total >= value:
        raise ValueError('tap pilot holes from both ends meet (US pp.208, 210); the through bore is not modelled')
    if flat and sc + int(FLATS[size]['flat_length']) > value:
        raise ValueError('SC + l1 must be <= L (US pp.206, 210)')
    return Shaft(code, typ, size, float(value), precision, flat_at=sc, family=family, threads=tuple(threads))

def parse_stepped(code, typ, size, rest):
    entry = STEP_TYPES[typ]
    base, family = entry['base'], entry['family']
    src = 'US pp.248, 252'
    match = re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)-F([0-9]+)-P([0-9]+)-M([0-9.]+)(?:-T([0-9]+))?-SC([0-9]+)(?:-(.*))?', rest)
    if not match:
        raise ValueError(f'stepped types are ordered L-F-P-M{"-T" if family == "PH" else ""}-SC[-LKC] ({src}); F, P, T and SC in 1 mm increments')
    length, f, p, thread, t, sc, alt = match.groups()
    row = STEP.get(family + size)
    if row is None:
        raise ValueError(f'diameter not listed for stepped shafts ({src})')
    both = family == 'PH'
    if both and t is None:
        raise ValueError('both ends stepped types require T (US p.252)')
    if not both and t is not None:
        raise ValueError('one end stepped types have no T (US p.248)')
    options = [] if alt is None else alt.split('-')
    if options.count('LKC') > 1:
        raise ValueError('duplicate LKC')
    if any(v != 'LKC' for v in options):
        raise ValueError('alteration not modelled for stepped shafts; only LKC (US pp.249, 253)')
    precision = bool(options)
    g6 = TYPES[base]['tolerance'] == 'g6'
    d, p, f, sc, t = int(size), int(p), int(f), int(sc), int(t or 0)
    if not int(row['p_min_g6' if g6 else 'p_min']) <= p <= int(row['p_max']):
        raise ValueError(f'P outside the diameter-specific range ({src})')
    if thread not in row['m_options'].split('|'):
        raise ValueError(f'M{thread} is not in the thread selection for this diameter ({src})')
    if float(thread) + 3 > p:
        raise ValueError(f'P requires M + 3 <= P ({src})')
    factor = int(row['f_factor_g6' if g6 else 'f_factor_h5'])
    if not 2 <= f <= factor * p:
        raise ValueError(f'F requires 2 <= F <= P x {factor} ({src})')
    if both and not 2 <= t <= factor * p:
        raise ValueError(f'T requires 2 <= T <= P x {factor} (US p.252)')
    value = Decimal(length)
    if value % (Decimal('.1') if precision else Decimal(1)):
        raise ValueError(f'L requires 1 mm increments, or 0.1 mm with LKC ({src})')
    if precision and d - p <= 2:
        raise ValueError('LKC is not applicable when D - P <= 2 (US pp.249, 253)')
    maximum = Decimal(row['l_max'])
    if base == 'RSFJ':
        if d > 30:
            raise ValueError(f'RSFPG and RSFPH require D <= 30 ({src})')
        maximum = min(maximum, Decimal(500))
    if not Decimal(row['l_min']) <= value <= maximum:
        raise ValueError('L outside diameter-specific US stepped shaft range (pp.248, 252)')
    total = value + f + t
    if total > Decimal(row['y_max']):
        raise ValueError(f'total length Y exceeds the printed maximum ({src})')
    threads = (thread, thread) if both else (thread,)
    ends = sum(Decimal(v) for v in threads)
    if 2 * ends > total:
        raise ValueError(f'total length Y requires M x 2 per tapped end ({src})')
    if both and Decimal('2.5') * ends >= total:
        raise ValueError('tap pilot holes from both ends meet (US p.252); the through bore is not modelled')
    if sc + int(FLATS[size]['flat_length']) > value:
        raise ValueError(f'SC + l1 must be <= L ({src})')
    return Shaft(code, typ, size, float(value), precision, flat_at=sc, family=family, threads=threads,
                 step_p=p, step_f=f, step_t=t, base=base)

def parse(code, **opts):
    code = code.strip().upper()
    if code.startswith(('E-', 'C-')):
        row = REFUSALS.get(code, {})
        message = 'not sold on MISUMI US (2019 US catalog)'
        if row.get('standard', 'NONE') != 'NONE':
            message += '; US standard code: ' + row['standard']
        raise ValueError(message)
    match = re.fullmatch(r'([A-Z]+)([0-9]+)-([0-9]+(?:\.[0-9]+)?)(?:-(.*))?', code)
    if not match:
        raise ValueError('expected TYPEdiameter-length[-LKC]')
    typ, size, length, alt = match.groups()
    if typ in STEP_TYPES:
        return parse_stepped(code, typ, size, length + ('' if alt is None else '-' + alt))
    tapped = split_tapped(typ)
    if tapped:
        return parse_tapped(code, typ, *tapped, size, length, alt)
    if typ not in TYPES:
        if typ in UNMODELLED:
            raise ValueError('valid type, not modelled')
        raise ValueError('type not listed in the modelled US tables')
    spec = spec_for(typ, size)
    if alt is not None and re.match(r'M[0-9]', alt):
        raise ValueError('a thread applies to the tapped types only (T, C, W, Z; US pp.204-211)')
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
