"""Camera view for the preview: the open end with the bearing."""


def views(part):
    return [("", {"target": [part.L / 2, 0, 0], "yaw": -2.3, "pitch": 0.35, "distance": 2.6 * part.D})]
