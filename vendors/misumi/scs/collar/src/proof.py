"""Per-size p.332/p.334/p.337 front-view overlays; PDF dependencies are loaded on demand."""
from .collar import parse
from .catalog import slit_samples, split_samples, counterbored_samples

# The same schematic serves every p.332 size. Scale it separately for each
# printed D1, rather than claiming that the artwork depicts every bore ratio.
DRAWINGS = {
    code: dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_0332.pdf',
               page=0, clip=[352, 131, 414, 193], stroke_pt=.577)
    for code in slit_samples()
}

DRAWINGS.update({
    code: dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_0334.pdf',
               page=0, clip=[349, 126, 403, 180], stroke_pt=.569)
    for code in split_samples()
})


# Two distinct schematics: the third mounting hole is not a two-hole variant
# of the same outline. Each supported code retains its own printed scale.
DRAWINGS.update({
    code: dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_0336.pdf',
               page=0, clip=([905, 165, 957, 219] if 'GT' in code
                             else [750, 165, 803, 219]), stroke_pt=.567)
    for code in counterbored_samples()
})


def _page(part):
    return {'slit': '332', 'split-standard': '334', 'counterbored': '337'}[part.family]


def drawing(code):
    part = parse(code)
    if part.family not in ('slit', 'split-standard', 'counterbored'):
        raise ValueError('Per-size drawing overlays are not implemented for ' + part.family)
    page = _page(part)
    diameter = float(part.spec['D1'])
    return dict(DRAWINGS[part.code], size_mm=(diameter, diameter),
                origin_mm=(0, 0), plane='z', at=0, pad=.35,
                source_html='MISUMI 2019 US p.' + page + ', standard collar front view')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                      spec['size_mm'], spec['origin_mm'])


def dimensions(code, props, drw, build=None):
    part = parse(code)
    page = _page(part)
    # The drawn end face is the inner edge of its end chamfer, so its outline
    # is smaller than D1. D1 is the inserted body's envelope across X.
    body = build['properties']['bodies'][0]['bbox']
    return [dict(item='D1 body envelope (X)', tier=1,
                 printed=float(part.spec['D1']), drawing=None,
                 ours=body['max'][0]-body['min'][0], tol=.1,
                 note='US' + page + ' p.' + page + ': printed D1 +/-0.1 mm. '
                      'Measured on the inserted body, across X, clear of the slit; '
                      'the end-face outline lies inside the end chamfer.')]


def independent(code, props, build):
    return []


def notes(code, props, drw):
    part = parse(code)
    page = _page(part)
    stroke = DRAWINGS[part.code]['stroke_pt']
    scale = drw.get('pt_per_mm')
    uncertainty = stroke / (2 * scale) if scale else None
    ratio = drw.get('scale_x_vs_y')
    return [
        'US' + page + ' p.' + page + ': front view at the existing Z=0 end face; no axis swap.',
        'The common schematic is scaled separately to each size. Both axes use '
        'the printed D1 diameter; these are not two independent printed dimensions. '
        'Independent two-dimension scale calibration remains a declared GAP.',
        'Schematic x/y scale ratio: ' + str(ratio) +
        '. One ratio does not establish that the bore and slit are drawn to scale.',
        'Half-stroke uncertainty in mm at the retained isotropic scale: ' + str(uncertainty) +
        '. No drawn-only dimension is inferred, back-solved, or used to tune geometry.',
        'D=' + part.spec['D'] + ', B=' + part.spec['B'] + ', D1=' + part.spec['D1'] +
        ' mm are printed table values. The common artwork does not independently '
        'verify the bore ratio of every size.',
        'Printed chamfers and nominal clamp-thread cylinders require independent spec checks. '
        'The outline comparison is diagnostic; no drawing-match claim is made.',
        'No mass or density is printed in the cited p.' + page + ' dimensional table; '
        'no mass check or assumed density is introduced.',
    ]
