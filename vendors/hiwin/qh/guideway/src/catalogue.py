"""Read published QH ordering fields independently of any design tables.

This catalog decoder is not permission to insert geometry: unsupported options
must be refused by a future design reader rather than silently discarded.
"""
import csv
import re
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'


def read(name):
    with (DATA / name).open(newline='') as stream:
        return {row['key']: row for row in csv.DictReader(stream)}


BLOCKS = read('blocks.csv')
RAILS = read('rails.csv')


@dataclass(frozen=True)
class Ordering:
    code: str
    kind: str
    size: str
    block: str = ''
    length: int = 0
    count: int = 0
    preload: str = ''
    accuracy: str = ''
    material: str = ''
    options: str = ''
    special: bool = False
    rail_mounting: str = ''
    axes: str = ''


def catalogue(code):
    """Decode p.94 grammar; retain special/options so no geometry can ignore them."""
    code = code.strip().upper()
    if code.startswith('HGR'):
        raise ValueError(f'p.94: HGR rails moved to hiwin.hg.guideway in QH 0.1.7: insert {code} with '
                         'hiwin.hg.guideway (the same catalog rail)')
    groups = code.split('+')
    base = groups[0]
    options = ''
    reinforced = False
    if len(groups) > 3 or any(not group for group in groups):
        raise ValueError('p.94: empty or excess accessory group')
    if len(groups) > 1:
        options = groups[1]
        tokens = options.split('/')
        if len(tokens) != len(set(tokens)) or any(x not in ('ZZ', 'KK', 'DD', 'E2', 'RC') for x in tokens):
            raise ValueError('p.94: unknown or repeated dust/lubrication/cap option')
        if sum(x in tokens for x in ('ZZ', 'KK', 'DD')) > 1:
            raise ValueError('p.94: choose one dust-protection option')
        if 'RC' in tokens and tokens != ['RC']:
            raise ValueError('p.94: RC requires a separate +RC group')
    if len(groups) == 3:
        if groups[2] != 'RC' or options == 'RC':
            raise ValueError('p.94: final accessory group must be +RC once')
        reinforced = True
    rail = re.fullmatch(r'QHR(15|20|25|30|35|45)(R|T)([1-9][0-9]*)(E?)(C|H|P)(M?)', base)
    if rail:
        size, mounting, length, special, accuracy, material = rail.groups()
        if reinforced or (options and options != 'RC'):
            raise ValueError('p.94: interchangeable rail option is RC only')
        result = Ordering(code, 'rail', size, length=int(length), accuracy=accuracy,
                          material=material, options=options, special=bool(special), rail_mounting=mounting)
    else:
        block = re.fullmatch(r'(QH[WH](15|20|25|30|35|45)[CH][ABC])(E?)(.*)', base)
        if not block:
            raise ValueError('p.94: expected QHH/QHW block or QHR rail with a listed size')
        typ, size, special, rest = block.groups()
        if typ not in BLOCKS:
            raise ValueError('pp.103-106: this block/load/mounting combination is not listed')
        assembly = re.fullmatch(r'([1-9][0-9]*)(R|T)([1-9][0-9]*)(E?)(Z0|ZA|ZB)(SP|UP|C|H|P)(M?)(II|III|IV)?', rest)
        if assembly:
            count, mounting, length, rail_special, preload, accuracy, material, axes = assembly.groups()
            if reinforced:
                options += '+RC'
            if size == '15' and preload == 'ZB':
                raise ValueError('p.101 tables 2-5-19/20: QH15 has no ZB entry')
            result = Ordering(code, 'assembly', size, typ, int(length), int(count), preload,
                              accuracy, material, options, bool(special or rail_special), mounting, axes or '')
        else:
            fields = re.fullmatch(r'(Z0|ZA)(C|H|P)(M?)', rest)
            if not fields:
                raise ValueError('p.94: interchangeable block requires Z0/ZA and C/H/P; assembly requires count, mounting, length, preload and accuracy')
            preload, accuracy, material = fields.groups()
            if reinforced or 'RC' in options.split('/'):
                raise ValueError('p.94: RC is a rail option, not an interchangeable block option')
            result = Ordering(code, 'block', size, typ, preload=preload, accuracy=accuracy,
                              material=material, options=options, special=bool(special))
    if result.kind in ('rail', 'assembly') and not 100 <= result.length <= 4000:
        raise ValueError('p.95 table 2-5-3: rail length must be 100-4000 mm')
    if result.material and result.size not in ('15', '20', '25'):
        raise ValueError('p.94 note 4: stainless steel is available only for QH15/20/25')
    return result
