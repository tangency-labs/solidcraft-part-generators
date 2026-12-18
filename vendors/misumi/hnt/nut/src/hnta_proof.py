"""One outer side-section overlay per series, without hidden thread lines."""
from .hnta import parse

DRAWINGS = {
    '6': dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_2758.pdf',
              page=0, clip=[889, 153, 906, 188], stroke_pt=.693,
              size_mm=(6.3, 11.5), origin_mm=(-3.15, 5.75)),
    '8': dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_2798.pdf',
              page=0, clip=[865, 150, 883, 189], stroke_pt=.567,
              size_mm=(6.5, 14.5), origin_mm=(-3.25, 7.25)),
    '5': dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_2714.pdf',
              page=0, clip=[388, 174, 411, 222], stroke_pt=.71,
              size_mm=(3.2, 8), origin_mm=(-1.6, 4)),
}


def drawing(code, parse=parse):
    p = parse(code)
    return dict(DRAWINGS[p.size], plane='x', at=0, pad=.1,
                source_html='MISUMI 2019 US p.'+p.spec['page'])


def outline(code, pdf, spec, parse=parse):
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


def dimensions(code, props, drw, parse=parse):
    p = parse(code)
    u0, u1, v0, v1 = props['bbox']
    return [dict(item=key, tier=1, printed=float(p.spec[key]), drawing=None,
                 ours=actual, tol=.005, note='Printed label; schematic side artwork conflicts')
            for key, actual in [('width', u1-u0), ('thickness', v1-v0)]]


def independent(code, props, build):
    return []  # Neither mass nor density is published on these pages.


def notes(code, props, drw):
    return ['No independent mass or density is printed.',
            'Printed shoulder and neck dimensions win over reused schematic artwork. Side outline comparison is diagnostic, not a match claim.',
            f"The side artwork is not drawn to one scale: scaled to the printed width, its x/y scale ratio is {drw.get('scale_x_vs_y', 1.0):.2f} "
            '(1.00 would be true to scale). That ratio, not the model, is what moves the outline distance; the outline row is a declared diagnostic gap.',
            'Flanks and rounds measured using two printed scales; half-stroke uncertainty in data/hnta-outline.csv. One HNTA8 tip back-solve: measured 0.296566, used 0.19 within uncertainty 0.118109, to fit adjacent rounds.',
            'Nominal cylindrical thread hole only. Helices, lead-in and coating thickness not modeled. Both rows need review.']
