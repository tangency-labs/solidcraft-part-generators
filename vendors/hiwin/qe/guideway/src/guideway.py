"""Independent interpretation of the printed p.108 ordering grammar."""
import csv
import re
from pathlib import Path
from dataclasses import dataclass

DATA = Path(__file__).resolve().parents[1]/'data'
with (DATA/'blocks.csv').open(newline='') as f:
    BLOCKS = {r['key']: r for r in csv.DictReader(f)}

with (DATA/'protection.csv').open(newline='') as f:
    PROTECTION = {r['key']: r for r in csv.DictReader(f)}

@dataclass(frozen=True)
class Guideway:
    code: str
    kind: str
    size: str
    block: str | None
    count: int
    length: int
    preload: str
    accuracy: str
    options: tuple
    rail_mounting: str | None
    material: str
    rails_per_axis: int

    @property
    def protection(self):
        return next((x for x in self.options if x in ('ZZ', 'DD', 'KK')), 'SS')

    @property
    def protection_spec(self):
        if self.block is None:
            return None
        return PROTECTION[f'QE{self.size}{self.block[-2]}:{self.protection}']

    @property
    def spec(self):
        return BLOCKS[self.block or 'QEH'+self.size+'CA']


def rail_layout(length, pitch, diameter):
    """Shared EG rail: p.56 Eq.2.2, positive equal E <= P/2."""
    from math import ceil
    count = ceil(length / pitch)
    end = (length - (count - 1) * pitch) / 2
    if end <= diameter / 2:
        raise ValueError('p.56 Eq.2.2: end mounting counterbore touches or breaks out of the rail end')
    return count, end


def rail_count(numeral):
    """p.108 note 1: matched rails on one axis, a Roman numeral from II; a single rail has no symbol. No maximum is printed."""
    if not numeral:
        return 1
    if numeral == 'I' or not re.fullmatch(r'X{0,3}(IX|IV|V?I{0,3})', numeral):
        raise ValueError('p.108 note 1: matched rails are counted with a Roman numeral of I, V and X from II; a single rail has no symbol')
    values = {'I': 1, 'V': 5, 'X': 10}
    return sum(-values[c] if values[c] < values.get(after, 0) else values[c]
               for c, after in zip(numeral, numeral[1:]+' '))


def check_fit(size, load, options, fitting, count, length):
    """Blocks are drawn centered in equal lengths of the rail; a grease fitting G (pp.116-118) must not reach the next block."""
    spec = PROTECTION[f'QE{size}{load}:'+next((x for x in options if x in ('ZZ', 'DD', 'KK')), 'SS')]
    if count == 1:
        fits = float(spec['L_max']) < length
    else:
        fits = float(spec['L'])+fitting <= length/count
    if not fits:
        raise ValueError('p.114: the ordered blocks with their grease fittings do not fit on this rail '
                         '(each block is centered in an equal length of the rail)')


def parse(code, **opts):
    code = code.strip().upper().replace(' ', '')
    if code.startswith('EGR'):
        raise ValueError('p.108: an EGR rail is made by hiwin.eg.guideway')
    fields = code.split('+')
    core, options = fields[0], tuple(fields[1:])
    if len(set(options)) != len(options) or any(x not in ('ZZ','DD','KK','RC') for x in options):
        raise ValueError('p.108: options must be distinct ZZ, DD, KK or RC')
    if sum(x in options for x in ('ZZ','DD','KK')) > 1:
        raise ValueError('p.113: choose one dust protection option')
    axes = None
    prefix = re.match(r'QE([HW])(15|20|25|30|35)([SC])([AB])(E?)', core)
    if not prefix:
        raise ValueError('p.108: expected QE block, size 15, 20, 25, 30 or 35')
    typ,size,load,mounting,special = prefix.groups()
    block = f'QE{typ}{size}{load}{mounting}'
    if block not in BLOCKS:
        raise ValueError('pp.116–118: square blocks have top mounting A only')
    tail = core[prefix.end():]
    assembly = re.fullmatch(r'([1-9][0-9]*)(R|U|T)([0-9]+)(E?)(Z0|ZA|ZB)(SP|UP|C|H|P)(M?)([IVX]+)?', tail)
    if assembly:
        count,mounting,length,rs,preload,accuracy,material,axes = assembly.groups()
        special += rs
        count = int(count)
        kind = 'assembly'
    else:
        single = re.fullmatch(r'(Z0|ZA)(C|H|P)(M?)',tail)
        if not single:
            raise ValueError('p.108: block requires Z0/ZA and C/H/P; assembly requires count, rail and length')
        preload,accuracy,material = single.groups()
        kind,count,length = 'block',1,0
    rails = rail_count(axes)
    if kind == 'block' and 'RC' in options:
        raise ValueError('p.108: RC requires a rail')
    if kind == 'assembly' and count > 4:
        raise ValueError('p.108: more than four blocks per rail are not modeled')
    if special:
        raise ValueError('p.108: special E geometry requires a customer drawing')
    if material and size != '15':
        raise ValueError('p.108 note 4: stainless steel is available for QE15 only')
    length = int(length)
    if kind != 'block':
        if not 100 <= length <= 4000:
            raise ValueError('p.109: rail length must be 100–4000 mm')
        if material and length > 2000:
            raise ValueError('p.56 note 4: a stainless steel size 15 rail is at most 2000 mm long')
        if mounting == 'U':
            raise ValueError('pp.108-118: U mounting is offered, but no U counterbore diameter, depth or through-hole diameter is printed (shared EG rail: p.53 Table 2-2-15; pp.56-59)')
        row = BLOCKS[block]
        rail_layout(length, float(row['P']), float(row['D']))
        if mounting == 'T':
            raise ValueError('p.109: bottom mounting rail is offered but no dimension table is supplied in this chapter')
        check_fit(size, load, options, float(row['G']), count, length)
    return Guideway(code,kind,size,block,count,length,preload,accuracy,options,
                    mounting if kind != 'block' else None,
                    'stainless steel' if material else 'carbon steel',
                    rails)
