"""Camera view for the preview: from the front left and above."""


def views(part):
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.6, "pitch": 0.5, "distance": 2.4 * part.length})]
