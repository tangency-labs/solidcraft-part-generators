"""Camera view for the preview: the bearing seat in front."""


def views(part):
    return [("", {"target": [part.L / 2, 0, 0], "yaw": -2.4, "pitch": 0.35, "distance": 3.2 * max(part.L, part.D)})]
