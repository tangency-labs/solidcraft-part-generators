"""Camera view for the preview: the bare end with its set screw holes, and the lining (the axis is X)."""


def views(part):
    return [("", {"target": [part.total / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.6 * max(part.outer, part.total)})]
