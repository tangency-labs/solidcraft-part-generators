"""HIWIN MGW wide miniature guideway: ordering-code parser and catalog dimensions.

Source: HIWIN G99TE24-2410 (`sources.toml` S4), printed pages (PDF page = printed + 3):
  - model number and its notes: p.78; shortest rail: p.79 Table 2-4-1; ZF with accuracy C only: p.81 Table 2-4-6
  - bolt caps: p.82 Table 2-4-9; maximum lengths, Es and the steels of a rail: p.85 Table 2-4-15 and its notes
  - block and rail dimensions: p.89 table 2-4-19 (2)
  - end cap outline, side groove and nipple width: measured from the p.89 end views (`data/mgw_drawn.csv`)
Every number is in `data/mgw_*.csv`. This reading is separate from the design's reader; both give the same refusals.
"""
from __future__ import annotations
import math
import re
from dataclasses import dataclass, field

from runtime.table import read_csv, num
from .catalogue import DATA, MgnSet, holes_for

SIZES = "2, 3, 7, 9, 12, 14 and 15"
SHORTEST = 40
GAP_MM = 10          # between blocks: an illustration choice of the design, not a printed dimension
SPECIAL = "p.78 special geometry, accessories and multiple rails are not modeled; a single rail has no symbol"


def _numbers(row, names):
    return {name: num(row[name]) if row[name] else None for name in names}


def _block(row):
    values = _numbers(row, ('H', 'H1', 'N', 'W', 'B', 'B1', 'C', 'L1', 'L', 'Lmax', 'H2', 'Gn', 'G', 'block_kg'))
    size, depth = re.fullmatch(r'(M[\d.]+)(?:x|-)([\d.]+|THRU)', row['Mxl']).groups()
    # M_depth None is the printed THRU: the thread goes through the top of the block.
    return dict(values, M=size, M_depth=None if depth == 'THRU' else float(depth))


BLOCKS = {(r['size'], r['block']): _block(r) for r in read_csv(DATA / 'mgw_blocks.csv')}
RAILS = {r['size']: dict(_numbers(r, ('WR', 'WB', 'HR', 'D', 'h', 'd', 'P', 'Es', 'max_std', 'max_len', 'max_len_carbon', 'rail_kgm')),
                         steel=r['steel'], bolt=r['bolt']) for r in read_csv(DATA / 'mgw_rails.csv')}
CAP_SIZES = {r['size']: _numbers(r, ('D', 'H')) for r in read_csv(DATA / 'mgw_caps.csv')}
# Sizes whose view is not drawn to their own dimensions (7 and 12) have no row: nothing is borrowed for them.
DRAWN = {r['size']: _numbers(r, ('cap_side', 'cap_top', 'cap_bottom', 'groove_r', 'groove_depth', 'groove_z', 'nipple_d'))
         for r in read_csv(DATA / 'mgw_drawn.csv')}

_SEP = r'[ \-_/.]?'
CODE = re.compile(_SEP.join((r'MGW', r'(?P<size>\d{1,2})', r'(?P<block>[CH])', r'(?P<eblock>E)?', r'(?P<count>\d)', r'R',
                             r'(?P<length>\d{1,4})', r'(?P<suffix>[A-Z0-9+]{1,32})?')), re.I | re.A)
SUFFIX = re.compile(r'(?P<erail>E)?(?P<preload>ZF|Z0|Z1)?(?P<accuracy>[CHP])?(?P<material>M|HC|NC)?(?P<rails>[IVX]+)?(?P<extra>\+.*)?')


@dataclass
class MgwSet(MgnSet):
    look: dict = field(default_factory=dict)        # features measured from the drawing; empty when the view is not to scale
    cap: dict | None = None
    series: str = 'MGW'

    @property
    def hole_rows(self):
        """Distances of the rail's hole rows from its center line."""
        return [0.0] if self.rail['WB'] is None else [-self.rail['WB'] / 2, self.rail['WB'] / 2]


def _fail(faults, code):
    if faults:
        raise ValueError(f'{faults[0]}; order {code}')


def parse(code: str, caps: bool = False) -> MgwSet:
    m = CODE.fullmatch(code.strip())
    if not m or not 1 <= int(m['size']) or not 1 <= int(m['length']):
        raise ValueError(f'p.78 MGW set model-number grammar: invalid code {code!r}')
    size, block, count, length = str(int(m['size'])), m['block'].upper(), int(m['count']), int(m['length'])
    if size not in RAILS:
        raise ValueError(f'p.89 table 2-4-19 (2) has no dimensions for MGW{size}: the sizes are {SIZES}')
    s = SUFFIX.fullmatch((m['suffix'] or '').upper())
    if not s:
        raise ValueError('p.78 MGW set model-number grammar: unsupported suffix')
    preload, accuracy, material = (s[k] or '' for k in ('preload', 'accuracy', 'material'))
    rail, faults = RAILS[size], []
    if m['eblock'] or s['erail'] or s['rails'] or s['extra']:
        faults.append(SPECIAL)
    if (size, block) not in BLOCKS:
        faults.append(f'p.89 table 2-4-19 (2) lists MGW{size} with the standard block C only')
        block = 'C'
    if not 1 <= count <= 4:
        faults.append('supported block count is one to four')
        count = min(max(count, 1), 4)
    if preload == 'ZF' and accuracy in ('H', 'P'):
        faults.append('p.81 table 2-4-6: light clearance ZF is offered with normal accuracy C only')
        preload = 'Z0'
    if preload == 'Z1' and size in ('2', '3'):
        faults.append('p.78 note 7: preload Z1 is unavailable for MGW2 and MGW3')
        preload = 'Z0'
    if rail['steel'] == 'stainless' and material != 'M':
        faults.append(f'p.85 note 6: MGWR{size} is only supplied with stainless steel M')
        material = 'M'
    if rail['steel'] == 'carbon' and material == 'M':
        faults.append(f'p.85 note 5: MGWR{size} is only supplied with carbon steel')
        material = ''
    longest = rail['max_len'] if material == 'M' or rail['max_len_carbon'] is None else rail['max_len_carbon']
    if length > longest:
        steel = ' in stainless steel (note 8)' if size == '7' and material == 'M' else ''
        faults.append(f'p.85 table 2-4-15: MGWR{size}{steel} max single length is {longest:g} mm')
        length = int(longest)
    if length < SHORTEST:
        faults.append('p.79 table 2-4-1: the shortest MGW rail is 40 mm')
        length = SHORTEST
    dims = BLOCKS[size, block]
    needed = count * dims['L'] + (count - 1) * GAP_MM
    if needed > length:
        faults.append('blocks do not fit on rail (10 mm illustration spacing)')
        length = math.ceil(needed)
    ordered = f'MGW{size}{block}{count}R{length}{preload}{accuracy}{material}'
    _fail(faults, ordered)
    if caps and size not in CAP_SIZES:
        raise ValueError('p.82 table 2-4-9 lists bolt caps for MGW12, MGW14 and MGW15 only')
    holes, end = holes_for(float(length), rail['P'], rail['Es'])
    return MgwSet(code=ordered, size=size, block_type=block, n_blocks=count, rail_length=float(length), holes=holes, end_distance=end,
                  preload=preload or None, precision=accuracy or None,
                  material={'M': 'stainless', 'HC': 'carbon steel + hard chrome', 'NC': 'carbon steel + coating'}.get(material, 'carbon steel'),
                  rails_per_axis=1, options=None, block=dims, rail=rail,
                  notes=['longer than max standard length'] if length > rail['max_std'] else [], caps=caps,
                  look=DRAWN.get(size, {}), cap=CAP_SIZES.get(size))
