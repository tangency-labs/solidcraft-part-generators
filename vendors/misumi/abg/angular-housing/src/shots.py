"""Camera view for the preview: the flange end and the side of the housing (the axis is X)."""


def views(part):
    size = max(part.length, part.size["H"])
    return [("", {"target": [part.length / 2, 0, 0], "yaw": 0.7, "pitch": 0.4, "distance": 2.8 * size})]
