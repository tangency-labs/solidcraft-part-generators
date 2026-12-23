"""Rail end-section overlays, one per size; printed labels take precedence over artwork.

tools/proof cuts the first body of the inserted part, which is the rail, so the section is the rail's own end face at x = 0 and
the drawing side is the rail's strokes inside the p.88 assembly end view.
"""
import math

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
    if p.series == 'MGW':
        from .proof_mgw import view
        return dict(view(p.size), url=URL, plane='x', at=0, pad=.3,
                    source_html='HIWIN G99TE24-2410 printed p.89 table (2), end view')
    return dict(DRAWINGS[p.size], plane='x', at=0, pad=.3,
                source_html='HIWIN G99TE24-2410 printed p.88 table (1), end view')

def rail_paths(paths, box):
    """The page paths lying wholly inside the rail box."""
    x0, y0, x1, y1 = box
    return [p for p in paths
            if all(x0 <= q[0] <= x1 and y0 <= q[1] <= y1 for item in p['items'] for q in item[1:])]

def outline(code, pdf, spec):
    from runtime.proof import drawing as dr
    paths = dr.page_paths(str(pdf), spec['page'])
    if spec.get('split'):       # p.89 joins rail and block lines in one path: judge each line on its own
        paths = [dict(p, items=[item]) for p in paths for item in p['items']]
    paths = rail_paths(paths, spec['rail'])
    result = dr.outline(pdf, spec['page'], spec['clip'], spec['stroke_pt'],
                        spec['size_mm'], spec['origin_mm'], paths=paths)
    # The picture keeps the whole end view; only the rail strokes are compared.
    s, (cx, cy), (u, v) = result['pt_per_mm'], result['centre_pt'], spec['origin_mm']
    left, top, right, bottom = spec['clip']
    result['clip_mm'] = [((left-cx)/s+u, -(bottom-cy)/s+v), ((right-cx)/s+u, -(top-cy)/s+v)]
    # Calibrate each axis from its printed dimension; retain the original ratio
    # as evidence that this shared illustration is not an isotropic scale drawing.
    ratio = result['scale_x_vs_y']
    ax, ay = (1 + 1/ratio)/2, (1 + ratio)/2
    transform = lambda q: (u + (q[0]-u)*ax, v + (q[1]-v)*ay)
    result['raster_clip_mm'] = result['clip_mm']
    result['raster_transform'] = [ax, 0, 0, ay, u*(1-ax), -v*(1-ay)]
    result['clip_mm'] = [transform(q) for q in result['clip_mm']]
    result['segments'] = [[kind, [transform(q) for q in points]]
                          for kind, points in result['segments']]
    result['all_paths_mm'] = [[op, width, [[kind, [transform(q) for q in points]]
                                            for kind, points in segments]]
                              for op, width, segments in result['all_paths_mm']]
    spec['exclude'] = detail_exclusions(result['segments'], spec['size_mm'],
                                         spec['origin_mm'], result['stroke_mm']/2)
    return result


def detail_exclusions(segments, size, origin, uncertainty):
    """Bound each drawn detail outside the four envelope lines, without fitting it.

    A Bezier lies inside its control polygon, hence inside this bounding circle.
    The full detail stays visible and contributes to the unmasked distance.
    """
    w, h = size
    u, v = origin
    circles = []
    for kind, points in segments:
        on_envelope = any(all(abs(q[axis]-edge) <= uncertainty for q in points)
                          for axis, edge in [(0,u-w/2), (0,u+w/2),
                                             (1,v-h/2), (1,v+h/2)])
        if on_envelope:
            continue
        xs, ys = zip(*points)
        cx, cy = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
        radius = math.hypot(max(xs)-min(xs), max(ys)-min(ys))/2
        circles.append((cx, cy, radius + uncertainty))
    return circles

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
    rail_mass = part.rail['rail_kgm']
    ratio = drw.get('scale_x_vs_y')
    stroke = drw.get('stroke_mm')
    scale_note = 'GAP: drawing scale and half-stroke uncertainty have not been measured.'
    if ratio is not None and stroke is not None:
        page = 89 if part.series == 'MGW' else 88
        scale_note = (f"Rail strokes of the p.{page} end view: horizontal scale from printed WR = {part.rail['WR']:g} mm, "
                      f"vertical scale from printed HR = {part.rail['HR']:g} mm; x/y scale ratio {ratio:.3f}; "
                      f"half-stroke uncertainty {stroke/2:.4f} mm. The overlay calibrates x and y separately from WR and HR; the reported ratio is the original artwork distortion.")
    if part.series == 'MGW':
        from .proof_mgw import notes as notes_mgw
        return notes_mgw(part, scale_note)
    block_mass = LOOK[(part.size, part.block_type)]['block_kg']
    return [scale_note,
            'One end view serves MGN7, MGN9 and MGN12, so it cannot be to scale for all three; MGN15 has its own.',
            'GAP: envelope-only comparison. The catalog draws the rail raceway grooves, chamfers and the bottom end notch but does not dimension them, so they are not modeled; they account for the 0.58 to 1.08 mm ours-to-drawing (reverse) maximum across MGN7 to MGN15 (this page\'s figure is given above). Every source segment outside the half-stroke bands of the four envelope lines is excluded with a circle bounding its control polygon plus half-stroke uncertainty. These details remain visible; the unmasked and reverse distances still include them. No full-profile match is claimed.',
            'The block is not in this section; its printed dimensions are spec rows.',
            f'GAP: HIWIN G99TE24-2410 printed p.88 table 2-4-19 (1) publishes {block_mass:g} kg per MGN{part.size}{part.block_type} block and {rail_mass:g} kg/m for the rail. Plastic end caps, seals and steel raceways are omitted; no assembly density is established and no mass comparison is made. Checker volume is diagnostic only.']
