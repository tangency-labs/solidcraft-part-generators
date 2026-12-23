"""Camera view for the preview: the front of the open hinge, a little from below and from the side."""


def views(part):
    size = max(part.W, part.L)
    return [("", {"target": [0, part.L / 2, part.axis_h / 2], "yaw": -0.5, "pitch": 0.9, "distance": 2.4 * size})]
