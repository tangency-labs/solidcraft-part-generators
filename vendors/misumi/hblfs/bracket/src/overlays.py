"""Local full-edge projections over catalogue vectors, after a SolidCraft proof build.

Call write_views(build_json, pdf, output_directory, calibration).
Calibration maps each view to (sx, sy, heel_x_pt, heel_y_pt), independently
measured from two printed labels and their extension lines. Outputs contain source vectors
and MUST stay local, never in the repository or a public proof.
"""
import json
import math
from pathlib import Path
from runtime.proof.pdfvec import page_paths, in_clip
from runtime.proof.drawing import bezier
from runtime.proof.section import Edge
from .bracket import catalogue
from .proof import DRAWINGS, ISOMETRIC


def _sub(a, b):
    return [x-y for x, y in zip(a, b)]


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def _sample(edge):
    a, b, m = (edge[k] for k in ('start', 'end', 'mid'))
    if abs(math.dist(a, b)-edge['length']) < 1e-7:
        return [a, b]
    chord = _sub(m, a)
    norm = math.sqrt(_dot(chord, chord))
    e = [x/norm for x in chord]
    other = _sub(b, a)
    v = [x-_dot(other, e)*y for x, y in zip(other, e)]
    length = math.sqrt(_dot(v, v))
    if length < 1e-10:
        # Full circles have coincident ends: the axis supplies the second basis.
        axis = edge.get('axis')
        if axis is None:
            raise ValueError('Full circle needs its reported axis for projection')
        v = [axis[1]*e[2]-axis[2]*e[1], axis[2]*e[0]-axis[0]*e[2], axis[0]*e[1]-axis[1]*e[0]]
        length = math.sqrt(_dot(v, v))
    f = [x/length for x in v]
    flat = lambda p: (_dot(_sub(p, a), e), _dot(_sub(p, a), f))
    arc = Edge((0, 0), flat(b), flat(m))
    return [[a[k]+arc.point(i/96)[0]*e[k]+arc.point(i/96)[1]*f[k] for k in range(3)] for i in range(97)]


def write_views(build_json, pdf, output_directory, calibration):
    build = json.loads(Path(build_json).read_text())
    part = catalogue(build['code'])
    paths = page_paths(pdf, 0)
    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=True)
    # Scales are independently calibrated by the printed horizontal/vertical
    # legs (side) or printed width/leg (isometric), not by fitting model edges.
    for name, table in [('side', DRAWINGS), ('isometric', ISOMETRIC)]:
        drawing = table[part.size]
        sx, sy, ox, oy = calibration[name]
        def project(p):
            x, y, z = p
            if name == 'side':
                return ox+sx*y, oy-sy*z
            return ox+sx*(math.sqrt(3)/2*x+y*math.sqrt(3)/2), oy+sy*(x/2-y/2-z)
        x0, y0, x1, y1 = drawing['clip']
        lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1-x0} {y1-y0}">']
        def poly(points, colour, width):
            pts = ' '.join(f'{x:.5f},{y:.5f}' for x, y in points)
            lines.append(f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="{width}"/>')
        for path in paths:
            if in_clip(path, drawing['clip']) and abs(path['width']-drawing['stroke_pt']) < .002:
                for item in path['items']:
                    points = item[1:]
                    poly(points if item[0] == 'l' else [bezier(points, i/96) for i in range(97)], '#555', path['width'])
        for edge in build['edges']['edges']:
            poly([project(p) for p in _sample(edge)], '#d23', .12)
        lines.append('</svg>')
        (output/f'{part.size}-{name}.svg').write_text('\n'.join(lines)+'\n')
