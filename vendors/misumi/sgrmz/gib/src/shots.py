"""Camera view for the preview: the counterbored face from above."""


def views(part):
    return [("", {"target": [part.a / 2, part.b / 2, part.t / 2], "yaw": -0.7, "pitch": 0.8, "distance": 2.2 * part.a})]
