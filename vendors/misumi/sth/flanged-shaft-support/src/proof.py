"""Front-face diagnostic overlays of the catalog's shared round schematic."""
from .support import parse, SIZES, THICK_SIZES, SQUARE_SIZES, THICK_SQUARE_SIZES, read

# Shared artwork is calibrated against two different printed dimensions:
# horizontal flange H and vertical mounting pitch P. Never force equal scales.
CALIBRATION = {row["key"]: row for row in read("front-calibration")}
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
    family = ('thick_square' if part.thick else 'square') if part.square else ('thick_round' if part.thick else 'round')
    return dict((THICK_SQUARE_DRAWINGS if part.square and part.thick else SQUARE_DRAWINGS if part.square else THICK_DRAWINGS if part.thick else DRAWINGS)[part.size], plane='x', at=0, pad=.1,
                calibration=calibration(part, family),
                source_html='MISUMI 2019 US p.'+part.spec['page']+', flange front schematic')


def calibration(part, family):
    """Independent axis scales from vector H span and opposing hole centers P.

    One half stroke at each endpoint gives one stroke of uncertainty in a
    span. The source schematics are shared, so their scale ratio varies by size.
    These measurements calibrate proof artwork only, never design dimensions.
    """
    row = CALIBRATION[family]
    sx = float(row['width_pt']) / float(part.spec['flange_d'])
    sy = float(row['pitch_y_pt']) / float(part.spec['pitch'])
    return dict(scale_x=sx, scale_y=sy, ratio=sx/sy,
                height_mm=float(row['height_pt'])/sy)


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    # drawing.outline uses the mean of the axis scales, preserving distortion.
    # The second size is a calibration span, not a claimed flange dimension.
    size = (spec['size_mm'][0], spec['calibration']['height_mm'])
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'], size)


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
    spec = drawing(code)
    cal = spec['calibration']
    scale = cal['ratio']
    half_stroke = spec['stroke_pt']/(cal['scale_x']+cal['scale_y'])
    return [
        'Shared front schematic: horizontal scale from printed H; vertical scale from '
        'printed P and opposing mounting-hole centers. '
        f'X/Y scale ratio: {scale:.6f}; scales {cal["scale_x"]:.6f}, '
        f'{cal["scale_y"]:.6f} pt/mm. No back-solving or anisotropic correction.',
        f'Half-stroke uncertainty at the mean scale: {half_stroke:.6f} mm. '
        'Unequal scales report schematic distortion; the model follows printed dimensions.',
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
