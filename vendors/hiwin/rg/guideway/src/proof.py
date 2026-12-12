"""Diagnostic end-view comparisons, with unmodelled detail declared explicitly."""
from .catalogue import parse, SIZES

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# The catalogue reuses one schematic end view for every size in each table.
# Clips and outline widths checked against the supplied single-page vector PDFs
# using tools/proof strokes; public PDF index = printed page + 2 (zero based).
DRAWINGS = {
    (series, size): dict(url=URL, page=page+2, clip=clip, stroke_pt=.5)
    for series, page, clip in [('RGH', 166, [96, 335, 170, 393]),
                               ('RGW', 168, [105, 340, 201, 387])]
    for size in SIZES
}


def drawing(code):
    p = parse(code)
    if p.kind == 'rail':
        raise ValueError('GAP: isolated rail end view is not printed; side hole section cannot prove an end section')
    # Select the existing front end-envelope face, rather than an interior
    # section through mounting bores. This remains a diagnostic comparison.
    at = -p.block['L']/2
    if p.kind == 'set':
        at += p.rail_length/2 - (p.n_blocks-1)*(p.block['L']+10)/2
    return dict(DRAWINGS[p.series, p.size], size_mm=(p.block['W'], p.block['H']),
                origin_mm=(0, p.block['H']/2), plane='x', at=at, pad=.1,
                source_html='HIWIN 2024 printed p.'+('166' if p.series == 'RGH' else '168'))


def dimensions(code, props, drw):
    p = parse(code)
    u0, u1, v0, v1 = props['bbox']
    return [dict(item='W', tier=1, printed=p.block['W'], drawing=None,
                 ours=u1-u0, tol=.005, note='Printed table width')]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    ratio = drw.get('scale_x_vs_y')
    scale_note = ('GAP: schematic x/y scale ratio has not been measured.' if ratio is None else
                  f'Schematic x/y scale ratio: {ratio:.6f}. Printed W and H set the diagnostic scale; no tuning or back-solve.')
    return [
        'Diagnostic comparison only: front end elevation contains caps, nipples and hidden lines absent from the section. It is not a proved outline match.',
        scale_note,
        'GAP: flange steps, roller tracks and auxiliary labelled geometry remain incomplete. Drawn-only values and half-stroke uncertainty have not been established.',
        'Printed block kg and rail kg/m are in data/supplement.csv. GAP: roller tracks and internal reliefs are omitted, and approximate end envelopes have no material split; mass is not counted as a pass.',
        'Standalone block section has no rail. End-view overlay is diagnostic until a like-for-like exterior face and path selection are proved.',
    ]
