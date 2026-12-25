"""Camera view for the preview: the tapped end and the side of the pin (the axis is X, the tap at x = 0)."""


def views(part):
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.6 * max(part.outer, part.length)})]
