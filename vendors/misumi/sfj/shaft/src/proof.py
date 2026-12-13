"""One drawing per catalog family, overlaid on the end face for every diameter.

Each family prints one schematic drawing for all sizes. Its side view is not to scale
(the drawn L/D is fixed), so the overlay uses the end view, a circle that carries D.
"""
from .shaft import parse, SIZES, TAP, STEP

BASE = 'https://us.misumi-ec.com/pdf/fa/2019/'
# end: (x0, y0, x1, y1) of the outer end view circle, page points. side: drawn (body length, D).
VIEWS = {
    'straight': ('202', (372.71, 263.34, 399.20, 289.83), .708, None),
    'T': ('204', (319.58, 241.85, 342.23, 264.50), .567, (116.13, 22.65)),
    'C': ('206', (314.63, 268.85, 334.57, 288.78), .567, (102.19, 19.93)),
    'W': ('208', (353.14, 261.71, 374.14, 282.70), .567, (118.17, 20.99)),
    'Z': ('210', (317.19, 280.92, 333.99, 297.72), .567, (94.54, 16.80)),
    'PG': ('248', (325.38, 261.65, 349.32, 285.59), .567, (104.14, 25.14)),
    'PH': ('252', (337.60, 269.21, 362.53, 294.15), .567, (93.51, 26.18)),
}
# Register each published size explicitly. The catalog reuses schematic artwork,
# but each overlay must carry that size's scale, not a family-wide default.
DRAWINGS = {}
for family, (page, box, stroke, side) in VIEWS.items():
    sizes = SIZES if family == 'straight' else {
        key[len(family):]: row for key, row in (STEP if family in ('PG', 'PH') else TAP).items()
        if key.startswith(family)
    }
    for size in sizes:
        DRAWINGS[family + ':' + size] = dict(
            url=f'{BASE}2019_US_{int(page):04d}_001.pdf', page=0,
            clip=[box[0]-1, box[1]-1, box[2]+1, box[3]+1], stroke_pt=stroke,
            size_mm=(float(size), float(size)))



def drawing(code):
    part = parse(code)
    family = part.family or 'straight'
    return dict(DRAWINGS[family + ':' + part.size], plane='x', at=0, pad=.6,
                source_html='MISUMI 2019 US p.' + VIEWS[family][0])


def outline(code, pdf, spec):
    """The outer circle only: the inner circles of the schematic are not drawn to the code's M or P."""
    from runtime.proof import drawing as dr
    from runtime.proof.pdfvec import page_paths, in_clip
    wide = .9 * (spec['clip'][2] - spec['clip'][0] - 2)

    def outer(path):
        xs = [q[0] for item in path['items'] for q in item[1:]]
        return in_clip(path, spec['clip']) and max(xs) - min(xs) >= wide

    paths = [p for p in page_paths(str(pdf), spec['page']) if outer(p)]
    return dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'], spec['size_mm'], paths=paths)


def dimensions(code, props, drw):
    part = parse(code)
    u0, u1, v0, v1 = props['bbox']
    return [dict(item='D (' + axis + ')', tier=1, printed=float(part.size),
                 drawing=None, ours=span, tol=.005,
                 note='Printed diameter checked on both section axes; the end view is scaled to D, '
                      'so the drawing gives no independent size.')
            for axis, span in (('horizontal', u1-u0), ('vertical', v1-v0))]


def independent(code, props, build):
    return []   # No mass or density is printed on these pages.


def side_scale(part):
    """x/y scale ratio of the family's side view against this code, or None where it has no dimension to scale."""
    side = VIEWS[part.family or 'straight'][3]
    if side is None:
        return None
    return (side[0]/part.length) / (side[1]/float(part.size))


def notes(code, props, drw):
    part = parse(code)
    ratio = side_scale(part)
    out = ['The family drawing is one schematic for every size: the overlay is the end view outer circle, scaled to the printed D.',
           ('The side view is not to scale: it is not overlaid.' if ratio is None else
            f'The side view is not to scale (x/y scale ratio {ratio:.2f} against this code; 1.00 would be true to scale): it is not overlaid.'),
           'No mass is printed on these pages; no density or mass check is made.',
           'End chamfers not modeled; only a maximum is printed.',
           'General tolerances reference p.198, outside the supplied pages.']
    if part.flat_at == 0:
        out.append('SC = 0 cuts the wrench flats into the end face, which the plain end view does not show.')
    if part.family:
        out.append('Thread cosmetic on an ISO 261 tap drill bore; pilot depth and drill point are not dimensioned.')
    return out
