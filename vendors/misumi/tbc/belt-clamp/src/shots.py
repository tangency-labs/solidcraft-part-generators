"""Camera view for the preview: the fitting from above and to one side."""


def views(part):
    return [("", {"target": [0, 0, part.T], "yaw": -0.7, "pitch": 0.6, "distance": 2.4 * max(part.A, part.B)})]
