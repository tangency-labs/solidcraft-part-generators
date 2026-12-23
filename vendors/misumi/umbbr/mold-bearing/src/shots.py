"""Camera view for the preview: side and crown of the mold bearing (the axis is X)."""


def views(part):
    return [("", {"target": [part.width / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.6 * part.outer})]
