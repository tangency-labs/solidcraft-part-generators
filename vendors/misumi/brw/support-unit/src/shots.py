"""Camera view for the preview: from the far side of the flange and a little above (the axis is X)."""
from .catalogue import offset


def views(part):
    unit = part.fixed or part.support
    length = part.fixed.T1 + part.fixed.E if part.fixed else unit.L
    y0 = offset(part)
    return [("", {"target": [length / 2, y0 / 2, 0], "yaw": 0.7, "pitch": 0.45, "distance": 2.4 * max(unit.B + y0, length)})]
