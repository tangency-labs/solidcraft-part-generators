"""Diagnostic front overlays for the modeled p.450 bronze flanges.

Shared artwork uses printed H and the compact D+6 label. It does not certify bore,
mounting or graphite proportions; independent spec checks remain authoritative.
"""
from .bronze_flange import SIZES, COMPACT, catalogue as flange

URL = 'https://us.misumi-ec.com/pdf/fa/2019/2019_US_0450.pdf'
CLIPS = {'SHTZ2': [302, 130, 340, 175],
         'SHTZ4': [352, 128, 400, 180],
         'SHTNZ2': [417, 134, 450, 175],
         'SHTNZ4': [468, 130, 509, 180]}
ROWS = {(row['type'], size): row for rows in (SIZES, COMPACT)
        for size, row in rows.items()}


def extents(row):
    height = float(row['flange_d_mm'])
    width = float(row['outer_mm']) + 6 if row['type'] == 'SHTNZ' else height
    return width, height


DRAWINGS = {
    key: dict(url=URL, page=0,
              clip=CLIPS[row['type']+row['hole_count']].copy(),
              stroke_pt=.567,
              size_mm=extents(row),
              origin_mm=(0, 0))
    for key, row in ROWS.items()
}


def catalogue(code):
    row = flange(code)
    if (row['type'], row['size']) not in ROWS:
        raise ValueError('no p.450 thrust front drawing for this type')
    return row


def drawing(code):
    row = catalogue(code)
    return dict(DRAWINGS[row['type'], row['size']], plane='x', at=0, pad=.1,
                source_html='MISUMI 2019 US p.450')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'])


def dimensions(code, props, drw):
    row = catalogue(code)
    u0, u1, v0, v1 = props['bbox']
    width, height = extents(row)
    return [dict(item=label, tier=1,
                 printed=nominal, drawing=None, ours=value,
                 tol=0, note='Printed nominal extent; no tolerance stated. Independent spec checks cover fits and mounting geometry.')
            for label, nominal, value in [
                ('D+6 flat width' if row['type'] == 'SHTNZ' else 'H flange diameter Y', width, u1-u0),
                ('H flange diameter Z', height, v1-v0)]]


def independent(code, props, build):
    catalogue(code)
    return []


def notes(code, props, drw):
    catalogue(code)
    return [
        'Diagnostic front overlay only: shared schematic artwork, scaled for each size using printed H vertically and H (round) or nominal D+6 (compact) horizontally. Separate axis scales disclose schematic distortion; they do not establish a size-specific drawing match. Bore, mounting and graphite proportions are not guaranteed by this artwork.',
        f"Front artwork x/y scale ratio: {drw.get('scale_x_vs_y', 1):.6f}. Half-stroke uncertainty: {drw.get('stroke_mm', 0)/2:.6f} mm. No drawn-only feature value or back-solve is inferred.",
        'Section X=0 is the existing flange front face. Printed flange end treatments are checked from exact model edges. A front section cannot validate axial extents.',
        'No independent mass or density is published in the p.450 dimension tables; no mass check or assumed density.',
        'Native section extraction and rendered overlays require CI validation. No public proof is claimed by this hook alone.',
    ]
