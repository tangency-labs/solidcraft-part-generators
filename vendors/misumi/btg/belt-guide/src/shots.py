"""Camera view for the preview: the open side of the channel near the end at x = 0."""


def views(part):
    near = min(part.length, 10 * part.C)
    return [("", {"target": [near / 2, 0, part.D / 2], "yaw": -0.6, "pitch": 0.6, "distance": 1.8 * near})]
