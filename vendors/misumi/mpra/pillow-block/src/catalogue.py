"""MISUMI oil-free bushing pillow blocks: ordering-code parser and catalog dimensions.

Source: MISUMI FA catalog 2019 US, p.456 (S1: MPRA, MPSA, MPCA flanged, MPBA tall block) and p.457 (S2: MHCTS, MHCTW tall block compact,
MHCAS, MHCAW wide block compact, each also with seals as -S). Every number is in data/*.csv. This module never reads the design's tables.
Code: <type><shaft size>, for example MPRA10, MHCTS16 or MHCTW-S30. Public catalog pages only; no MISUMI CAD.

Letters, as the pages draw them. Flanged: L runs from the free face of the flange to the free end of the boss, L1 from the other flange face
to where the D tolerance ends; the counterbore d2 x t is in the free face. Blocks: h and H start at the top face, which has the tapped
holes; the cross holes are tapped from the datum side face and counterbored from the side face opposite. Wide blocks: M is tapped from
the top face to at least t, d goes on, and the counterbore d1 comes from below up to h1 under the bore axis.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

from runtime.table import read_csv

DATA = Path(__file__).resolve().parent.parent / 'data'
NAME = 'MISUMI oil-free bushing pillow block'
TAP = {'M3': 2.5, 'M4': 3.3, 'M5': 4.2, 'M6': 5.0, 'M8': 6.8, 'M10': 8.5}    # tap drill, ISO coarse: nominal less pitch; not printed


def _load(name):
    return {r['key']: r for r in read_csv(DATA / name)}


TYPES = _load('types.csv')
FLANGED = _load('flanged_sizes.csv')
SIZES = {'round': FLANGED, 'square': FLANGED, 'compact': FLANGED, 'tall': _load('tall_sizes.csv'),
         'tall_compact': _load('tall_compact_sizes.csv'), 'wide_compact': _load('wide_compact_sizes.csv')}
NOTES = {k: float(r['value']) for k, r in _load('notes.csv').items()}
# SolidCraft takes one separator between the type and the size, never two, and ignores case.
CODE = re.compile(r'(%s)[ \-_/.]?(?![ \-_/.])([A-Z0-9._/ \-]{1,40})' % '|'.join(sorted(map(re.escape, TYPES), key=len, reverse=True)), re.A)
TEXT_COLUMNS = ('key', 'source', 'page', 'status', 'M', 'M1', 'M2', 'screw')


@dataclass(frozen=True)
class Block:
    code: str
    part_type: str
    family: str         # round, square, compact, tall, tall_compact or wide_compact
    style: str          # single or double
    seal: str           # none (no such type), no or yes
    size: str
    row: dict           # the printed row, as text

    @property
    def v(self):
        """The printed numbers of this code by their letter; L, L1, L2 and S of its own column where Single and Double differ."""
        out = {}
        for name, cell in self.row.items():
            letter, _, style = name.partition('_')
            if name in TEXT_COLUMNS or cell == '' or style in ('single', 'double') and style != self.style:
                continue
            out[letter if style in ('single', 'double') else name] = float(cell)
        return out

    @property
    def bore(self):
        return float(self.size)

    @property
    def source(self):
        return f"{self.row['source']} 2019 US p.{self.row['page']}"


def page_of(typ):
    return f"(2019 US catalog p.{TYPES[typ]['page']})"


def core_of(rest):
    """`rest` without a seal letter S before or after the size and without leading zeros, and whether there was one."""
    marked, core = False, rest
    if core.startswith('S'):
        marked, core = True, core[1:]
        if core[:1] in ('-', '.', ' ', '_', '/'):
            core = core[1:]
    elif core.endswith('S'):
        marked, core = True, core[:-1]
        if core[-1:] in ('-', '.', ' ', '_', '/'):
            core = core[:-1]
    return marked, core.lstrip('0')


def problem(typ, rest):
    """Why typ + rest is not an ordering code of the two pages. The readers of the designs give the same words."""
    number = typ + rest
    offered = list(SIZES[TYPES[typ]['family']])
    marked, core = core_of(rest)
    if core in offered:
        if marked and TYPES[typ]['seal'] == 'none':
            return f'{number}: no sealed type of {typ} is printed {page_of(typ)}; {typ}{core} is offered'
        if marked and TYPES[typ]['seal'] == 'no':
            return f'{number}: did you mean {typ}-S{core}?'
        return f'{number}: did you mean {typ}{core}?'
    if core == rest and re.fullmatch('[0-9]+', rest, re.A):
        return f"{number}: shaft size {rest} is not listed {page_of(typ)}; listed: {', '.join(offered)}"
    return f'`{number}` is not a {NAME} ordering code'


def parse(code, **opts):
    if opts:
        raise ValueError('MISUMI oil-free bushing pillow blocks have no order options')
    text = code.strip().upper()
    found = CODE.fullmatch(text)
    if not found:
        raise ValueError(f'`{text}` is not a {NAME} ordering code')
    typ, rest = found.groups()
    kind = TYPES[typ]
    if rest not in SIZES[kind['family']]:
        raise ValueError(problem(typ, rest))
    return Block(typ + rest, typ, kind['family'], kind['style'], kind['seal'], rest, SIZES[kind['family']][rest])


if __name__ == '__main__':
    import sys
    for c in sys.argv[1:] or ['MPRA10', 'MHCTW-S30']:
        print(parse(c))
