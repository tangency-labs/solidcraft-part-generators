"""HIWIN QR ordering codes (printed p.189) and the catalog rows they select. Independent of the design tables.

The words of every refusal are the ones parametric/*/generator.rhai gives.
"""
import csv
import dataclasses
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
END_CAP = {name: float(row['value']) for name, row in _load('end-cap', 'name').items()}
SIZES = ('20', '25', '30', '35', '45')
FAMILIES = ('QRH', 'QRL', 'QRW')


@dataclass(frozen=True)
class Part:
    """An accepted code and the fields that select its catalog rows."""
    code: str
    kind: str                   # block or assembly
    size: str
    model: str
    preload: str = ''
    accuracy: str = ''
    dust: str = ''              # '' (standard), ZZ, DD or KK
    mounting: str = 'R'         # rail: R from the top, T from the bottom
    length: int = 0
    count: int = 1

    @property
    def family(self):
        return self.model[:3]

    @property
    def spec(self):
        return BLOCKS[self.model]


def block_length(part):
    """Overall block length for the protection ordered (table 2-11-18, p.195; standard: the L of pp.199-201)."""
    row = LENGTHS['QR' + part.size + part.model[-2]]
    return float(row['L_' + part.dust if part.dust else 'L'])


def hole_count(part):
    spec = RAILS[part.size]
    return round((part.length - 2*float(spec['E'])) / float(spec['P'])) + 1


def _rail_length(code, size, number, before, after, need):
    spec, limit = RAILS[size], int(RAIL_LENGTHS[size]['max_length'])
    pitch, end = float(spec['P']), float(spec['E'])
    length = int(number)
    steps = (length - 2*end) / pitch
    shortest = int(RAIL_LENGTHS[size]['min_length'])
    least = 1
    while 2*end + least*pitch < shortest or (2*end + least*pitch) % 1 > 1e-9:
        least += 1
    if 2*end + least*pitch <= length <= limit and abs(steps - round(steps)) < 1e-9:
        return length
    most = int((limit - 2*end) / pitch)
    while 2*end + least*pitch < need or (2*end + least*pitch) % 1 > 1e-9:    # a suggestion must hold the blocks
        least += 1
    near = min(max(int(steps + .5) if steps > 0 else 0, least), most)
    # a fractional length (size 45, odd number of pitches) cannot be written in a code
    while (2*end + near*pitch) % 1 > 1e-9:
        near += 1 if near < most else -1
    raise ValueError(f'p.165: an RGR{size} rail is 2 x {spec["E"]} + (n - 1) x {spec["P"]} mm long with two or more holes, {shortest} to '
                     f'{limit} mm; {length} is not. Write {before}{int(2*end + near*pitch)}{after}')


def _shortest(size, need):
    """The shortest standard rail that holds `need` mm of blocks."""
    pitch, end = float(RAILS[size]['P']), float(RAILS[size]['E'])
    count = 1
    while 2*end + count*pitch < max(need, float(RAIL_LENGTHS[size]['min_length'])) or (2*end + count*pitch) % 1 > 1e-9:
        count += 1
    return int(2*end + count*pitch)


def parse(code, **opts):
    if opts:
        raise ValueError('HIWIN QR codes have no order options')
    code = code.strip().upper()
    prefix = code[:3]
    if prefix in ('RGR', 'QRR'):
        raise ValueError('p.189: QR blocks run on the RG rails; a rail on its own is ordered as RGR (hiwin.rg.guideway)')
    if prefix not in FAMILIES:
        raise ValueError('p.189: a QR code starts with QRH, QRL or QRW, then the size')
    size = re.match(r'[0-9]*', code[3:])[0]
    if size not in SIZES:
        raise ValueError('p.189: size must be 20, 25, 30, 35 or 45')
    return _block(code, prefix, size, code[3 + len(size):])


