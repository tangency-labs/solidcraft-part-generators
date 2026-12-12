"""One outer side-section overlay per series, without hidden thread lines."""
from .hntu import parse

DRAWINGS = {
    '6': dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_2756.pdf',
              page=0, clip=[870, 444, 901, 490], stroke_pt=.57,
              size_mm=(6.8, 15), origin_mm=(-3.4, 7.5)),
    '8': dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_2796.pdf',
              page=0, clip=[820, 358, 851, 403], stroke_pt=.57,
              size_mm=(9, 17), origin_mm=(-4.5, 8.5)),
}


def drawing(code):
    p = parse(code)
    return dict(DRAWINGS[p.spec["size"]], plane='x', at=0, pad=.1,
                source_html='MISUMI 2019 US p.'+p.spec['page'])


def outline(code, pdf, spec):
    # PDF side axes: thickness rightward and width downward. Section YZ:
    # width rightward, thickness upward. Rotate to compare like with like.
    from runtime.proof import drawing as dr
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'])
    # Rotate (thickness, width) into section (width, thickness), shifting
    # the left thickness datum to Z=0. Keep the PDF's isotropic scale so
    # schematic distortion remains visible in the diagnostic comparison.
    half_t = float(parse(code).spec['thickness'])/2
    half_w = float(parse(code).spec['width'])/2
    def tr(q):
        return (q[1]-half_w, q[0]+2*half_t)
    def segs(items):
        return [[kind, [tr(q) for q in points]] for kind, points in items]
    result['segments'] = segs(result['segments'])
    result['all_paths_mm'] = [[op, width, segs(items)]
                              for op, width, items in result['all_paths_mm']]
    # The page raster is placed in the drawing's own frame and mapped by the
    # same swap: SVG coordinates (X, Y) = (a, -b) go to (b - half_w, -(a + 2 half_t)).
    result['raster_clip_mm'] = result['clip_mm']
    result['raster_transform'] = [0, -1, -1, 0, -half_w, -2*half_t]
    result['clip_mm'] = [tr(q) for q in result['clip_mm']]
    return result


def dimensions(code, props, drw):
    p = parse(code)
    u0, u1, v0, v1 = props['bbox']
    return [dict(item=key, tier=1, printed=float(p.spec[key]), drawing=None,
                 ours=actual, tol=.005, note='Printed label; schematic side artwork conflicts')
            for key, actual in [('width', u1-u0), ('thickness', v1-v0)]]


def independent(code, props, build):
    return []  # Neither mass nor density is published on these pages.


def notes(code, props, drw):
    return ['No printed mass or density; no independent numerical mass check.',
            'Drawn-only flank endpoints have two printed axis scales and half-stroke uncertainty in data/hntu-outline.csv. No back-solve.',
            f"Side artwork x/y scale ratio: {drw.get('scale_x_vs_y', 1):.3f}; printed labels win. Outline is a diagnostic GAP.",
            'Small drawn shoulder detents, ball, spring and internal recess are not modelled. Their dimensions are not printed; no mechanism or retention guarantee.',
            'SHNTU8 material CONFLICT: ordering table says 316 stainless steel (sintering), material table and heading say 304. Neither grade is guaranteed.',
            'Section x=0 is the extrusion end face. Nominal cylindrical thread only. CI validation pending.']
