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
    rows = [dict(item='Flange H '+axis, tier=1,
                 printed=float(part.spec['flange_d']), drawing=None,
                 ours=value, tol=.005,
                 note='Printed envelope; shared schematic is diagnostic only')
            for axis, value in [('Y', u1-u0), ('Z', v1-v0)]]
    # A span alone accepts a flange shifted relative to the shaft bore.
    # Keep the section's signed coordinates, just as the independent spec does.
    half_flange = float(part.spec['flange_d'])/2
    for axis, lower, upper in (('Y', u0, u1), ('Z', v0, v1)):
        for end, printed, actual in (('minimum', -half_flange, lower),
                                      ('maximum', half_flange, upper)):
            rows.append(dict(item='Flange '+axis+' '+end+' from shaft axis',
                             tier=1, printed=printed, drawing=None, ours=actual,
                             tol=.005,
                             note='MISUMI 2019 US p.'+part.spec['page']+
                             '; derived signed H/2 from printed centered envelope'))
    # Only closed circular inner loops are holes. The outer rim and sleeve
    # silhouette must never be mistaken for mounting bores.
    from math import hypot, pi, sqrt, isfinite
    circles = []
    bores = []
    for loop in props.get('loops', [])[1:]:
        if not loop or not all(edge.arc for edge in loop):
            continue
        first = loop[0]
        if not all(hypot(edge.c[0]-first.c[0], edge.c[1]-first.c[1]) < 1e-6
                   and abs(edge.r-first.r) < 1e-6 for edge in loop):
            continue
        # A sweep total alone accepts repeated semicircles and overlapping
        # arcs. Require an oriented, connected loop that traverses once.
        if not all(isfinite(value) for edge in loop
                   for value in (*edge.a, *edge.b, *edge.c, edge.r, edge.sw)):
            continue
        if first.r <= 0 or not all(edge.sw*first.sw > 0 for edge in loop):
            continue
        if not all(hypot(edge.b[0]-following.a[0], edge.b[1]-following.a[1]) < 1e-6
                   for edge, following in zip(loop, loop[1:]+loop[:1])):
            continue
        if abs(abs(sum(edge.sw for edge in loop))-2*pi) > 1e-6:
            continue
        if hypot(*first.c) <= 1e-6:
            bores.append(first)
        elif hypot(*first.c) > .005:
            circles.append(first)
    source = 'MISUMI 2019 US p.'+part.spec['page']
    rows.append(dict(item='Mounting hole count', tier=1, printed=4,
                     drawing=None, ours=len(circles) if 'loops' in props else None, tol=0,
                     note=source+'; printed 4-hole pattern; closed noncentral section loops'))
    nominal = float(part.size.rstrip('M'))
    deviation = float(part.spec['bore_tol'])
    # The proof renderer supports symmetric bands only. Express the printed
    # one-sided H7 interval by its midpoint and half-width, explicitly named.
    # This changes neither printed limit; no value comes from design tables.
    rows.append(dict(item='Bore D H7 (limit midpoint)', tier=1,
                     printed=nominal+deviation/2, drawing=None,
                     ours=2*bores[0].r if len(bores) == 1 else None,
                     tol=deviation/2+1e-6,
                     note=source+f'; printed limits {nominal:g} to {nominal+deviation:g} mm; '
                     'reference is the derived limit midpoint, not a printed nominal; '
                     '1e-6 mm measurement allowance. Closed central section loop only.'))
    for index, (y, z) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1)), 1):
        pitch = float(part.spec['pitch'])
        found = [edge for edge in circles
                 if hypot(edge.c[0]-y*pitch/2, edge.c[1]-z*pitch/2) < .005]
        if part.thick and not part.spec['hole_d']:
            continue  # Undimensioned appearance holes must not become proof dimensions.
        rows.append(dict(item=f'Mounting hole {index} diameter', tier=1,
                         printed=part.mounting_d, drawing=None,
                         ours=2*found[0].r if len(found) == 1 else None,
                         tol=.005, note=source+'; section edge measurement'))
    # Choose each station by direction, independently of the expected pitch.
    # An opposing span can stay correct when the entire hole pattern shifts.
    for index, (axis, sign) in enumerate(((0, 1), (0, -1), (1, 1), (1, -1)), 1):
        other = 1-axis
        candidates = [edge for edge in circles
                      if sign*edge.c[axis] > abs(edge.c[other])]
        center = candidates[0].c if len(candidates) == 1 else None
        for coordinate, label in ((axis, 'radial'), (other, 'centerline')):
            expected = sign*float(part.spec['pitch'])/2 if coordinate == axis else 0
            rows.append(dict(item=f'Mounting hole {index} {label} coordinate',
                             tier=1, printed=expected, drawing=None,
                             ours=center[coordinate] if center else None, tol=.005,
                             note=source+'; derived signed P/2 and printed pattern '
                             'centerline relative to the shaft axis; section circle center'))
    for axis, label in ((0, 'Y'), (1, 'Z')):
        centers = [edge.c[axis] for edge in circles]
        rows.append(dict(item='Mounting pitch P '+label, tier=1,
                         printed=float(part.spec['pitch']), drawing=None,
                         ours=max(centers)-min(centers) if len(centers) == 4 else None,
                         tol=.005, note=source+'; opposing hole centers'))
    if part.square:
        # Opposite straight edges carry K; measure normal distance, not
        # a sampled polygon's diagonal bounding box.
        outer = props.get('loops', [[]])[0]
        for sign, label in ((1, 'Y+Z'), (-1, 'Y-Z')):
            offsets = []
            for edge in outer:
                if edge.arc:
                    continue
                a = (edge.a[0]+sign*edge.a[1])/sqrt(2)
                b = (edge.b[0]+sign*edge.b[1])/sqrt(2)
                if abs(a-b) < 1e-6:
                    offsets.append((a+b)/2)
            rows.append(dict(item='Square flange K '+label, tier=1,
                             printed=float(part.spec['square_width']), drawing=None,
                             ours=max(offsets)-min(offsets) if len(offsets) == 2 else None,
                             tol=.005, note=source+'; opposite straight section edges'))
    return rows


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
