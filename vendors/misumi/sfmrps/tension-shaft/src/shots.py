"""Camera view for the preview: the shaft from one end and a little above."""


def views(part):
    return [("", {"target": [part.total / 2, 0, 0], "yaw": -0.9, "pitch": 0.45, "distance": 1.6 * part.total})]
