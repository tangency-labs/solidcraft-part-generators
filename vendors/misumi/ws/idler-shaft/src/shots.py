"""Camera view for the preview: the whole shaft."""


def views(part):
    return [("", {"target": [part.L / 2, 0, 0], "yaw": -0.7, "pitch": 0.35, "distance": 2 * part.L})]
