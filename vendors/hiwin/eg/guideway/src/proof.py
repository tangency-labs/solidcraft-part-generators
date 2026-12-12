"""Diagnostic rail end sections and block top-face overlays."""
from .catalogue import parse

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Rail end view on printed p.58, vector coordinates audited with proof strokes.
# All sizes reuse the catalog's schematic; no tracing or fitted geometry.
DRAWINGS = {
    size: dict(url=URL, page=60, clip=[95, 378, 126, 402], stroke_pt=.5,
               size_mm=(width, height), origin_mm=(0, height/2))
    for size, width, height in [('15', 15, 12.5), ('20', 20, 15.5),
                                ('25', 23, 18), ('30', 28, 23), ('35', 34, 27.5)]
}


# Printed pp.57-58 CA top views. The same schematic is scaled independently
# for each size; short blocks retain the CA artwork as an explicit diagnostic.
BLOCK_DRAWINGS = {
    (series, size): dict(url=URL, page=page, clip=clip, stroke_pt=.5)
    for series, page, clip in [
        ('EGH', 59, [258, 222, 371, 287]),
        ('EGW', 60, [252.9, 202, 359.5, 304.5]),
    ]
    for size in ('15', '20', '25', '30', '35')
}


def drawing(code):
    part = parse(code)
    if part.kind == 'block':
        return dict(BLOCK_DRAWINGS[part.series, part.size], plane='z',
                    at=part.block['H'], pad=.1,
                    size_mm=(part.block['L'], part.block['W']), origin_mm=(0, 0),
                    source_html='S15 printed p.'+('57' if part.series == 'EGH' else '58')+
                    ', CA top view; schematic diagnostic')
    return dict(DRAWINGS[part.size], plane='x', at=0, pad=.1,
                source_html='S15 printed p.58, rail end section only')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'])


def dimensions(code, props, drw):
    part = parse(code)
    u0, u1, v0, v1 = props['bbox']
    if part.kind == 'block':
        return [dict(item=label, tier=1, printed=part.block[label], drawing=None,
                     ours=actual, tol=.005, note='S15 printed pp.57-59 block columns')
                for label, actual in [('L', u1-u0), ('W', v1-v0)]]
    return [dict(item=label, tier=1, printed=part.rail[label], drawing=None,
                 ours=actual, tol=.005, note='S15 printed pp.57-59 rail columns')
            for label, actual in [('WR', u1-u0), ('HR', v1-v0)]]


def independent(code, props, build):
    return []  # Simplified raceways prevent mass verification; declared rows live in check.py.


def notes(code, props, drw):
    if parse(code).kind == 'block':
        return [
            'Diagnostic CA top-view artwork, scaled separately to printed L and W for each size. '
            'Short blocks reuse CA artwork; hole count and outline differences are expected.',
            f"Drawing x/y scale ratio: {drw['scale_x_vs_y']:.5f}; "
            f"half-stroke uncertainty: {drw['stroke_mm']/2:.4f} mm. No back-solving.",
            'Section at the existing top face Z=H. End hardware, flange contours and raceways '
            'are omitted; this overlay does not establish a catalog match.',
            'Mass is a declared GAP; no density or passing mass comparison is claimed.',
        ]
    return [
        'Diagnostic rail end section only; this does not prove block or assembly dimensions.',
        'Printed WR and HR set independent axes; the outline keeps the isotropic mean scale. '
        f"Drawing x/y scale ratio: {drw['scale_x_vs_y']:.5f} (1 means one scale).",
        'The rail raceways are not modeled. Outline mismatch is expected; no drawing match claimed.',
        'The audited EG15 clip gives x/y 1.07576 and half-stroke uncertainty 0.129 mm; '
        'other sizes reuse this schematic with their own printed scales. No back-solving.',
        'Mass GAP: raceway and recirculation voids are not modeled; block plastic caps and seals are excluded.',
    ]
