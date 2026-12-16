"""Diagnostic front overlays for the modeled p.446 thrust families.

Shared artwork is scaled by each size's printed H. It does not certify bore,
mounting or graphite proportions; independent spec checks remain authoritative.
"""
from .bronze import COPPER_SIZES, catalogue as shoulder
from .flange import SIZES, catalogue as flange

URL = 'https://us.misumi-ec.com/pdf/fa/2019/2019_US_0446_001.pdf'
CLIPS = {'MPGZ': [250, 103, 300, 152],
         'MPKZ2': [250, 246, 300, 294],
         'MPKZ4': [316, 246, 365, 294]}
ROWS = dict(COPPER_SIZES)
ROWS.update({key: row for key, row in SIZES.items() if key[0] == 'MPKZ'})
DRAWINGS = {
    key: dict(url=URL, page=0,
              clip=CLIPS['MPGZ' if key[0] == 'MPGZ' else 'MPKZ'+row['hole_count']].copy(),
              stroke_pt=.510,
              size_mm=(float(row['flange_d_mm']), float(row['flange_d_mm'])),
              origin_mm=(0, 0))
    for key, row in ROWS.items()
}


def catalogue(code):
    row = shoulder(code) if code.strip().upper().startswith('MPGZ') else flange(code)
    if (row['type'], row['size']) not in ROWS:
        raise ValueError('no p.446 thrust front drawing for this type')
    return row


def drawing(code):
    row = catalogue(code)
    return dict(DRAWINGS[row['type'], row['size']], plane='x', at=0, pad=.1,
                source_html='MISUMI 2019 US p.446')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'])


def dimensions(code, props, drw):
    row = catalogue(code)
    u0, u1, v0, v1 = props['bbox']
    return [dict(item='H flange diameter '+axis, tier=1,
                 printed=float(row['flange_d_mm']), drawing=None, ours=value,
                 tol=0, note='Printed nominal H; no tolerance stated. Independent spec checks cover fits and mounting geometry.')
            for axis, value in [('Y', u1-u0), ('Z', v1-v0)]]


def independent(code, props, build):
    catalogue(code)
    return []


def notes(code, props, drw):
    catalogue(code)
    return [
        'Diagnostic front overlay only: shared schematic artwork, scaled for each size using printed H in both axes. Bore, mounting and graphite proportions are not guaranteed by this artwork.',
        f"Front artwork x/y scale ratio: {drw.get('scale_x_vs_y', 1):.6f}. Half-stroke uncertainty: {drw.get('stroke_mm', 0)/2:.6f} mm. No drawn-only feature value or back-solve is inferred.",
        'Section X=0 is the existing flange front face. Printed flange end treatments are checked from exact model edges. A front section cannot validate axial extents.',
        'No independent mass or density is published in the p.446 dimension tables; no mass check or assumed density.',
        'Native section extraction and rendered overlays require CI validation. No public proof is claimed by this hook alone.',
    ]
