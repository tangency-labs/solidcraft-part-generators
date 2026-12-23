"""Camera view for the preview: the entry end and the side of the bushing (the axis is X, the entry end at the small x)."""


def views(part):
    return [("", {"target": [(part.length - part.T) / 2, 0, 0], "yaw": -0.7, "pitch": 0.45,
                  "distance": 2.6 * max(part.H or part.D, part.length + part.T)})]
