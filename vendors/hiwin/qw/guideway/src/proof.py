"""Diagnostic assembly end-view overlays; imports remain usable without pypdf.

The catalog reuses artwork across sizes. Isotropic scaling preserves distortion;
these overlays are not evidence that an interior section matches an end cap.
"""
from .catalogue import parse

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Clips are page points, top-left origin. Full-document PDF index = printed + 2.
# tools/proof strokes on the supplied single-page PDFs confirmed 0.41 pt
# in all five distinct clips (page 0 locally, indices 131/132 in the full PDF).
DRAWINGS = {
    'QWH17CA': dict(page=131, clip=[217, 162, 291, 188]),
    'QWH21CA': dict(page=131, clip=[216, 348, 294, 379]),
    'QWH27CA': dict(page=131, clip=[206, 566, 295, 606]),
    'QWH35CA': dict(page=131, clip=[206, 566, 295, 606]),
    'QWW17CC': dict(page=132, clip=[197, 262, 278, 287]),
    'QWW21CC': dict(page=132, clip=[164, 507, 278.5, 542]),
    'QWW27CC': dict(page=132, clip=[164, 507, 278.5, 542]),
    'QWW35CC': dict(page=132, clip=[164, 507, 278.5, 542]),
}
for _spec in DRAWINGS.values():
    _spec.update(url=URL, stroke_pt=.41)


def drawing(code):
    part = parse(code)
    if part.kind != 'assembly':
        raise ValueError('pp.129–130 end views show an assembly, not a standalone rail or block')
    if part.special_block or part.special_rail or part.options or part.mounting != 'R':
        raise ValueError('pp.129–130 end views show standard top-mounted assemblies without options')
    spec = part.spec
    return dict(DRAWINGS[part.model], size_mm=(float(spec['W']), float(spec['H'])),
                origin_mm=(0, float(spec['H'])/2), plane='y',
                at=part.block_starts()[0] + .01, pad=.1,
                source_html='HIWIN G99TE24-2410 (2024), printed p.' +
                ('129' if part.model.startswith('QWH') else '130'))


def dimensions(code, props, drw):
    # Only extents independently measured by the section engine are used here.
    # Other labels must come from feature probes, never from this scaled artwork.
    part = parse(code)
    x0, x1, z0, z1 = props['bbox']
    return [dict(item=label, tier=1, printed=float(part.spec[label]),
                 drawing=None, ours=value, tol=.005,
                 note='Printed assembly envelope; diagnostic end-view overlay')
            for label, value in [('W', x1-x0), ('H', z1-z0)]]


def independent(code, props, build):
    return []  # No cited density/composition: mass remains a checker GAP.


def notes(code, props, drw):
    ratio = drw['scale_x_vs_y']
    uncertainty = drw['stroke_mm']/2
    return [
        f'End-view x/y scale ratio: {ratio:.6f}; isotropic scale retained.',
        f'Half-stroke uncertainty at this size: +/-{uncertainty:.6f} mm.',
        'Runtime limitation: the proof build records edges of only the first body, and the section engine '
        'requires edges on the selected plane. These hooks do not establish a combined assembly section. '
        'The Y-plane section axes are (Z, X); the artwork axes are (X, Z). Axis mapping and body '
        'selection must be resolved before these diagnostic overlays can be used as proof.',
        'Printed W and H set the two axis scales; they are not independent drawing checks.',
        'The end view shows end caps, hidden lines and fittings; the section 0.01 mm inside the first '
        'end cap compares the end outline and rail section only. Projected fittings and hidden lines '
        'are not section boundaries. Block and rail sections were read from these views, '
        'so agreement is not an independent confirmation.',
        'H35 uses the 27 artwork and W21 and W27 the 35 artwork, scaled between printed dimensions.',
        'No density or material composition is cited; printed masses remain GAPs, with no pass credit.',
    ]
