"""Camera view for the preview: a three quarter view of the tapped end (the axis is X)."""


def views(part):
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.9, "pitch": 0.45, "distance": 2.6 * max(part.length, 2 * part.d)})]
