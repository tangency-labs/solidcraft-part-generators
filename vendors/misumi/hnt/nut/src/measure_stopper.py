"""Report the drawn-only values of the stopper designs from a local catalog PDF, no geometry.

python -m vendors.misumi.hnt.nut.src.measure_stopper shnte|hnst SIZE LOCAL_PDF
Prints CSV rows for data/shnte-outline.csv or data/hnst-outline.csv. Each value is read from the vertices of the drawing's outline
stroke; the scale of each axis comes from two printed dimensions of the same view (never from the value being measured) and the
uncertainty is half the stroke width at that scale. Source drawings and vectors stay local.
"""
import math
import sys

# PDF clips in points (top-left origin) and the stroke width of the drawn outline, per size.
SIDE = {'6': dict(clip=[795, 115, 835, 190], stroke=.548), '8': dict(clip=[765, 120, 810, 190], stroke=.567)}
TOP = {'6': dict(clip=[255, 458, 320, 503], stroke=.567), '8': dict(clip=[250, 478, 300, 535], stroke=.578)}
SIDE_LABELS = {'6': dict(shoulder=5.5, thickness=6.3, neck=7.8, frame_width=16.4),
               '8': dict(shoulder=6.0, thickness=9.0, neck=9.8, frame_width=19.4)}
TOP_LABELS = {'6': dict(frame_length=16.5, frame_width=16.4), '8': dict(frame_length=20.0, frame_width=19.4)}


def paths(pdf, clip, stroke):
    from runtime.proof.pdfvec import page_paths, in_clip
    return [p for p in page_paths(pdf, 0) if in_clip(p, clip) and abs(p['width']-stroke) < .002]


def box(p):
    pts = [q for it in p['items'] for q in (it[1], it[-1])]      # end points only: a curve's control points overshoot
    return min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts)


def round_radius(tangent, along_x, along_y):
    """Radius of the round between the back line (along y) and a flank that runs `along_x` by `along_y`, from its tangent length.

    The flank turns away from the back line's extension by atan(along_x / along_y), so the interior angle is pi less that."""
    interior = math.pi-math.atan2(abs(along_x), abs(along_y))
    return tangent*math.tan(interior/2)


def side(size, pdf):
    cfg, lab = SIDE[size], SIDE_LABELS[size]
    ps = {}
    for p in paths(pdf, cfg['clip'], cfg['stroke']):
        ps[box(p)] = p                           # the page draws each outline twice: one entry per distinct box
    boxes = sorted(ps)
    nut = min(boxes, key=lambda b: b[0])
    neck = max(boxes, key=lambda b: b[2])
    frame = max((b for b in boxes if b not in (nut, neck)), key=lambda b: b[3]-b[1])
    back, crest, shoulder, top = nut[0], nut[2], frame[2], neck[2]
    cy = (nut[1]+nut[3])/2
    # Two printed scales per axis, from dimensions other than the values reported.
    sx = [(shoulder-back)/lab['shoulder'], (top-back)/lab['thickness']]
    sy = [(neck[3]-neck[1])/lab['neck'], (frame[3]-frame[1])/lab['frame_width']]
    SX, SY = sum(sx)/2, sum(sy)/2
    s = (SX+SY)/2
    unc = cfg['stroke']/2/s
    items = ps[nut]['items']
    flank = next(it for it in items if it[0] == 'l' and abs(it[1][0]-it[2][0]) > 1 and it[1][1] < cy and it[2][1] < cy)
    (ax, ay), (bx, by) = flank[1], flank[2]
    slope = (by-ay)/(bx-ax)
    corner_y = ay+slope*(back-ax)
    bottom_half = (cy-corner_y)/SY
    crest_z = (crest-back)/SX
    # Back round: tangent length along the back line, interior angle between back line and flank.
    backline = next(it for it in items if it[0] == 'l' and abs(it[1][0]-it[2][0]) < .01 and abs(it[1][0]-back) < .01 and abs(it[1][1]-it[2][1]) > 5)
    end_y = min(backline[1][1], backline[2][1])
    t = (end_y-corner_y)/SY
    back_round = round_radius(t, (bx-ax)/SX, (by-ay)/SY)
    # Tip round: the neck-top corner arc spans t in both axes.
    arc = next(it for it in ps[neck]['items'] if it[0] == 'c')
    tip = max(abs(arc[1][0]-arc[4][0]), abs(arc[1][1]-arc[4][1]))/s
    return dict(scale_x=SX, scale_y=SY, unc=unc, rows=[('bottom_half', bottom_half), ('crest_z', crest_z), ('back_round', back_round), ('tip_round', tip)],
                spread_x=abs(sx[0]-sx[1])/SX, spread_y=abs(sy[0]-sy[1])/SY)


def top(size, pdf):
    cfg, lab = TOP[size], TOP_LABELS[size]
    ps = paths(pdf, cfg['clip'], cfg['stroke'])
    pts = [q for p in ps for it in p['items'] for q in it[1:]]
    x0, x1 = min(q[0] for q in pts), max(q[0] for q in pts)
    # The outer rectangle's straight sides and corner arcs, not the inner lines that overshoot it by a tenth of a point.
    arcs = [it for p in ps for it in p['items'] if it[0] == 'c' and abs(it[1][0]-it[4][0]) > 1.5 and abs(it[1][1]-it[4][1]) > 1.5]
    outer_x0 = min(it[1][0] for it in arcs)
    outer_x1 = max(it[1][0] for it in arcs)
    SX = (outer_x1-outer_x0)/lab['frame_length']
    SY = (max(max(it[1][1], it[4][1]) for it in arcs)-min(min(it[1][1], it[4][1]) for it in arcs))/lab['frame_width']
    s = (SX+SY)/2
    r = max(abs(it[1][0]-it[4][0]) for it in arcs)/s
    return dict(scale_x=SX, scale_y=SY, scale_x_vs_y=SX/SY, unc=cfg['stroke']/2/s, rows=[('corner_round', r)])


if __name__ == '__main__':
    sys.path.insert(0, '.')
    kind, size, pdf = sys.argv[1:4]
    out = side(size, pdf) if kind == 'shnte' else top(size, pdf)
    print(out)
