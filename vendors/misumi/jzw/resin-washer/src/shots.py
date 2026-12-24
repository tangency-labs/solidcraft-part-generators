"""Camera view for the preview: end and side of the washer (the axis is X)."""


def views(part):
    return [("", {"target": [part.thickness / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.8 * part.outer})]
