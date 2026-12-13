"""Bottom-rail end sections, scaled by two printed dimensions on page 149.

PDF dependencies are lazy: the checker and grammar remain standard-library only.
The source draws one schematic end view for six sizes. Its per-size distortion
is diagnostic; no drawing match or drawn-only dimension is claimed.
"""
from .guideway import parse
from .check import BOTTOM

URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Full catalog: printed page + 3, converted to a zero-based PDF index.
# The local single-page extracts use index 0 for tools/proof strokes only.
DRAWINGS = {
    size: dict(url=URL, page=151, clip=[201, 108, 250, 157], stroke_pt=.5,
               size_mm=(float(row['WR']), float(row['HR'])),
               origin_mm=(0, float(row['HR'])/2))
    for size, row in BOTTOM.items()
}


def drawing(code):
    part = parse(code)
    if part.kind != 'rail' or part.mounting != 'T' or part.options:
        raise ValueError('Drawing overlay currently covers plain bottom-mounted rail end sections only (p.149).')
    return dict(DRAWINGS[str(part.size)], plane='y', at=0, pad=.1,
                source_html='HIWIN G99TE24-2410 (2024), printed p.149, section (5)')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'])
    # runtime.proof.section uses (Z, X) for a Y-normal section. The PDF
    # end view uses (X, Z); swap both vector and raster coordinates.
    def swap(point):
        return (point[1], point[0])
    def segments(items):
        return [[kind, [swap(point) for point in points]] for kind, points in items]
    result['segments'] = segments(result['segments'])
    result['all_paths_mm'] = [[op, width, segments(items)]
                              for op, width, items in result['all_paths_mm']]
    result['raster_clip_mm'] = result['clip_mm']
    result['raster_transform'] = [0, -1, -1, 0, 0, 0]
    result['clip_mm'] = [swap(point) for point in result['clip_mm']]
    return result


def dimensions(code, props, drw):
    part = parse(code)
    spec = BOTTOM[str(part.size)]
    z0, z1, x0, x1 = props['bbox']
    return [dict(item=label, tier=1, printed=float(spec[label]), drawing=None,
                 ours=value, tol=1e-6,
                 note='Printed label wins over schematic end-view proportions; CG149 p.149.')
            for label, value in [('WR', x1-x0), ('HR', z1-z0)]]


def independent(code, props, build):
    # No density is cited. The spec checker emits the mass GAP explicitly.
    return []


def notes(code, props, drw):
    ratio = drw['scale_x_vs_y']
    uncertainty = drw['stroke_mm']/2
    return [
        'End section X/Z at the first rail end compared with the p.149 end view. Hidden mounting-hole lines use a thinner stroke and are excluded.',
        f'Two-axis calibration uses printed WR and HR. Horizontal/vertical scale ratio = {ratio:.6f}. The overlay preserves the mean isotropic scale; it does not stretch the outline to fit.',
        f'Half-stroke uncertainty at that scale = {uncertainty:.6f} mm. No drawn-only value has been back-solved.',
        'One schematic drawing serves six sizes with different proportions. Outline distance is diagnostic; no drawing match is claimed.',
        'Printed rail mass remains a declared GAP: no stated, cited material density is available. No mass pass is claimed.',
    ]
