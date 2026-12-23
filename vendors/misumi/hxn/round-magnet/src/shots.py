"""Camera view for the preview: the magnet from above and to one side (the axis is Z)."""


def views(part):
    return [("", {"target": [0, 0, part.L / 2], "yaw": -0.6, "pitch": 0.5, "distance": 3.2 * max(part.D, part.L)})]
