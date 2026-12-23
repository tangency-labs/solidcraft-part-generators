"""Camera view for the preview: the pin from the side, a little above."""


def views(part):
    length = part.l + part.b + part.p / 2
    return [("", {"target": [length / 2, 0, 0], "yaw": -0.6, "pitch": 0.45, "distance": 2.2 * max(length, part.d)})]
