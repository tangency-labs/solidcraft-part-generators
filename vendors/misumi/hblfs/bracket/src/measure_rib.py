"""Measure the rib thickness from the isometric view of a cited catalog page, without constructing a part.

Usage: python3 -m vendors.misumi.hblfs.bracket.src.measure_rib PDF SIZE

The side view looks along the width, so it cannot show the rib; the isometric view is the only one that does. It is read in
three ways: across the two edges of each rib, along the width axis; from the widths of the two pocket openings, half of what
is left of the printed width; and, as a cross-check only, at the inner heel corner, which also needs the printed plate
thickness. Scales come from printed dimensions, never from the model. Source vectors stay local.
"""
import json
import math
import sys
from runtime.proof.pdfvec import page_paths, in_clip
from .bracket import SIZES
from .proof import ISOMETRIC

# End points in page points (y down) of the drawn lines each reading uses. `width`: two edges that start at the two ends of the
# lower front edge of the base (a tab notch can interrupt that edge). `ribs`: the outer, then the inner edge of the near and of the
# far rib. `openings`: the pocket edge at the end of each plate. `heel`: the lower outer heel corner on the near side. `corner`:
# the vertical inner corner of the pocket, at the far rib.
# `printed`: (dimension, a, b, kind): "edge" = the drawn edge a-b, "up" = the vertical distance between two extension lines, each
# given by its ends, "along" = the distance along a horizontal isometric axis between two vertical extension lines at x = a, b.
VIEW = {
    '6': dict(
        width=(((935.16, 139.54), (949.05, 147.55)), ((949.05, 147.55), (968.52, 136.14))),
        ribs=[(((965.69, 115.59), (949.31, 143.96)), ((963.67, 114.28), (947.29, 142.65))),
              (((951.77, 107.64), (935.39, 136.01)), ((953.87, 108.62), (937.49, 136.99)))],
        openings=[((947.13, 142.70), (937.37, 137.06)), ((953.75, 108.69), (963.51, 114.33))],
        heel=(968.52, 136.14), corner=((953.54, 127.48), (953.54, 109.05)),
        printed=[(20, (935.16, 139.54), (949.05, 147.55), 'edge'), (28, (949.05, 147.55), (968.52, 136.14), 'edge'),
                 (28, ((969.50, 113.08), (992.53, 99.27)), ((969.50, 135.62), (992.53, 121.81)), 'up'),
                 (20, ((969.50, 121.70), (985.11, 112.49)), ((969.50, 135.62), (992.53, 121.81)), 'up'),
                 (12, ((964.18, 129.08), (977.62, 121.26)), ((969.50, 135.62), (992.53, 121.81)), 'up'),
                 (4.5, ((938.83, 149.99), (948.25, 144.85)), ((938.83, 153.36), (948.25, 148.22)), 'up')]),
    '8': dict(
        width=(((904.74, 355.86), (908.55, 358.06)), ((916.69, 362.80), (934.01, 352.85))),
        ribs=[(((930.31, 335.00), (916.62, 358.54)), ((928.48, 333.86), (914.81, 357.45))),
              (((918.58, 328.13), (904.77, 351.85)), ((920.18, 329.23), (906.55, 352.68)))],
        openings=[((914.82, 357.65), (906.34, 352.62)), ((920.12, 329.09), (928.47, 334.03))],
        heel=(934.01, 352.85), corner=((919.98, 344.75), (919.98, 329.70)),
        printed=[(30, (904.74, 355.86), (916.69, 362.80), 'edge'), (43, (934.01, 352.85), (916.69, 362.80), 'edge'),
                 (30, 922.10, 933.95, 'along'), (15, 922.10, 928.03, 'along'), (12, 929.20, 934.01, 'along'),
                 (43, ((934.80, 332.49), (956.22, 320.05)), ((934.80, 352.43), (956.22, 339.98)), 'up'),
                 (30, ((934.80, 336.88), (949.12, 328.55)), ((934.80, 352.43), (956.22, 339.98)), 'up'),
                 (12, ((931.02, 349.13), (942.85, 342.14)), ((934.80, 352.43), (956.22, 339.98)), 'up')]),
}


