"""Diagnostic rail end-section overlays; block overlays remain unimplemented."""
from .catalogue import parse

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Rail end view on printed p.58, vector coordinates audited with proof strokes.
# All sizes reuse the catalogue's schematic; no tracing or fitted geometry.
DRAWINGS = {
    size: dict(url=URL, page=60, clip=[95, 378, 126, 402], stroke_pt=.5,
               size_mm=(width, height), origin_mm=(0, height/2))
    for size, width, height in [('15', 15, 12.5), ('20', 20, 15.5),
                                ('25', 23, 18), ('30', 28, 23), ('35', 34, 27.5)]
}


def drawing(code):
    part = parse(code)
    if part.kind == 'block':
        raise ValueError('Block end-view overlay not implemented; rail drawing cannot prove a block')
    return dict(DRAWINGS[part.size], plane='x', at=0, pad=.1,
                source_html='S15 printed p.58, rail end section only')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'])


def dimensions(code, props, drw):
    part = parse(code)
    u0, u1, v0, v1 = props['bbox']
    return [dict(item=label, tier=1, printed=part.rail[label], drawing=None,
                 ours=actual, tol=.005, note='S15 printed pp.57-59 rail columns')
            for label, actual in [('WR', u1-u0), ('HR', v1-v0)]]


def independent(code, props, build):
    return []  # Simplified raceways prevent mass verification; declared rows live in check.py.


def notes(code, props, drw):
    return [
        'Diagnostic rail end section only; this does not prove block or assembly dimensions.',
        'Printed WR and HR set independent axes; the outline keeps the isotropic mean scale. '
        f"Drawing x/y scale ratio: {drw['scale_x_vs_y']:.5f} (1 means one scale).",
        'The rail raceways are not modelled. Outline mismatch is expected; no drawing match claimed.',
        'The audited EG15 clip gives x/y 1.07576 and half-stroke uncertainty 0.129 mm; '
        'other sizes reuse this schematic with their own printed scales. No back-solving.',
        'Mass GAP: raceway and recirculation voids are not modelled; block plastic caps and seals are excluded.',
    ]
