"""Independent acceptance boundary for the staged rail dimensional blank.

The catalogue decoder remains broader: this design has no raceways and only
supports symmetric end cuts at printed E. It must not be published as a guideway.
"""
from .catalogue import catalogue, RAILS


def parse(code):
    part = catalogue(code)
    if (part.kind != 'rail' or not part.code.startswith('HGR') or
            part.rail_mounting != 'R' or part.special or part.material or part.options):
        raise ValueError('p.94: staged rail supports standard HGR top-mounted rails only; blocks, assemblies and options are not implemented')
    row = RAILS[part.size]
    if (part.length - 2*float(row['E'])) % float(row['P']):
        raise ValueError('p.103: staged rail requires L = 2E + nP; other end cuts are not implemented')
    return part
