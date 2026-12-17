"""Printed end details, independent of recipe configuration tables."""
import csv
from pathlib import Path


def details(kind):
    """Return applicable printed labels; missing geometry remains a declared GAP."""
    families = {'MPBZ': 'straight', 'MPBZU': 'straight',
                'MPKZ': 'copper-shoulder', 'MPGZ': 'copper-shoulder', 'SHBZ': 'bronze', 'SHBR': 'bronze', 'SHFZ': 'bronze',
                'SHTNZ': 'flange', 'SHTZ': 'flange', 'MPTZ': 'flange', 'MPTSZ': 'flange', 'MPTNZ': 'flange'}
    path = (Path(__file__).resolve().parent.parent / 'data' /
            (families[{'MPTP': 'MPTZ', 'MPTNP': 'MPTNZ'}.get(kind, kind)] + '-end-details.csv'))
    with path.open(newline='') as stream:
        return [row for row in csv.DictReader(stream) if row['type'] == {'MPTP': 'MPTZ', 'MPTNP': 'MPTNZ'}.get(kind, kind)]


def thin_wall_round_clearance(spec, *, use_midpoints=True):
    """Remaining end-face land for MPBZU's two opposing quarter rounds.

    Read S443's radii independently from data, including when testing the
    recipe's chosen fit values. A negative result means the tangent points
    cross; it is not a license to change the bore or outside fit. The guide
    end uses its printed diameter band, rather than the barrel diameter.
    This is a necessary static condition, not a geometry verification.
    """
    if spec['type'] != 'MPBZU':
        raise ValueError('opposing thin-wall rounds apply only to MPBZU')
    from decimal import Decimal as D
    labels = {row['dimension']: row for row in details('MPBZU')}

    def chosen(row):
        return ((D(row['lower']) + D(row['upper'])) / 2
                if use_midpoints else D(row['lower']))

    inside = chosen(labels['inner end radius (two places)'])
    outside = chosen(labels['outer end radius (two places)'])
    bore = D(spec['bore_mm']) + (D(spec['bore_lower_mm']) + D(spec['bore_upper_mm'])) / 2
    barrel = D(spec['outer_mm']) + (D(spec['outer_lower_mm']) + D(spec['outer_upper_mm'])) / 2
    deviation = labels['inlet guide diameter deviation from nominal D']
    guide = D(spec['outer_mm']) + (D(deviation['lower']) + D(deviation['upper'])) / 2
    return {'barrel_end_mm': (barrel - bore) / 2 - inside - outside,
            'guide_end_mm': (guide - bore) / 2 - inside - outside}
