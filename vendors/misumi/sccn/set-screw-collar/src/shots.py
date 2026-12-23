"""Camera view for the preview: the end with the 30 degree chamfer and both set screw holes (the axis is Z)."""


def views(part):
    return [("", {"target": [0, 0, part.b / 2], "yaw": 0.8, "pitch": 0.5, "distance": 3 * part.d1})]
