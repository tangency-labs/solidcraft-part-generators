"""HIWIN CG ordering codes (printed p.133) and the catalog rows they select. Independent of the design tables.

The words of every refusal are the ones parametric/*/generator.rhai gives.
"""
import csv
import re
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'


def _load(name, key):
    with (DATA / (name + '.csv')).open(newline='') as stream:
        return {row[key]: row for row in csv.DictReader(stream)}


BLOCKS = _load('blocks', 'model')
RAILS = _load('rails', 'size')
LENGTHS = _load('lengths', 'model')
RAIL_LENGTHS = _load('rail-lengths', 'size')
SHAPES = _load('shape', 'family')
CENTER = _load('center-holes', 'family')
SIZES = ('15', '20', '25', '30', '35', '45')
FAMILIES = ('CGH', 'CGL', 'CGW', 'CGR')


@dataclass(frozen=True)
class Part:
    """An accepted code and the fields that select its catalog rows."""
    code: str
    kind: str                   # rail, block or assembly
    size: str
    model: str = ''
    preload: str = ''
    accuracy: str = ''
    seals: bool = False         # +DD, the high dustproof end seals
    cover: bool = False         # +CS, the cover strip
    mounting: str = 'R'         # R from the top, T from the bottom
    length: int = 0
    count: int = 1

    @property
    def family(self):
        return self.model[:3]

    @property
    def spec(self):
        return BLOCKS[self.model] if self.model else RAILS[self.size]


def block_length(part):
    """Overall block length for the protection ordered (table 2-8-18, p.141)."""
    row = LENGTHS['CG' + part.size + part.model[-2]]
    return float(row['L' if not part.seals else 'L_DD_CS' if part.cover else 'L_DD'])


def hole_count(part):
    spec = RAILS[part.size]
    return round((part.length - 2*float(spec['E'])) / float(spec['P'])) + 1


def _rail_length(code, size, number, before, after):
    spec, limit = RAILS[size], int(RAIL_LENGTHS[size]['max_length'])
    pitch, end = float(spec['P']), float(spec['E'])
    length = int(number)
    steps = (length - 2*end) / pitch
    if 2*end + pitch <= length <= limit and abs(steps - round(steps)) < 1e-9:
        return length
    most = int((limit - 2*end) / pitch)
    near = min(max(int(steps + .5) if steps > 0 else 0, 1), most)
    # a fractional length (size 45, odd number of pitches) cannot be written in a code
    while (2*end + near*pitch) % 1 > 1e-9:
        near += 1 if near < most else -1
    raise ValueError(f'p.144: a CGR{size} rail is 2 x {spec["E"]} + (n - 1) x {spec["P"]} mm long with two or more holes, up to '
                     f'{limit} mm; {length} is not. Write {before}{int(2*end + near*pitch)}{after}')


def parse(code, **opts):
    if opts:
        raise ValueError('HIWIN CG codes have no order options')
    code = code.strip().upper()
    prefix = code[:3]
    if prefix not in FAMILIES:
        raise ValueError('p.133: a CG code starts with CGH, CGL, CGW or CGR, then the size')
    size = re.match(r'[0-9]*', code[3:])[0]
    if size not in SIZES:
        raise ValueError('p.133: size must be 15, 20, 25, 30, 35 or 45')
    tail = code[3 + len(size):]
    if prefix == 'CGR':
        return _rail(code, size, tail)
    return _block(code, prefix, size, tail)


def _suffix(tail):
    """+DD and +CS, in that order; anything else is refused with the reason."""
    if '+RC' in tail:
        raise ValueError('p.133: the reinforced cap RC has no printed dimensions; it is not modeled')
    if '+ZZ' in tail or '+KK' in tail:
        raise ValueError('p.133: the CG dust protection codes are none (standard) and DD; ZZ and KK are not offered')
    if tail not in ('', '+DD', '+CS', '+DD+CS'):
        raise ValueError('p.133: a code ends after the accuracy (and rail count), with +DD, +CS or +DD+CS')
    return '+DD' in tail, '+CS' in tail


