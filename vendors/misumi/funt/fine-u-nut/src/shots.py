"""Camera view for the preview: the clamp side and the rim of the nut (the axis is X)."""


def views(part):
    return [("", {"target": [part.height / 2, 0, 0], "yaw": 0.7, "pitch": 0.45, "distance": 2.6 * part.outer})]
