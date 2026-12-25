"""Camera view for the preview: the section at the end x = 0."""


def views(part):
    near = min(part.length, 5 * part.D)
    return [("", {"target": [near / 3, 0, part.D / 2], "yaw": -0.9, "pitch": 0.4, "distance": 2.2 * near})]
