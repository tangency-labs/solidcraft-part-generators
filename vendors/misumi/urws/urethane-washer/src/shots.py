"""Camera view for the preview: one flat face and the rim."""


def views(part):
    return [("", {"target": [part.T / 2, 0, 0], "yaw": -2.4, "pitch": 0.4, "distance": 2.6 * part.D})]
