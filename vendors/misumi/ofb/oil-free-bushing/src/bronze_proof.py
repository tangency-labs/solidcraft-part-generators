"""Diagnostic front overlays for the modeled p.449 bronze families.

Shared artwork is scaled by each size's printed H or D. It does not certify bore or
end-detail proportions; independent spec checks remain authoritative.
"""
from .bronze import SIZES, catalogue

URL = 'https://us.misumi-ec.com/pdf/fa/2019/2019_US_0448.pdf'
CLIPS = {'SHBZ': [785, 135, 825, 175],
         'SHBR': [785, 135, 825, 175],
         'SHFZ': [762, 488, 805, 532]}
ROWS = SIZES


def diameter(row):
    return float(row['flange_d_mm'] if row['type'] == 'SHFZ' else row['outer_mm'])


DRAWINGS = {
    key: dict(url=URL, page=0,
              clip=CLIPS[key[0]].copy(),
              stroke_pt=.567 if key[0] == 'SHFZ' else .533,
              size_mm=(diameter(row), diameter(row)),
              origin_mm=(0, 0))
    for key, row in ROWS.items()
}


def drawing(code):
    row = catalogue(code)
    return dict(DRAWINGS[row['type'], row['size']], plane='x', at=0, pad=.1,
                source_html='MISUMI 2019 US p.449')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'])


def dimensions(code, props, drw):
    row = catalogue(code)
    u0, u1, v0, v1 = props['bbox']
    if row['type'] == 'SHFZ':
        nominal, tolerance = diameter(row), 0
        label = 'H flange diameter '
    else:
        lo = diameter(row) + float(row['outer_lower_mm'])
        hi = diameter(row) + float(row['outer_upper_mm'])
        nominal, tolerance = (lo+hi)/2, (hi-lo)/2
        label = 'D outside diameter '
    return [dict(item=label+axis, tier=1, printed=nominal, drawing=None,
                 ours=value, tol=tolerance,
                 note='Printed H nominal or D fit limits; independent checks cover bore and axial dimensions.')
            for axis, value in [('Y', u1-u0), ('Z', v1-v0)]]


def independent(code, props, build):
    catalogue(code)
    return []


def notes(code, props, drw):
    catalogue(code)
    return [
        'Diagnostic front overlay only: shared schematic artwork, scaled for each size using printed H (shoulder) or D (straight) in both axes. Bore and end-detail proportions are not guaranteed by this artwork.',
        f"Front artwork x/y scale ratio: {drw.get('scale_x_vs_y', 1):.6f}. Half-stroke uncertainty: {drw.get('stroke_mm', 0)/2:.6f} mm. No drawn-only feature value or back-solve is inferred.",
        'Section X=0 is the existing front face. Printed end treatments remain GAPs in the independent checker. A front section cannot validate axial extents.',
        'No independent mass or density is published in the p.449 dimension tables; no mass check or assumed density.',
        'Native section extraction and rendered overlays require CI validation. No public proof is claimed by this hook alone.',
    ]
