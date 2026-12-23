"""Camera view for the preview: the front with the flat and the clamp screw (the axis is Z)."""


def views(part):
    return [("", {"target": [0, 0, part.b / 2], "yaw": -0.7, "pitch": 0.5, "distance": 3 * part.d1})]
