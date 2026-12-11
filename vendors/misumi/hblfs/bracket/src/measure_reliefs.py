"""Summarise every side and isometric vector view without constructing a part.

Run with the directory containing the supplied us2019_2734/2776.pdf pages.
Coordinates are measurements, not printed dimensions. The side projection
cannot establish the transverse extent of the backside reliefs.
"""
import json
import sys
from pathlib import Path
from runtime.proof.pdfvec import page_paths, in_clip
from .proof import DRAWINGS, ISOMETRIC
from .bracket import SIZES


def bounds(path):
    points = [q for item in path['items'] for q in item[1:]]
    return [min(q[0] for q in points), min(q[1] for q in points),
            max(q[0] for q in points), max(q[1] for q in points)]


def measure(folder, size):
    page = '2734' if size == '6' else '2776'
    paths = page_paths(str(Path(folder) / f'us2019_{page}.pdf'), 0)
    spec = DRAWINGS[size]
    side = [p for p in paths if in_clip(p, spec['clip'])]
    thick = [p for p in side if abs(p['width']-spec['stroke_pt']) < .002]
    body = max(thick, key=lambda p: (bounds(p)[2]-bounds(p)[0])*(bounds(p)[3]-bounds(p)[1]))
    x0, y0, x1, y1 = bounds(body)
    leg = float(SIZES[size]['leg'])
    sx, sy = (x1-x0)/leg, (y1-y0)/leg
    tr = lambda q: [round((q[0]-x1)/sx, 6), round((y1-q[1])/sy, 6)]
    # Include all thinner paths: the report does not mistake bore projections,
    # centrelines or optional taps for a pocket merely because they are thin.
    thin = [p for p in side if p['op'] in ('stroke', 'fillstroke')
            and .2 < p['width'] < .3 and len(p['items']) > 1]
    iso = ISOMETRIC[size]
    isometric = [p for p in paths if in_clip(p, iso['clip']) and abs(p['width']-iso['stroke_pt']) < .002]
    return dict(size=size, source='S1' if size == '6' else 'S3',
                page=f'2019 US p.{int(page)+1}', scale_x=sx, scale_y=sy,
                half_stroke_mm=spec['stroke_pt']/2/min(sx, sy),
                half_hidden_stroke_mm=(.245 if size == '6' else .283)/2/min(sx, sy),
                side_solid_paths=len(thick), isometric_solid_paths=len(isometric),
                profiles=[dict(stroke_pt=p['width'], segments=[
                    [item[0], *[tr(q) for q in item[1:]]] for item in p['items']]) for p in thin],
                transverse_relief_extent=None)


if __name__ == '__main__':
    print(json.dumps([measure(sys.argv[1], size) for size in ('6', '8')], indent=2))
