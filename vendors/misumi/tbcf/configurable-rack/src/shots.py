"""Camera view for the preview: the toothed side from above."""


def views(part):
    return [("", {"target": [0, 0, part.T1 / 2], "yaw": -0.6, "pitch": 0.6, "distance": 2 * part.A})]
