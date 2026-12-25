"""Camera view for the preview: the wide side and the upper end face with its holes (A along X, B up along Z)."""


def views(part):
    return [("", {"target": [part.a / 2, 0, part.b / 2], "yaw": -0.6, "pitch": 0.55, "distance": 2.4 * max(part.a, part.b)})]
