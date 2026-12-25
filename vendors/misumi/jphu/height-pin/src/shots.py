"""Camera view for the preview: the counterbored end and the side of the pin (the axis is X)."""


def views(part):
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.8 * max(part.outer, part.length)})]
