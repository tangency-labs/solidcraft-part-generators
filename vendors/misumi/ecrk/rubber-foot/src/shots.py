"""Camera view for the preview: the narrow end with the large hole."""


def views(part):
    return [("", {"target": [part.H / 2, 0, 0], "yaw": -2.4, "pitch": 0.4, "distance": 3 * part.D})]
