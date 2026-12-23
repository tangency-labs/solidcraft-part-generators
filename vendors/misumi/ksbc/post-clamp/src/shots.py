"""Camera view for the preview: the front face with the screw holes and the right end."""


def views(part):
    target = [(part.a / 2 - part.e), 0, 0]
    return [("", {"target": target, "yaw": 0.6, "pitch": 0.6, "distance": 2.2 * max(part.a, part.b)})]
