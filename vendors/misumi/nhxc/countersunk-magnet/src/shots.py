"""Camera view for the preview: the N face with its countersink, from above and to one side."""


def views(part):
    return [("", {"target": [0, 0, part.T / 2], "yaw": -0.6, "pitch": 0.8, "distance": 3.2 * part.A})]
