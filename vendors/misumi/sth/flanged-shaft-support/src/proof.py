"""Front-face diagnostic overlays of the catalog's shared round schematic."""
from .support import parse, SIZES, THICK_SIZES, SQUARE_SIZES, THICK_SQUARE_SIZES

# The catalog reuses one schematic for all standard sizes. H is printed in
# both axes; scaling it does not assert that the other circles are to scale.
DRAWINGS = {
    size: dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_0294.pdf',
               page=0, clip=[171, 207, 214, 250], stroke_pt=.570,
               size_mm=(float(row['flange_d']), float(row['flange_d'])))
    for size, row in SIZES.items()
}

THICK_DRAWINGS = {
    size: dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_0296.pdf',
               page=0, clip=[186, 210, 233, 257], stroke_pt=.608,
               size_mm=(float(row['flange_d']), float(row['flange_d'])))
    for size, row in THICK_SIZES.items()
}


SQUARE_DRAWINGS = {
    size: dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_0294.pdf',
               page=0, clip=[251, 207, 303, 250], stroke_pt=.567,
               size_mm=(float(row['flange_d']), float(row['flange_d'])))
    for size, row in SQUARE_SIZES.items()
}


THICK_SQUARE_DRAWINGS = {
    size: dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_0296.pdf',
               page=0, clip=[284, 211, 336, 257], stroke_pt=.566,
               size_mm=(float(row['flange_d']), float(row['flange_d'])))
    for size, row in THICK_SQUARE_SIZES.items()
}


def drawing(code):
    part = parse(code)
    return dict((THICK_SQUARE_DRAWINGS if part.square and part.thick else SQUARE_DRAWINGS if part.square else THICK_DRAWINGS if part.thick else DRAWINGS)[part.size], plane='x', at=0, pad=.1,
                source_html='MISUMI 2019 US p.'+part.spec['page']+', flange front schematic')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'])


def dimensions(code, props, drw):
    part = parse(code)
    u0, u1, v0, v1 = props['bbox']
    return [dict(item='Flange H '+axis, tier=1,
                 printed=float(part.spec['flange_d']), drawing=None,
                 ours=value, tol=.005,
                 note='Printed envelope; shared schematic is diagnostic only')
            for axis, value in [('Y', u1-u0), ('Z', v1-v0)]]


def independent(code, props, build):
    return []  # No printed mass or density on p.294.


def notes(code, props, drw):
    parse(code)
    scale = drw.get('scale_x_vs_y')
    return [
        'Shared front schematic scaled independently in both axes to printed H. '
        f'Observed x/y scale ratio: {scale}. No drawn-only value is back-solved.',
        'Half-stroke uncertainty is half stroke_mm from vector extraction at this size.',
        'DECLARED GAP: outline comparison is diagnostic. Shared schematic circle '
        'ratios do not describe every size; no drawing-match claim is made.',
        'Front face at X=0 excludes the sleeve silhouette. The schematic includes '
        'sleeve and set-screw detail behind that face; these are not section edges.',
        'Long sleeves and tapped mounting reuse the front schematic for envelope '
        'diagnosis only. Axial details require separate side overlays.',
        'Set-screw taps and supplied screws are omitted; thread helices are not modeled. '
        'Independent spec rows retain their runtime GAP status.',
        'No printed mass or density is available; no mass comparison is claimed.',
    ]
