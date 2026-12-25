"""Camera view for the preview: the grooved face, seen from above and from the end."""


def views(part):
    return [("", {"target": [part.a / 2, part.b / 2, part.t / 2], "yaw": -0.7, "pitch": 0.6, "distance": 2.6 * max(part.a, part.b)})]
