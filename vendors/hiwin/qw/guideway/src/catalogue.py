"""Independent QW catalogue reader; no design-table or geometry imports."""
from dataclasses import dataclass
from pathlib import Path
import csv
import re

DATA = Path(__file__).resolve().parent.parent / 'data'


def read(name):
    with (DATA / name).open(newline='') as stream:
        return list(csv.DictReader(stream))


RAILS = {r['size']: r for r in read('rails.csv')}
DIMENSIONS = read('dimensions.csv')
BLOCK_PATTERNS = {r['model']: r for r in read('block-patterns.csv')}
PROTECTION = {(r['size'], r['option']): r for r in read('protection.csv')}
MOUNTING = {r['size']: r for r in read('mounting.csv')}


@dataclass(frozen=True)
class Part:
    code: str
    kind: str
    size: str
    model: str = ''
    length: int = 0
    count: int = 0
    preload: str = ''
    accuracy: str = 'C'
    mounting: str = 'R'
    special_block: bool = False
    special_rail: bool = False
    axis_rails: str = ''
    options: tuple = ()

    @property
    def spec(self):
        return {r['label']: r['value'] for r in DIMENSIONS if r['model'] == self.model}

    @property
    def protection(self):
        """Printed nominal and maximum lengths, not a guessed seal extension."""
        if self.kind == 'rail':
            raise ValueError('p.126 protection lengths apply to blocks only')
        option = next((o for o in self.options if o in ('ZZ', 'DD', 'KK')), 'SS')
        return PROTECTION[self.size, option]

    def rail_holes(self):
        """Equal end distances, Eq.2.3; non-standard E cannot exceed P/2."""
        if not self.length:
            raise ValueError('block has no rail length')
        pitch = int(RAILS[self.size]['pitch'])
        end = int(RAILS[self.size]['end'])
        if (self.length - 2 * end) % pitch == 0:
            count = (self.length - 2 * end) // pitch + 1
        else:
            count = (self.length - 1) // pitch + 1
            end = (self.length - (count - 1) * pitch) / 2
        if count < 2 or not 0 < end <= pitch / 2:
            raise ValueError('p.128 Eq.2.3 requires positive E <= P/2')
        counterbore = float(next(r['value'] for r in DIMENSIONS
                                 if r['model'] == 'QWH' + self.size + 'CA' and r['label'] == 'D'))
        if 2 * end < counterbore:
            raise ValueError('p.128: this length leaves the end hole breaking out of the rail; a custom E is needed')
        return tuple(end + pitch * i for i in range(count))

    @property
    def block_length(self):
        """Overall length with the selected protection (p.126; SS is L of pp.129-130)."""
        option = next((o for o in self.options if o in ('ZZ', 'DD', 'KK')), 'SS')
        return float(PROTECTION[self.size, option]['length'])

    def block_starts(self):
        """Display positions of the blocks along the rail: equal gaps. Not a catalogue dimension."""
        if self.kind != 'assembly':
            return (0.0,)
        gap = (self.length - self.count * self.block_length) / (self.count + 1.0)
        if gap < float(self.spec['G']):
            raise ValueError('p.120: that many blocks with their grease fittings do not fit on this rail length')
        return tuple(gap + i * (gap + self.block_length) for i in range(self.count))


def recognize(code):
    """Read the p.120 grammar, including requests this generator does not model."""
    code = re.sub(r'\s+', '', code.upper())
    if code.startswith('WER'):
        raise ValueError('p.120: a WER rail is made by hiwin.we.guideway')
    segments = code.split('+')
    base, options = segments[0], tuple(segments[1:])
    if (len(set(options)) != len(options) or
            any(o not in ('ZZ', 'KK', 'DD', 'RC') for o in options) or
            sum(o in ('ZZ', 'KK', 'DD') for o in options) > 1):
        raise ValueError('p.120 options: one of ZZ/DD/KK, optionally followed by RC')
    if 'RC' in options and options[-1] != 'RC':
        raise ValueError('p.120 reinforced cap RC follows dust protection')
    rail = re.fullmatch(r'QWR(17|21|27|35)(R|T)([1-9]\d*)(E?)(C|H|P)', base)
    if rail:
        size, mounting, length, special, accuracy = rail.groups()
        if any(o != 'RC' for o in options):
            raise ValueError('p.120: ZZ, KK and DD are block dust protection, not rail options')
        return Part(code, 'rail', size, length=int(length), accuracy=accuracy,
                    mounting=mounting, special_rail=bool(special), options=options)
    block = re.fullmatch(r'QW(H|W)(17|21|27|35)C(A|C)(E?)(.*)', base)
    if not block:
        raise ValueError('p.120 requires QWH/QWW block size 17/21/27/35 or QWR rail')
    typ, size, flange, special, tail = block.groups()
    if (typ, flange) not in (('H', 'A'), ('W', 'C')):
        raise ValueError('pp.129\u2013130: square QWH-CA; flange QWW-CC')
    model = 'QW' + typ + size + 'C' + flange
    assembly = re.fullmatch(
        r'([1-9]\d{0,2}|0)(R|T)([1-9]\d*)(E?)(Z0|ZA|ZB)(SP|UP|C|H|P)(VIII|VII|VI|IV|IX|III|II|V|X)?', tail)
    if assembly:
        count, mounting, length, sr, preload, accuracy, axis = assembly.groups()
        if int(count) < 1:
            raise ValueError('p.120 number of blocks per rail must be positive')
        return Part(code, 'assembly', size, model, int(length), int(count),
                    preload, accuracy, mounting, bool(special), bool(sr), axis or '', options)
    interchangeable = re.fullmatch(r'(Z0|ZA)(C|H|P)', tail)
    if not interchangeable:
        raise ValueError('p.120 interchangeable block: Z0/ZA and C/H/P; matched assembly: count, R/T, length, '
                         'Z0/ZA/ZB, accuracy, optional axis set')
    preload, accuracy = interchangeable.groups()
    if 'RC' in options:
        raise ValueError('p.120: RC is a rail or matched-set option, not a block option')
    return Part(code, 'block', size, model, preload=preload, accuracy=accuracy,
                special_block=bool(special), options=options)


def parse(code, **opts):
    """The code as this generator models it; the same refusals as the design readers."""
    part = recognize(code)
    if part.special_block:
        raise ValueError('p.120: E is a special block; its dimensions come from the manufacturer')
    if part.mounting == 'T':
        raise ValueError('p.120: T (bottom-mounted) rail; the chapter prints no bottom-hole dimensions')
    if part.special_rail:
        raise ValueError('p.120: E is a special rail; its dimensions come from the manufacturer')
    if part.kind != 'block':
        if not 100 <= part.length <= int(RAILS[part.size]['max_length']):
            raise ValueError('pp.121,128 rail length must be 100\u20134000 mm')
        part.rail_holes()
    if part.kind == 'assembly':
        part.block_starts()
    return part
