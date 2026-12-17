"""Drawn-only rail section, independent of dimension checking."""
import csv
from pathlib import Path


def rail_points(width, height):
    """Scale the p.43 size-25 vector measurements to printed WR and HR."""
    with (Path(__file__).parents[1] / 'data/profile.csv').open() as stream:
        return [(float(r['u']) * width / 23, float(r['w']) * height / 22)
                for r in csv.DictReader(stream) if r['outline'] == 'rail']


CLEARANCE = .3  # Drawn, not printed; replaces contacting seal lips.


def channel_points(width, height):
    """Mitered outward offset of the drawn rail polygon, in section coordinates."""
    import math
    points = rail_points(width, height)
    normals = []
    for a, b in zip(points, points[1:]+points[:1]):
        length = math.dist(a, b)
        normals.append(((b[1]-a[1])/length, (a[0]-b[0])/length))
    result = []
    for i, p in enumerate(points):
        a, b = normals[i-1], normals[i]
        divisor = 1 + sum(x*y for x, y in zip(a, b))
        result.append(tuple(p[j]+CLEARANCE*(a[j]+b[j])/divisor for j in (0, 1)))
    return result
