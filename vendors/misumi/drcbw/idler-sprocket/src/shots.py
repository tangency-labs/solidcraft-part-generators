"""Camera view for the preview: the hub side."""


def views(part):
    return [("", {"target": [part.L / 2, 0, 0], "yaw": 0.8, "pitch": 0.35, "distance": 2.6 * part.Do})]
