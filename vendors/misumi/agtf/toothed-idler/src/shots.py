"""Camera views for the preview: the idler from its open bearing side (the axis is X)."""


def views(part):
    size = max(part.F, part.W)
    return [("", {"target": [part.W / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 3 * size})]
