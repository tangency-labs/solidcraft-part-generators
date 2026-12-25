"""Camera view for the preview: the narrow side, tilted to show the cone."""


def views(part):
    return [("", {"target": [part.H / 2, 0, 0], "yaw": -0.7, "pitch": 0.4, "distance": 2.6 * part.D})]
