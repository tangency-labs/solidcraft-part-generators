"""Camera view for the preview: the washer's face, a little from the side."""


def views(part):
    return [("", {"target": [0, 0, part.t / 2], "yaw": -0.5, "pitch": 0.9, "distance": 2.6 * max(part.d, part.t)})]
