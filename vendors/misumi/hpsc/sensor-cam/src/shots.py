"""Camera view for the preview: a three quarter view from the hub side."""


def views(part):
    return [("", {"target": [part.t, 0, 0], "yaw": 0.7, "pitch": 0.35, "distance": 2.4 * part.d})]
