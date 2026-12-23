"""MISUMI lead screw support unit codes (2019 US pp.822, 823) and the catalog rows they select. Independent of the design tables.

The words of every refusal are the ones parametric/*/generator.rhai gives.
"""
import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'


def _load(name, key):
    with (DATA / f'{name}.csv').open(newline='') as stream:
        return {row[key]: row for row in csv.DictReader(stream)}


UNITS = _load('units', 'Q')
SUPPORT = _load('support', 'Q')
ACCESSORY = _load('accessory', 'Q')
PLATES = _load('plates', 'variant')
BODY = {name: float(row['value']) for name, row in _load('body', 'name').items()}
APPROX = {name: float(row['value']) for name, row in _load('approx', 'name').items()}
SIZES = ('8', '10', '12', '15')

SHAPE = ('pp.822-823: a code is MTWZ, MTWZ-S, MTWZ-CP or MTWZ-LP then Q (8, 10, 12 or 15), with -SET for the support side unit too; '
         'or MTUZ then R (8, 10, 12 or 15)')


@dataclass(frozen=True)
class Part:
    code: str
    kind: str          # fixed or support
    q: str
    variant: str = 'N'  # fixed only: N (no plate), S, CP or LP
    set: bool = False   # fixed only: with the support side unit

    @property
    def spec(self):
        return (UNITS if self.kind == 'fixed' else SUPPORT)[self.q]


def parse(code, **opts):
    if opts:
        raise ValueError('MISUMI lead screw support units have no order options')
    code = code.strip().upper()
    found = re.fullmatch(r'(MTWZ)(-S|-CP|-LP)?([0-9]+)(-SET)?|(MTUZ)([0-9]+)(-SET)?', code)
    if not found:
        joined = re.fullmatch(r'MTWZ-?(S|CP|LP)-?([0-9]+)-?(SET)?', code) or re.fullmatch(r'MTWZ-()([0-9]+)-?(SET)?', code) \
            or re.fullmatch(r'MTWZ()([0-9]+)(SET)', code)
        if joined:
            meant = 'MTWZ' + ('-' + joined[1] if joined[1] else '') + joined[2] + ('-SET' if joined[3] else '')
            if meant != code:
                raise ValueError(f'{code}: did you mean {meant}?')
        raise ValueError(SHAPE)
    if found[5]:
        q = found[6]
        if found[7]:
            raise ValueError(f'p.822: the set with the support side unit is ordered from the fixed side. Write MTWZ{q}-SET')
        if q not in SIZES:
            raise ValueError('p.823: R of MTUZ is 8, 10, 12 or 15')
        return Part(code, 'support', q)
    variant, q = (found[2] or '-N')[1:], found[3]
    if q not in SIZES:
        raise ValueError('p.822: Q of MTWZ is 8, 10, 12 or 15')
    if variant == 'LP' and q in ('8', '10'):
        swap = 'MTWZ-CP' + q + (found[4] or '')
        raise ValueError(f'pp.822-823: the LP plate is printed with its screws 30 below the shaft, which only Q 12 and 15 have, and no '
                         f'large indicator is listed for Q {q}. The compact indicator mount is {swap}')
    return Part(code, 'fixed', q, variant, bool(found[4]))


def num(row, key):
    return float(row[key])


def layout(part):
    """Every design parameter of an accepted code."""
    q = part.q
    if part.kind == 'support':
        s = SUPPORT[q]
        return dict(shaft_q=float(q), base_w=num(s, 'A'), top_z=num(s, 'B'), boss_w=num(s, 'C'), hole_f=num(s, 'F'), axis_h=num(s, 'h'),
                    shoulder_h=num(s, 'J'), hole_d=num(s, 'd'), brg_d=num(s, 'V'), brg_w=num(s, 'U'), sup_t=num(s, 'T'),
                    sup_n=num(s, 'N'))
    u, s, a = UNITS[q], SUPPORT[q], ACCESSORY[q]
    plate = PLATES[part.variant if part.variant != 'N' else 'S']
    top = num(u, plate['top_from']) if plate['top_from'] else num(plate, 'bottom') + num(plate, 'height')
    gap = float(plate['notch_gap'] or u['X'])   # printed from the shaft bore E to the arc
    up = float(plate['clamp_up'] or u['G'])
    values = dict(
        shaft_q=float(q), base_w=num(u, 'A'), top_z=num(u, 'B'), boss_w=num(u, 'C'), hole_f=num(u, 'F'), axis_h=num(u, 'h'),
        shoulder_h=num(u, 'J'), hole_d=num(u, 'd'), brg_d=num(s, 'V'), brg_w=num(s, 'U'), body_l=num(u, 'L'), cap_l=num(u, 'l'),
        shaft_l1=num(u, 'l1'), tap_z=num(u, 'h') - num(u, 'H'), col_od=num(a, 'collar_od'), col_t=num(a, 'collar_t'),
        nut_od=num(a, 'spanner'), far_d=round(APPROX['far_bore_ratio']*num(s, 'V'), 1),
        plate_r=num(u, 'R'), plate_w=num(plate, 'width'), plate_top=top, shaft_e=num(u, 'E'), recess_d=num(a, 'spanner') + APPROX['recess_add'],
        clamp_z=num(u, 'h') + up, notch_r=num(plate, 'notch_r'), notch_y=num(u, 'E')/2 + gap + num(plate, 'notch_r'),
        pin_z=num(u, 'h') + (num(plate, 'pin_up') or 22), sup_t=num(s, 'T'), sup_n=num(s, 'N'))
    return values


def row_name(part):
    if part.kind == 'support':
        return 'U'
    return part.variant + ('SET' if part.set else '')
