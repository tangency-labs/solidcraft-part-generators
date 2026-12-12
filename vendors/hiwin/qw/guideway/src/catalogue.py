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
        return tuple(end + pitch * i for i in range(count))


def parse(code, **opts):
    """Parse p.120 fields, retaining special requests without inventing geometry.

    Special blocks/rails and bottom-mounted rails require manufacturer details;
    catalogue recognition does not imply that geometry exists for these options.
    """
    code = re.sub(r'\s+', '', code.upper())
    segments = code.split('+')
    base, options = segments[0], tuple(segments[1:])
    if (len(set(options)) != len(options) or
            any(o not in ('ZZ', 'KK', 'DD', 'RC') for o in options) or
            sum(o in ('ZZ', 'KK', 'DD') for o in options) > 1):
        raise ValueError('p.120 options: one of ZZ/DD/KK, optionally followed by RC')
    if 'RC' in options and options[-1] != 'RC':
        raise ValueError('p.120 reinforced cap RC follows dust protection')
    rail = re.fullmatch(r'(?:QW|WE)R(17|21|27|35)(R|T)(\d+)(E?)(C|H|P)', base)
    if rail:
        size, mounting, length, special, accuracy = rail.groups()
        if any(o != 'RC' for o in options):
            raise ValueError('p.120 rail options permit RC only')
        part = Part(code, 'rail', size, length=int(length), accuracy=accuracy,
                    mounting=mounting, special_rail=bool(special), options=options)
    else:
        block = re.fullmatch(r'QW(H|W)(17|21|27|35)C(A|C)(E?)(.*)', base)
        if not block:
            raise ValueError('p.120 requires QWH/QWW block size 17/21/27/35 or QWR/WER rail')
        typ, size, flange, special, tail = block.groups()
        if (typ, flange) not in (('H', 'A'), ('W', 'C')):
            raise ValueError('pp.129–130: square QWH-CA; flange QWW-CC')
        model = 'QW' + typ + size + 'C' + flange
        assembly = re.fullmatch(r'(\d+)(R|T)(\d+)(E?)(Z0|ZA|ZB)(SP|UP|C|H|P)(I{2,3}|IV|V|VI{0,3}|IX|X)?', tail)
        if assembly:
            count, mounting, length, sr, preload, accuracy, axis = assembly.groups()
            if int(count) < 1:
                raise ValueError('p.120 number of blocks per rail must be positive')
            part = Part(code, 'assembly', size, model, int(length), int(count),
                        preload, accuracy, mounting, bool(special), bool(sr), axis or '', options)
        else:
            interchangeable = re.fullmatch(r'(Z0|ZA)(C|H|P)', tail)
            if not interchangeable:
                raise ValueError('p.120 interchangeable block: Z0/ZA and C/H/P; matched assembly: count, R/T, length, Z0/ZA/ZB, accuracy, optional axis set')
            preload, accuracy = interchangeable.groups()
            part = Part(code, 'block', size, model, preload=preload, accuracy=accuracy,
                        special_block=bool(special), options=options)
    if part.length:
        if not 100 <= part.length <= int(RAILS[part.size]['max_length']):
            raise ValueError('pp.121,128 rail length must be 100–4000 mm')
        part.rail_holes()
    elif part.kind != 'block':
        raise ValueError('pp.121,128 rail length must be 100–4000 mm')
    return part
