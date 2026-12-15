"""Independent MPSZ ordering inventory, printed 2019 US p.446.

This inventory does not enable insertion. MPSZ remains explicitly refused until
its countersunk recipe and native measurement adapter are available. The printed
d1 is the larger mouth and d2 the clearance, unlike the MPKZ column labels.
"""
import csv
import math
from pathlib import Path
import re

with (Path(__file__).resolve().parent.parent / 'data/countersunk-thrust-sizes.csv').open(newline='') as stream:
    SIZES = {row['size']: row for row in csv.DictReader(stream)}


def catalogue(code):
    """Validate the printed size/length rule without claiming model coverage."""
    match = re.fullmatch(r'MPSZ([1-9][0-9]*)-([1-9][0-9]*)', code.strip().upper())
    if not match:
        raise ValueError('expected MPSZ<size>-<L>; no alterations listed on 2019 US p.446')
    size, length = match.groups()
    row = SIZES.get(size)
    if row is None:
        raise ValueError('MPSZ size not listed on 2019 US p.446')
    if length not in row['lengths_mm'].split('|'):
        raise ValueError('MPSZ L must be a listed discrete length on 2019 US p.446')
    return dict(row, length_mm=length)


def samples():
    return ['MPSZ' + size + '-' + length for size, row in SIZES.items()
            for length in row['lengths_mm'].split('|')]


def evaluate(code, measured):
    """Check independently measured MPSZ dimensions, never recipe parameters.

    This preparatory checker is deliberately not an insertion entry point.
    The future native adapter must supply mouth and clearance diameters and
    their axial separation for each hole. A counterbore cannot stand in for
    a countersink. Missing geometric measurements fail, rather than becoming
    GAPs. The reference screw is ordering information, not bushing geometry.
    """
    from runtime.check import Rows
    row = catalogue(code)
    source = row['source'] + ' 2019 US p.' + row['page']
    rows = Rows()

    def fitted(label, nominal, prefix, actual):
        low = nominal + float(row[prefix + '_lower_mm'])
        high = nominal + float(row[prefix + '_upper_mm'])
        rows.num(label, (low+high)/2, actual, (high-low)/2, source,
                 f'Printed limits {low:g} to {high:g} mm.')

    fitted('d F7 bore diameter', float(row['size']), 'bore', measured.get('bore_mm'))
    fitted('D m6 barrel diameter', float(row['outer_mm']), 'outer', measured.get('outer_mm'))
    fitted('L overall length', float(row['length_mm']), 'length', measured.get('length_mm'))
    fitted('T flange thickness', float(row['flange_t_mm']), 'flange_t', measured.get('flange_t_mm'))
    rows.num('H flange diameter', float(row['flange_d_mm']), measured.get('flange_d_mm'), 0, source)
    holes = measured.get('holes', [])
    rows.eq('mounting hole count', int(row['hole_count']), len(holes), source)
    pitch = float(row['pcd_mm'])/2
    positions = [(0, pitch), (0, -pitch)]
    if row['hole_count'] == '4':
        positions += [(pitch, 0), (-pitch, 0)]
    # Match by location, not input order. Do not use a measured diameter to
    # choose a hole: that could silently hide an incorrect mounting pattern.
    for index, (y, z) in enumerate(positions):
        candidates = [h for h in holes if h.get('y_mm') is not None and h.get('z_mm') is not None
                      and math.hypot(h['y_mm']-y, h['z_mm']-z) <= .005]
        hole = candidates[0] if len(candidates) == 1 else {}
        suffix = ' ' + str(index+1)
        rows.eq('unique mounting location'+suffix, 1, len(candidates), source)
        rows.num('mounting center Y'+suffix, y, hole.get('y_mm'), 0, source)
        rows.num('mounting center Z'+suffix, z, hole.get('z_mm'), 0, source)
        for field, label in [('d1_mm', 'd1 countersink mouth diameter'),
                             ('d2_mm', 'd2 mounting clearance diameter'),
                             ('h_mm', 'h countersink depth')]:
            rows.num(label+suffix, float(row[field]), hole.get(field), 0, source)
        rows.eq('conical mounting recess'+suffix, True, hole.get('conical'), source,
                'A cylindrical counterbore does not satisfy the countersunk drawing.')
    return rows