def _suffix(tail):
    """The dust protection code; E2 and RC are refused with the reason."""
    if '+RC' in tail or '/RC' in tail:
        raise ValueError('p.189: the reinforced cap RC has no printed dimensions; it is not modeled')
    if '+E2' in tail or '/E2' in tail:
        raise ValueError('p.189: the E2 self-lubricant module changes the block and is not modeled')
    if tail not in ('', '+ZZ', '+DD', '+KK'):
        raise ValueError('p.189: a code ends after the accuracy (and rail count), or with +ZZ, +DD or +KK')
    return tail[1:]


def _models(family, size):
    return ', '.join(m for m, row in BLOCKS.items() if m.startswith(family) and row['size'] == size)


def _block(code, family, size, tail):
    load = tail[:2]
    if load not in ('CA', 'HA', 'CC', 'HC'):
        raise ValueError('p.189: after the size come the load C or H and the mounting A or C')
    model = family + size + load
    if model not in BLOCKS:
        listed = _models(family, size)
        raise ValueError(f'pp.199-201: {model} is not tabulated; ' +
                         (f'the catalog lists {listed}' if listed else f'the catalog lists no {family} block of size {size}'))
    tail = tail[2:]
    if tail.startswith('E'):
        raise ValueError('p.189: an E special block has no standard dimensions; it is not modeled')
    kind, count, mounting, number = 'block', 1, 'R', ''
    found = re.match(r'([0-9]+)([RT])([1-9][0-9]*)(E?)', tail)
    if found and len(found[3]) <= 5:
        kind, mounting, number = 'assembly', found[2], found[3]
        if found[1] not in ('1', '2', '3', '4'):
            raise ValueError('p.189: assemblies are modeled with 1 to 4 blocks per rail')
        count = int(found[1])
        if found[4]:
            raise ValueError('p.189: an E special rail has no standard dimensions; it is not modeled')
        tail = tail[found.end():]
    elif tail[:1].isdigit() or tail[:1] in ('R', 'T'):
        raise ValueError('p.189: a rail with blocks is the number of blocks, then R or T and the rail length')
    preload = tail[:2]
    if preload not in ('Z0', 'ZA', 'ZB'):
        raise ValueError('p.189: preload must be Z0, ZA or ZB (ZB on matched sets only)')
    tail = tail[2:]
    accuracy = tail[:2] if tail[:2] in ('SP', 'UP') else tail[:1]
    if accuracy not in ('SP', 'UP', 'H', 'P'):
        raise ValueError('p.189: accuracy must be H or P (SP and UP on matched sets only)')
    tail = tail[len(accuracy):]
    if kind == 'block':
        if preload == 'ZB':
            raise ValueError('p.189: ZB preload is for matched sets only; a block on its own is Z0 or ZA')
        if accuracy in ('SP', 'UP'):
            raise ValueError('p.189: SP and UP accuracy are for matched sets only; a block on its own is H or P')
    else:
        roman = re.match(r'[IVXLCDM]*', tail)[0]
        if roman == 'I':
            raise ValueError('p.189: a single rail has no numeral, as in the other HIWIN series: leave out the I')
        if not re.fullmatch(r'X{0,3}(?:IX|IV|V?I{0,3})', roman):
            raise ValueError('p.189: matched rails are counted with a Roman numeral of I, V and X, from II')
        tail = tail[len(roman):]
    dust = _suffix(tail)
    if kind == 'block':
        return Part(code, kind, size, model, preload, accuracy, dust, mounting, 0, count)
    part = Part(code, kind, size, model, preload, accuracy, dust, mounting, 0, count)
    need = count*block_length(part) + (count - 1)*(float(BLOCKS[model]['G']) + 5)
    start = code.index(found[0]) + len(found[1]) + 1
    before, after = code[:start], code[start + len(number):]
    part = dataclasses.replace(part, length=_rail_length(code, size, number, before, after, need))
    if need > part.length:
        fit = _shortest(size, need)
        raise ValueError(f'p.195: {count} blocks of {block_length(part):g} mm with a G + 5 mm running gap need '
                         f'{need:.1f} mm; the rail is {part.length} mm. Write {before}{fit}{after}')
    return part
