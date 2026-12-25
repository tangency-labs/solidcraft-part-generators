"""Camera view for the preview: the upper face from above (the axis is Z)."""


def views(part):
    size = max(part.d, part.t)
    return [("", {"target": [0, 0, part.t / 2], "yaw": 0.7, "pitch": 0.7, "distance": 2.2 * size})]
