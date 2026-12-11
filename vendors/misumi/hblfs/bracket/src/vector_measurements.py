"""Re-measure side-view tab lengths and positions from the supplied PDF vectors.

Uses the two printed leg labels independently, never modelled volume or mass.
Requires the proof tool's pypdf dependency. Does not construct part geometry.
"""
from runtime.proof.pdfvec import page_paths, in_clip
from .proof import DRAWINGS
from .bracket import SIZES


def measure(pdf, size):
    spec = DRAWINGS[size]
    paths = [p for p in page_paths(pdf, spec['page']) if in_clip(p, spec['clip'])
             and abs(p['width']-spec['stroke_pt']) < .002]
    def box(path):
        points = [q for item in path['items'] for q in item[1:]]
        return (min(q[0] for q in points), min(q[1] for q in points),
                max(q[0] for q in points), max(q[1] for q in points))
    boxes = sorted(set(box(p) for p in paths))
    body = max(boxes, key=lambda b: (b[2]-b[0])*(b[3]-b[1]))
    leg = float(SIZES[size]['leg'])
    sx, sy = (body[2]-body[0])/leg, (body[3]-body[1])/leg
    base = [b for b in boxes if b[1] >= body[3]-.002 and b[3] > body[3]+.1]
    upright = [b for b in boxes if b[0] >= body[2]-.002 and b[2] > body[2]+.1]
    return dict(scale_x=sx, scale_y=sy,
                uncertainty_x=spec['stroke_pt']/2/sx,
                uncertainty_y=spec['stroke_pt']/2/sy,
                base_tabs=[dict(start=(body[2]-b[2])/sx, length=(b[2]-b[0])/sx) for b in base],
                upright_tabs=[dict(start=(body[3]-b[3])/sy, length=(b[3]-b[1])/sy) for b in upright])
