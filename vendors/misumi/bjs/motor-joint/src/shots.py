"""Camera view for the preview: from the screw side and above."""


def views(part):
    return [("", {"target": [part.B1 / 2, 0, 0], "yaw": -0.8, "pitch": 0.6, "distance": 2.6 * max(part.B1 + part.B2, part.F)})]
