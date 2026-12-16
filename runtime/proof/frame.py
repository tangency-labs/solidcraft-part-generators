"""Bounds of a raster frame after an affine map."""
def bounds(clip, transform):
    (x0, y0), (x1, y1) = clip
    a, b, c, d, e, f = transform
    points = [(a*x-c*y+e, -b*x+d*y-f)
              for x in (x0, x1) for y in (y0, y1)]
    return [(min(q[0] for q in points), min(q[1] for q in points)),
            (max(q[0] for q in points), max(q[1] for q in points))]
