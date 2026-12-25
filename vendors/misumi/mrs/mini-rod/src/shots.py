"""Camera view for the preview: the left end, with the taper if there is one."""


def views(part):
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -2.4, "pitch": 0.4, "distance": 2.2 * max(part.length, 2 * part.D)})]
