"""Rail end-section overlays, one per size; printed labels take precedence over artwork.

tools/proof cuts the first body of the inserted part, which is the rail, so the section is the rail's own end face at x = 0 and
the drawing side is the rail's strokes inside the p.88 assembly end view.
"""
from .catalogue import parse, RAILS, LOOK
URL = 'https://hiwin.com/wp-content/uploads/2026/08/HIWIN-Linear-Guideway-Catalog-1.pdf'
# Printed p.88 is PDF page 91 (zero-based index 90). Local extracts use page 0.
# tools/proof strokes on both view clips identifies the outline stroke as 0.46 pt.
# p.88 draws one end view for MGN7, MGN9 and MGN12 and another for MGN15.
# clip: the whole end view (the picture); rail: the box of the rail's strokes in it (left, top, right, bottom, page points).
_SMALL = dict(clip=[125,336,175,362], rail=[139.3,345.0,161.2,361.0])
_LARGE = dict(clip=[113,433,190,473], rail=[134.1,448.4,169.5,472.2])
DRAWINGS = {
    size: dict(view, url=URL, page=90, stroke_pt=.46,
               size_mm=(RAILS[size]['WR'], RAILS[size]['HR']), origin_mm=(0, RAILS[size]['HR']/2))
    for size, view in [('7',_SMALL), ('9',_SMALL), ('12',_SMALL), ('15',_LARGE)]
}

def drawing(code):
    p = parse(code)
    return dict(DRAWINGS[p.size], plane='x', at=0, pad=.3,
                source_html='HIWIN G99TE24-2410 printed p.88 table (1), end view')

def rail_paths(paths, box):
    """The page paths lying wholly inside the rail box."""
    x0, y0, x1, y1 = box
    return [p for p in paths
            if all(x0 <= q[0] <= x1 and y0 <= q[1] <= y1 for item in p['items'] for q in item[1:])]

def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    paths = rail_paths(dr.page_paths(str(pdf), spec['page']), spec['rail'])
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'], paths=paths)
    # The picture keeps the whole end view; only the rail strokes are compared.
    s, (cx, cy), (u, v) = result['pt_per_mm'], result['centre_pt'], spec['origin_mm']
    left, top, right, bottom = spec['clip']
    result['clip_mm'] = [((left-cx)/s+u, -(bottom-cy)/s+v), ((right-cx)/s+u, -(top-cy)/s+v)]
    return result

def dimensions(code, props, drw):
    p = parse(code)
    x0,x1,y0,y1 = props['bbox']
    return [dict(item=label,tier=1,printed=expected,drawing=None,ours=actual,tol=.005,
                 note='Rail end face at x = 0')
            for label,expected,actual in [('WR',p.rail['WR'],x1-x0),('HR',p.rail['HR'],y1-y0)]]

def independent(code, props, build):
    return []

def notes(code, props, drw):
    part = parse(code)
    block_mass = LOOK[(part.size, part.block_type)]['block_kg']
    rail_mass = part.rail['rail_kgm']
    ratio = drw.get('scale_x_vs_y')
    stroke = drw.get('stroke_mm')
    scale_note = 'GAP: drawing scale and half-stroke uncertainty have not been measured.'
    if ratio is not None and stroke is not None:
        scale_note = (f"Rail strokes of the p.88 end view: horizontal scale from printed WR = {part.rail['WR']:g} mm, "
                      f"vertical scale from printed HR = {part.rail['HR']:g} mm; x/y scale ratio {ratio:.3f}; "
                      f"half-stroke uncertainty {stroke/2:.4f} mm. The overlay retains the average scale, so distortion remains visible.")
    return [scale_note,
            'One end view serves MGN7, MGN9 and MGN12, so it cannot be to scale for all three; MGN15 has its own.',
            'GAP: the overlay is diagnostic. The rail ball grooves, chamfers and bottom notch are drawn and not modeled (no printed dimension); no drawing-match claim.',
            'The block is not in this section; its printed dimensions are spec rows.',
            f'GAP: HIWIN G99TE24-2410 printed p.88 table 2-4-19 (1) publishes {block_mass:g} kg per MGN{part.size}{part.block_type} block and {rail_mass:g} kg/m for the rail. Plastic end caps, seals and steel raceways are omitted; no assembly density is established and no mass comparison is made. Checker volume is diagnostic only.']
