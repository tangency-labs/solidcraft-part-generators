"""Camera view for the preview: the pin from the head side, so that a tapped hole shows."""


def views(part):
    length = part.l + part.b
    return [("", {"target": [length / 2, 0, 0], "yaw": 0.6, "pitch": 0.45, "distance": 2.2 * max(length, part.p)})]
