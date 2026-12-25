"""Camera view for the preview: the side of the pin, the shank end a little toward the viewer (the axis is X)."""


def views(part):
    long = part.shank_l + part.length
    return [("", {"target": [long / 2, 0, 0], "yaw": -0.6, "pitch": 0.45, "distance": 2.6 * max(part.outer, long)})]
