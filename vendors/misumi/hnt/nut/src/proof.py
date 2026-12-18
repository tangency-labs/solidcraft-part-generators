"""One outer side-section overlay per series, without hidden thread lines."""
from .nut import parse

DRAWINGS = {
    '6': dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_2756.pdf',
              page=0, clip=[322, 158, 342, 201], stroke_pt=.567,
              size_mm=(6.3, 15), origin_mm=(-3.15, 7.5)),
    '8': dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_2796.pdf',
              page=0, clip=[334, 154, 354, 197], stroke_pt=.567,
              size_mm=(9, 17), origin_mm=(-4.5, 8.5)),
    '5': dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_2710.pdf',
              page=0, clip=[371, 106, 390, 146], stroke_pt=.567,
              size_mm=(4.1, 10), origin_mm=(-2.05, 5)),
}


def drawing(code):
    p = parse(code)
    return dict(DRAWINGS[p.size], plane='x', at=0, pad=.1,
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
    return ['No independent mass or density is printed.',
            'Printed shoulder and neck dimensions win over reused schematic artwork. Side outline comparison is diagnostic, not a match claim.',
            f"The side artwork is not drawn to one scale: scaled to the printed width, its x/y scale ratio is {drw.get('scale_x_vs_y', 1.0):.2f} "
            '(1.00 would be true to scale). That ratio, not the model, is what moves the outline distance; the outline row is a declared diagnostic gap.',
            'Flanks and rounds are drawn-only. Two independent printed scales per side view; uncertainty and source in data/outline.csv. One back-solve: the HNTT6 tip round is 0.25 (measured 0.30 +- 0.10) so it fits beside the crest round on the bevel edge.',
            'Nominal cylindrical thread hole only. Helices, lead-in and coating thickness not modeled. Both rows need review.']


# Route each code to the hooks of its own design; HNTT is the default.

def _hooks(code):
    code = code.upper()
    if 'HNTU' in code:
        from . import hntu_proof as h
    elif 'HNTASN8' in code:
        from . import hntasn_proof as h
    elif code.startswith(('HNST', 'SHNTE', 'HNTE')):
        from . import stopper_proof as h
    elif 'HNTA' in code:
        from . import hnta_proof as h
    else:
        return None
    return h


_hntt_drawing = drawing
def drawing(code):
    h = _hooks(code)
    return h.drawing(code) if h else _hntt_drawing(code)

_hntt_outline = outline
def outline(code, pdf, spec):
    h = _hooks(code)
    return h.outline(code, pdf, spec) if h else _hntt_outline(code, pdf, spec)

_hntt_dimensions = dimensions
def dimensions(code, props, drw):
    h = _hooks(code)
    return h.dimensions(code, props, drw) if h else _hntt_dimensions(code, props, drw)

_hntt_independent = independent
def independent(code, props, build):
    h = _hooks(code)
    return h.independent(code, props, build) if h else _hntt_independent(code, props, build)

_hntt_notes = notes
def notes(code, props, drw):
    h = _hooks(code)
    return h.notes(code, props, drw) if h else _hntt_notes(code, props, drw)
