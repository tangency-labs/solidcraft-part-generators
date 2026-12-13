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


# Top views on printed pp.57-59, in PDF points. Each load and mounting
# variant uses its own artwork; the catalog repeats one schematic per size.
BLOCK_VIEWS = {
    ('EGH', 'C', 'A'): (59, [259.3, 222.8, 370.3, 286.8]),
    ('EGH', 'S', 'A'): (59, [424.6, 222.8, 504.5, 286.8]),
    ('EGW', 'C', 'A'): (60, [252.9, 211, 359.5, 304.5]),
    ('EGW', 'S', 'A'): (60, [408.5, 211, 484.3, 304.5]),
    ('EGW', 'C', 'B'): (61, [285.3, 198, 391.8, 292]),
    ('EGW', 'S', 'B'): (61, [440.3, 198, 516.3, 292]),
}
BLOCK_DRAWINGS = {
    (series, size, load, mount): dict(url=URL, page=page, clip=clip, stroke_pt=.5)
    for (series, load, mount), (page, clip) in BLOCK_VIEWS.items()
    for size in ('15', '20', '25', '30', '35')
}


def drawing(code):
    part = parse(code)
    if part.kind == 'block':
        return dict(BLOCK_DRAWINGS[part.series, part.size, part.load, part.mount], plane='z',
                    at=part.block['H'], pad=.1,
                    size_mm=(part.block['W'], part.block['L']), origin_mm=(0, 0),
                    source_html=f'S15 printed p.{BLOCK_VIEWS[part.series, part.load, part.mount][0]-2}, '
                    f'{part.series}-{part.load}{part.mount} top view; schematic diagnostic')
    return dict(DRAWINGS[part.size], plane='x', at=0, pad=.1,
                source_html='S15 printed p.58, rail end section only')


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'])
    if parse(code).kind != 'block':
        return result
    # Catalog top view: W across, L down. Model XY: L across, W up.
    # Rotate the vector paths and raster together, retaining isotropic scale
    # and the measured x/y ratio so schematic distortion stays visible.
    def rotate(point):
        return (point[1], -point[0])
    def segments(items):
        return [[kind, [rotate(point) for point in points]]
                for kind, points in items]
    result['segments'] = segments(result['segments'])
    result['all_paths_mm'] = [[op, width, segments(items)]
                              for op, width, items in result['all_paths_mm']]
    result['raster_clip_mm'] = result['clip_mm']
    result['raster_transform'] = [0, 1, -1, 0, 0, 0]
    result['clip_mm'] = [rotate(point) for point in result['clip_mm']]
    return result


def dimensions(code, props, drw):
    part = parse(code)
    u0, u1, v0, v1 = props['bbox']
    if part.kind == 'block':
        page = 57 if part.series == 'EGH' else 59 if part.mount == 'B' else 58
        table = page-56
        return [dict(item=label, tier=1, printed=part.block[label], drawing=None,
                     ours=actual, tol=.005, note=f'S15 printed p.{page} table ({table}) block columns')
                for label, actual in [('L', u1-u0), ('W', v1-v0)]]
    return [dict(item=label, tier=1, printed=part.rail[label], drawing=None,
                 ours=actual, tol=.005, note='S15 printed p.57 table (1) rail columns')
            for label, actual in [('WR', u1-u0), ('HR', v1-v0)]]


def independent(code, props, build):
    return []  # Simplified raceways prevent mass verification; declared rows live in check.py.


def notes(code, props, drw):
    if parse(code).kind == 'block':
        return [
            'Diagnostic top-view artwork for the ordered load and mounting variant. Printed '
            'W across and L down set two independent scales; their isotropic mean places '
            'the outline, rotated into model XY with the page raster. Schematic artwork is not a '
            'dimensioned profile; outline differences remain expected.',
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
        f"Half-stroke uncertainty at this size: {drw['stroke_mm']/2:.4f} mm. "
        'The catalog schematic is not to scale when its x/y ratio differs from 1; '
        'no back-solving was performed.',
        'Mass GAP: raceway and recirculation voids are not modeled; block plastic caps and seals are excluded.',
    ]