def _point(p, t):
    """A point of a cubic."""
    return [(1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d for a, b, c, d in zip(*p)]


def across(outer, inner, step, samples=9):
    """How often `step` (one mm along the width) fits between two drawn edges, at points spread over the part both show."""
    found = []
    for i in range(samples):
        k = (len(outer)-1)*(i+.5)/samples
        a = outer[int(k)]; b = outer[int(k)+1]
        q = [u+(k-int(k))*(v-u) for u, v in zip(a, b)]
        for c, d in zip(inner, inner[1:]):
            e, r = (d[0]-c[0], d[1]-c[1]), (c[0]-q[0], c[1]-q[1])
            det = e[0]*step[1]-step[0]*e[1]
            if abs(det) < 1e-12:
                continue
            along = (step[0]*r[1]-step[1]*r[0])/det
            if -1e-9 <= along <= 1+1e-9:
                found.append(abs((e[0]*r[1]-e[1]*r[0])/det))
                break
    return found


def measure(pdf, size):
    view, spec, row = VIEW[size], ISOMETRIC[size], SIZES[size]
    lines = []
    for path in page_paths(str(pdf), spec['page']):
        if path['op'] == 'fill':
            continue
        runs = [path['items']] + ([[i] for i in path['items']] if len(path['items']) < 6 else [])
        for items in runs:
            lines.append([list(q) for n, item in enumerate(items) for q in (
                item[1:] if item[0] == 'l' else [_point(item[1:], j/200) for j in range(201)])])

    def drawn(ends):
        """The drawn line with these ends, in this direction: the coordinates above only name it, the page supplies the numbers
        (the scale checks `edge` and `along` use the coordinates as written, to .01 pt)."""
        a, b = ends
        for line in lines:
            for q in (line, line[::-1]):
                if math.dist(q[0], a) < .02 and math.dist(q[-1], b) < .02:
                    return q
        raise ValueError(f'{size}: no drawn line from {a} to {b}: another edition of the page?')

    width = float(row['width'])
    a, b = (drawn(edge)[0] for edge in view['width'])
    step = [(v-u)/width for u, v in zip(a, b)]
    scale = math.hypot(*step)
    cos = step[0]/scale

    def height(line, x):
        (x0, y0), (x1, y1) = line[0], line[-1]
        return y0+(y1-y0)*(x-x0)/(x1-x0)
    printed = []
    for value, p, q, kind in view['printed']:
        if kind == 'edge':
            points = math.dist(p, q)
        elif kind == 'along':
            points = abs(q-p)/cos
        else:
            x = p[0][0]
            points = height(drawn(q), x)-height(drawn(p), x)
        printed.append(dict(printed=value, kind=kind, pt_per_mm=points/value))
    ribs = [across(drawn(outer), drawn(inner), step) for outer, inner in view['ribs']]
    openings = [(width-math.dist(drawn(o)[0], drawn(o)[-1])/scale)/2 for o in view['openings']]
    # The corner lies at (rib, -plate, plate) and the heel at (width, 0, 0). In an isometric view equal steps out along the base and
    # up look like one step along the width axis, so the drawn distance is width - rib + plate and carries the error of both.
    corner = width+float(row['toe_height'])-math.dist(view['heel'], drawn(view['corner'])[0])/scale
    means = [sum(r)/len(r) for r in ribs]
    return dict(size=size, scale=scale, printed_scales=printed, near_rib=ribs[0], far_rib=ribs[1], rib_means=means,
                from_openings=openings, inner_heel_corner=corner, rib=(sum(means)+sum(openings))/4,
                uncertainty=spec['stroke_pt']/2/scale)


if __name__ == '__main__':
    print(json.dumps(measure(sys.argv[1], sys.argv[2]), indent=2))