def _rail(code, size, tail):
    found = re.match(r'([RT])([1-9][0-9]*)(E?)', tail)
    if not found or len(found[2]) > 5:
        raise ValueError('p.133: after the size comes R (mounting from the top) or T (from the bottom) and the rail length in mm')
    mounting, number, special = found.groups()
    tail = tail[found.end():]
    if special:
        raise ValueError('p.133: an E special rail has no standard dimensions; it is not modeled')
    accuracy = tail[:1]
    if accuracy not in ('C', 'H', 'P'):
        raise ValueError('p.133: rail accuracy must be C, H or P')
    seals, cover = _suffix(tail[1:])
    if seals:
        raise ValueError('p.133: DD is a block seal; a rail code takes +CS only')
    if cover and mounting == 'T':
        raise ValueError(f'p.149: a CGR{size}T rail has no holes in its top face; a cover strip on it is not modeled. Write {code[:-3]}')
    start = code.index(mounting, 5) + 1
    length = _rail_length(code, size, number, code[:start], code[start + len(number):])
    return Part(code, 'rail', size, accuracy=accuracy, cover=cover, mounting=mounting, length=length)


def _models(family, size):
    return ', '.join(m for m, row in BLOCKS.items() if m.startswith(family) and row['size'] == size)


def _block(code, family, size, tail):
    load = tail[:2]
    if load not in ('CA', 'HA', 'CC', 'HC'):
        raise ValueError('p.133: after the size come the load C or H and the mounting A or C')
    model = family + size + load
    if model not in BLOCKS:
        listed = _models(family, size)
        raise ValueError(f'pp.145-148: {model} is not tabulated; ' +
                         (f'the catalog lists {listed}' if listed else f'the catalog lists no {family} block of size {size}'))
    tail = tail[2:]
    if tail.startswith('E'):
        raise ValueError('p.133: an E special block has no standard dimensions; it is not modeled')
    kind, count, mounting, number = 'block', 1, 'R', ''
    found = re.match(r'([0-9]+)([RT])([1-9][0-9]*)(E?)', tail)
    if found and len(found[3]) <= 5:
        kind, mounting, number = 'assembly', found[2], found[3]
        if found[1] not in ('1', '2', '3', '4'):
            raise ValueError('p.133: assemblies are modeled with 1 to 4 blocks per rail')
        count = int(found[1])
        if found[4]:
            raise ValueError('p.133: an E special rail has no standard dimensions; it is not modeled')
        tail = tail[found.end():]
    elif tail[:1].isdigit() or tail[:1] in ('R', 'T'):
        raise ValueError('p.133: a rail with blocks is the number of blocks, then R or T and the rail length')
    preload = tail[:2]
    if preload not in ('Z0', 'ZA', 'ZB'):
        raise ValueError('p.133: preload must be Z0, ZA or ZB (ZB on matched sets only)')
    tail = tail[2:]
    accuracy = tail[:2] if tail[:2] in ('SP', 'UP') else tail[:1]
    if accuracy not in ('SP', 'UP', 'C', 'H', 'P'):
        raise ValueError('p.133: accuracy must be C, H or P (SP and UP on matched sets only)')
    tail = tail[len(accuracy):]
    if kind == 'block':
        if preload == 'ZB':
            raise ValueError('p.133: ZB preload is for matched sets only; a block on its own is Z0 or ZA')
        if accuracy in ('SP', 'UP'):
            raise ValueError('p.133: SP and UP accuracy are for matched sets only; a block on its own is C, H or P')
    else:
        roman = re.match(r'[IVXLCDM]*', tail)[0]
        if roman == 'I':
            raise ValueError('p.133: a single rail has no numeral, as in the other HIWIN series: leave out the I')
        if not re.fullmatch(r'X{0,3}(?:IX|IV|V?I{0,3})', roman):
            raise ValueError('p.133: matched rails are counted with a Roman numeral of I, V and X, from II')
        tail = tail[len(roman):]
    seals, cover = _suffix(tail)
    if kind == 'block' and cover and not seals:
        raise ValueError(f'p.140: the cover strip goes with the high dustproof seals on a block. Write {code[:-3]}+DD+CS')
    if kind == 'assembly' and cover and mounting == 'T':
        raise ValueError(f'p.149: a CGR{size}T rail has no holes in its top face; a cover strip on it is not modeled. Write {code[:-3]}')
    length = 0
    if kind == 'assembly':
        start = code.index(found[0]) + len(found[1]) + 1
        length = _rail_length(code, size, number, code[:start], code[start + len(number):])
    part = Part(code, kind, size, model, preload, accuracy, seals, cover, mounting, length, count)
    if kind == 'assembly':
        need = count*block_length(part) + (count - 1)*(float(BLOCKS[model]['G']) + 5)
        if need > length:
            raise ValueError(f'p.141: {count} blocks of {block_length(part):g} mm with a G + 5 mm running gap need '
                             f'{need:.1f} mm; the rail is {length} mm')
    return part
