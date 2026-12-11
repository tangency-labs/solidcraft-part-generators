"""Report per-segment distances to a saved CI section and drawn intercepts.

Usage: python3 -m vendors.misumi.hblfs.bracket.src.measure_outline PDF BUILD_JSON SIZE
Source vectors stay local. This measures existing geometry; it never builds it.
"""
import json
import math
import sys
from pathlib import Path
from runtime.proof import drawing as dr, section as sec, compare as cp
from .proof import outline, DRAWINGS


def measure(pdf, build, size):
    d = outline('HBLFS'+size, Path(pdf), DRAWINGS[size])
    props = sec.properties(build['edges'], 'x', 0)
    nearest = cp._Segs([sec.polyline(lp, .01) for lp in props['loops']])
    rows = []
    for i, segment in enumerate(d['segments']):
        points = dr.sample([segment])
        distance, point = max((nearest.dist(q), q) for q in points)
        row = dict(segment=i, kind=segment[0], start=segment[1][0],
                   end=segment[1][-1], max_mm=distance, worst_at=point)
        a, b = segment[1][0], segment[1][-1]
        if segment[0] == 'l' and abs(b[0]-a[0]) > 20 and abs(b[1]-a[1]) > 20:
            # Intersect the long diagonal with the two printed outer-leg lines.
            slope = (b[1]-a[1])/(b[0]-a[0])
            leg = DRAWINGS[size]['size_mm'][0]
            base = a[1]+slope*(-leg-a[0])
            upright = -(a[0]+(leg-a[1])/slope)
            row.update(base_intercept=base, upright_intercept=upright,
                       symmetric_intercept=(base+upright)/2,
                       intercept_uncertainty=d['stroke_mm']/2*math.sqrt(2))
        rows.append(row)
    return dict(segments=rows, comparison=cp.outline_distance(d, props))


if __name__ == '__main__':
    print(json.dumps(measure(sys.argv[1], json.loads(Path(sys.argv[2]).read_text()), sys.argv[3]), indent=2))
