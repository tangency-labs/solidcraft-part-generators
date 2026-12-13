"""Diagnostic end-view comparisons, with unmodeled detail declared explicitly."""
from .catalogue import parse, SIZES

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# The catalog reuses one schematic end view for every size in each table.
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


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    from runtime.proof.pdfvec import page_paths
    from .vector_measurements import scales, map_diagnostic
    paths = page_paths(str(pdf), spec['page'])
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'], paths=paths)
    return map_diagnostic(result, scales(paths, spec, *spec['size_mm']))


def dimensions(code, props, drw):
    p = parse(code)
    u0, u1, v0, v1 = props['bbox']
    # Section coordinates on an X plane are global Y/Z. H is measured
    # from the rail-base datum, even when the standalone block has no rail.
    # Subtracting the lower bound would incorrectly report H-H1 as H.
    values = [('W', p.block['W'], u1-u0, 'Printed table width'),
              ('H', p.block['H'], v1, 'Printed top height from rail-base datum')]
    if p.kind == 'block':
        values.append(('H1', p.block['H1'], v0,
                       'Printed block underside height from rail-base datum'))
    # An assembly section includes the rail down to Z=0. Its envelope cannot
    # establish the block underside, so H1 remains in the independent checker.
    return [dict(item=label, tier=1, printed=expected, drawing=None,
                 ours=actual, tol=.005, note=note)
            for label, expected, actual, note in values]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    ratio = drw.get('scale_x_vs_y')
    scale_note = ('GAP: schematic x/y scale ratio has not been measured.' if ratio is None else
                  f'Schematic x/y scale ratio: {ratio:.6f} (1 is undistorted). Separate printed W and H scales normalize vectors and raster for diagnosis; no tuning or back-solve.')
    return [
        'Diagnostic comparison only: front end elevation contains caps, nipples and hidden lines absent from the section. It is not a proved outline match.',
        scale_note,
        (f"Half-stroke reading uncertainty: X ±{drw['uncertainty_x']:.6f} mm; Y ±{drw['uncertainty_y']:.6f} mm. Separate printed W/H scales; diagnostic envelope only."
         if 'uncertainty_x' in drw else 'GAP: half-stroke reading uncertainty unavailable.'),
        'GAP: flange steps, roller tracks and T/T1 end-face detail remain incomplete. Individual drawn-only profile values have not been established; envelope reading uncertainties do not prove those features.',
        'Printed block kg and rail kg/m are in data/supplement.csv. GAP: roller tracks and internal reliefs are omitted, and approximate end envelopes have no material split; mass is not counted as a pass.',
        'Standalone block section has no rail. End-view overlay is diagnostic until a like-for-like exterior face and path selection are proved.',
    ]
