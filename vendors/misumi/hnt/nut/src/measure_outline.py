"""Report named side-view measurements from a local catalogue PDF, no geometry.

python -m vendors.misumi.hnt.nut.src.measure_outline SIZE LOCAL_PDF
Output is diagnostic JSON; source drawings and vectors must remain local.
"""
import json
import math
import sys
from .nut import SIZES


def measure(size, pdf):
    from runtime.proof.pdfvec import page_paths, in_clip, _box
    from .proof import DRAWINGS
    spec = DRAWINGS[size]
    paths = [p for p in page_paths(pdf, 0) if in_clip(p, spec['clip'])
             and abs(p['width']-.567) < .002]
    pts = [q for p in paths for it in p['items'] for q in it[1:]]
    x0, x1 = min(q[0] for q in pts), max(q[0] for q in pts)
    y0, y1 = min(q[1] for q in pts), max(q[1] for q in pts)
    s = SIZES[size]
    sx = (x1-x0)/float(s['thickness'])
    sy = (y1-y0)/float(s['width'])
    lines = [it for p in paths for it in p['items'] if it[0] == 'l']
    # Upper diagonal is the sole long sloping straight edge above the centre.
    cy = (y0+y1)/2
    flank = next(it for it in lines if abs(it[1][0]-it[2][0]) > 5
                 and abs(it[1][1]-it[2][1]) > 5 and max(it[1][1], it[2][1]) < cy)
    a, b = flank[1:]
    slope = (b[1]-a[1])/(b[0]-a[0])
    back_y = a[1]+slope*(x0-a[0])
    apex_x = a[0]+(y0-a[1])/slope
    verticals = [it for it in lines if abs(it[1][0]-it[2][0]) < .002
                 and abs(it[1][1]-it[2][1]) > 5]
    shoulder_x = sorted({round(it[1][0], 3) for it in verticals})[1]
    # Neck extent is the pair of horizontal steps in the single side outline.
    steps = [it for it in lines if abs(it[1][1]-it[2][1]) < .002
             and 1 < abs(it[1][0]-it[2][0]) < 4]
    step_ys = sorted(it[1][1] for it in steps)
    return dict(size=size, scale_x=sx, scale_y=sy,
                uncertainty=.567/(2*min(sx, sy)),
                bottom_half=(cy-back_y)/sy,
                bevel_inset=(shoulder_x-apex_x)/sx,
                drawn_shoulder=(shoulder_x-x0)/sx,
                printed_shoulder=float(s['shoulder']),
                drawn_neck=(step_ys[-1]-step_ys[0])/sy,
                printed_neck=float(s['neck']),
                note='No back-solve. Labels win; independent scales expose schematic distortion.')


if __name__ == '__main__':
    print(json.dumps(measure(sys.argv[1], sys.argv[2]), indent=2))
