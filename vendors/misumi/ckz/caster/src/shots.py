"""Camera view for the preview: the caster from the front left, a little above."""


def views(part):
    return [("", {"target": [0, 0, -part.height / 2], "yaw": -0.7, "pitch": 0.3, "distance": 2.8 * max(part.height, part.d)})]
