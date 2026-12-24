"""Camera view for the preview: the side with the holes, near the end at x = 0."""


def views(part):
    near = min(part.length, 300)
    return [("", {"target": [near / 2, 0, part.H / 2], "yaw": -0.6, "pitch": 0.4, "distance": 1.1 * near})]
