"""Proof hooks of the HNST stoppers and the SHNTE nuts: the top view of the drawing against a horizontal section of the part.

HNST: the top face of the frame (z = thickness). SHNTE: the underside of the stopper (z = crest_z), a ring from the stopper's
outline to the nut's footprint. Both are single planar faces with an outer and an inner loop, so the section is exact."""
from . import hnst, shnte

DRAWINGS = {
    ('hnst', '6'): dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_2756.pdf', page=0, clip=[255, 460, 292, 497], stroke_pt=.567),
    ('hnst', '8'): dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_2796.pdf', page=0, clip=[252, 479, 290, 518], stroke_pt=.578),
    ('shnte', '6'): dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_2756.pdf', page=0, clip=[865, 118, 921, 171], stroke_pt=.548),
    ('shnte', '8'): dict(url='https://us.misumi-ec.com/pdf/fa/2019/2019_US_2796.pdf', page=0, clip=[822, 125, 878, 180], stroke_pt=.567),
}


def _part(code):
    code = code.strip().upper()
    return shnte.parse(code) if code.startswith('SHNTE') else hnst.parse(code)


def _plane(p):
    if p.kind == 'hnst':
        return float(p.spec['thickness']), 0.0
    return shnte.OUTLINE[(p.size, 'crest_z')], float(p.spec['length'])/2


def drawing(code):
    p = _part(code)
    at, cx = _plane(p)
    spec = dict(DRAWINGS[(p.kind, p.size)])
    spec.update(size_mm=(float(p.spec['frame_length']), float(p.spec['frame_width'])), origin_mm=(cx, 0.0))
    return dict(spec, plane='z', at=at, pad=.1, source_html='MISUMI 2019 US p.'+p.spec['page'])


def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'], spec['size_mm'], spec['origin_mm'])


def dimensions(code, props, drw):
    p = _part(code)
    u0, u1, v0, v1 = props['bbox']
    return [dict(item=key, tier=1, printed=float(p.spec[key]), drawing=None, ours=actual, tol=.005,
                 note='Printed label; top view of the drawing compared as a diagnostic')
            for key, actual in [('frame_length', u1-u0), ('frame_width', v1-v0)]]


def independent(code, props, build):
    return []  # Neither mass nor density is published on these pages.


def notes(code, props, drw):
    p = _part(code)
    out = ['No independent mass or density is printed.',
           f"The top view is not drawn to one scale: scaled to the printed frame length, its x/y scale ratio is {drw.get('scale_x_vs_y', 1.0):.2f} "
           '(1.00 would be true to scale). That ratio, not the model, is what moves the outline distance; the outline row is a declared diagnostic gap.']
    if p.kind == 'hnst':
        out += ['Outer corner rounds are drawn-only (data/hnst-outline.csv). The drawing also shows two clip tabs on each long inner wall, a notch on each short one and a bowed side view; none is dimensioned, so none is modelled and the outline distance includes them.',
                'Section: the top face of the frame, z = thickness. Needs review.']
    else:
        out += ['The stopper is drawn from crest_z (drawn-only) up to the printed shoulder; its thickness is not printed. The drawing also shows the thread hole, which is not on the sectioned face (the underside of the stopper), so the outline distance includes it.',
                'Section: the underside of the stopper, z = crest_z: a ring from the stopper outline to the nut footprint. Needs review.']
    return out
