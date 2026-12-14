"""What the qh-guideway design accepts, read independently of its Rhai reader.

The catalog decoder (catalogue.py) reads the whole p.94 model number. This
module refuses the fields the design does not model and adds what the checker
needs: the topology, the ordered block length and the block centers.
"""
from dataclasses import dataclass, asdict
from pathlib import Path

from .catalogue import catalogue, read, BLOCKS, RAILS

DATA = Path(__file__).resolve().parent.parent / 'data'
LENGTHS = read('accessory-lengths.csv')
SEALS = read('seals.csv')
DRAWN = {key: float(row['value']) for key, row in read('drawn.csv').items()}
MAX_BLOCKS = 4


@dataclass(frozen=True)
class Part:
    code: str
    kind: str
    size: str
    block: str
    length: int
    count: int
    options: str
    family: str
    overall: float
    centers: tuple

    @property
    def configuration(self):
        if self.kind == 'rail':
            return 'rail'
        family = self.family.lower()
        return 'block-'+family if self.kind == 'block' else f'set-{family}{self.count}'

    @property
    def holes(self):
        """Rail mounting holes: L = 2E + (n-1)P."""
        row = RAILS[self.size]
        return round((self.length-2*float(row['E']))/float(row['P']))+1


def family_of(block):
    """Topology group: square tapped, flange tapped through, flange with underside relief."""
    if block[:3] == 'QHH':
        return 'H'
    return 'WA' if block[-1] == 'A' else 'WP'


def overall_length(block, options):
    """p.100 table 2-5-17: block length with the ordered dust protection."""
    dust = next((x for x in options.split('/') if x in ('ZZ', 'KK', 'DD')), 'SS')
    return float(LENGTHS[block[3:5]+block[5]][dust])


def parse(code):
    order = catalogue(code)
    fields = asdict(order)
    tokens = order.options.replace('+', '/').split('/')
    if fields['special']:
        raise ValueError('p.94: special block or rail E has no printed dimensions; not modeled')
    if order.rail_mounting == 'T':
        raise ValueError('p.94: rail mounting T: chapter 2-5 prints no bottom-mounted hole dimensions; not modeled')
    if order.axes:
        raise ValueError('p.94 note 1: matched multi-rail axis sets are not modeled')
    if 'E2' in tokens:
        raise ValueError('p.94: E2 self-lubrication unit: chapter 2-5 prints no dimensions; not modeled')
    if 'RC' in tokens:
        raise ValueError('p.94: RC reinforced cap is not modeled')
    overall = 0.0
    centers = ()
    family = ''
    count = 0
    if order.block:
        family = family_of(order.block)
        overall = overall_length(order.block, order.options)
    if order.kind == 'block':
        count, centers = 1, (0.0,)
    if order.kind in ('rail', 'assembly'):
        rail = RAILS[order.size]
        span = order.length-2*float(rail['E'])
        if span < 0 or span % float(rail['P']):
            raise ValueError('p.103: rail length must be 2E + nP; other end cuts are not modeled')
    if order.kind == 'assembly':
        count = order.count
        if count > MAX_BLOCKS:
            raise ValueError('p.94: the design models at most 4 blocks per rail')
        nipple = float(BLOCKS[order.block]['G'])
        gap = nipple+DRAWN['block_gap']
        if count*overall+(count-1)*gap+2*nipple > order.length:
            raise ValueError('p.94: the ordered blocks with their grease nipples do not fit on the rail')
        step = overall+gap
        centers = tuple(order.length/2+(i-(count-1)/2)*step for i in range(count))
    return Part(order.code, order.kind, order.size, order.block, order.length, count,
                order.options, family, overall, centers)
