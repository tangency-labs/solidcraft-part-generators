"""Camera view for the preview: the front face, seen from above and a little from the side."""


def views(part):
    return [("", {"target": [part.a / 2, part.b / 2, part.t / 2], "yaw": -0.7, "pitch": 0.75, "distance": 2.4 * max(part.a, part.b)})]
