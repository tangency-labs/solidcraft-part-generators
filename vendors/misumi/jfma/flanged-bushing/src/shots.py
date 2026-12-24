"""Camera view for the preview: the free face of the flange with its counterbores, and the sleeve (the axis is X)."""


def views(part):
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.8 * max(part.flange, part.length)})]
