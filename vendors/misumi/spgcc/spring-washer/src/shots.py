"""Camera view for the preview: the hub and the back of the flange."""


def views(part):
    return [("", {"target": [part.L / 2, 0, 0], "yaw": -2.4, "pitch": 0.4, "distance": 2.6 * part.H})]
