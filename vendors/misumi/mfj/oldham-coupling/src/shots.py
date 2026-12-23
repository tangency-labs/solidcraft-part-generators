"""Camera view for the preview: the coupling lies along X; a quarter view from above the d2 end."""


def views(part):
    return [("", {"target": [part.L / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.8 * max(part.D, part.L)})]
