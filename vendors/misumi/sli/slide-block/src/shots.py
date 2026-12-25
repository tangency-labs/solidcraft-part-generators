"""Camera view for the preview: the front end and the top."""


def views(part):
    return [("", {"target": [part.a / 2, part.l / 2, part.b / 2], "yaw": -0.7, "pitch": 0.5, "distance": 2.6 * max(part.a, part.l)})]
