"""Camera view for the preview: the side of the part (the axis is X), head at the left, tip at the right."""


def views(part):
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.5, "pitch": 0.35, "distance": 2.4 * (part.length + part.size)})]
