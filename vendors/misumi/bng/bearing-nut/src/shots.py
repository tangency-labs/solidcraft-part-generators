"""Camera view for the preview: the collar end and the side with the set-screw hole (the axis is X)."""


def views(part):
    size = max(part.corner_d, part.across_corners)
    return [("", {"target": [part.width / 2, 0, 0], "yaw": 0.7, "pitch": 0.6, "distance": 2.8 * size})]
