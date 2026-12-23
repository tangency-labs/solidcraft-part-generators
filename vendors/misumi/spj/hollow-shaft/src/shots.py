"""Camera view for the preview: the tapped end and the side of the shaft (the axis is X)."""


def views(part):
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 1.6 * max(part.length, 4 * part.D)})]
