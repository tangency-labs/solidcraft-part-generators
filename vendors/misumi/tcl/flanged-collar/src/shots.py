"""Camera view for the preview: the collar from above, its flange down (the axis is Z)."""


def views(part):
    size = max(part.h, part.length)
    return [("", {"target": [0, 0, part.length / 2], "yaw": 0.7, "pitch": 0.5, "distance": 2.2 * size})]
