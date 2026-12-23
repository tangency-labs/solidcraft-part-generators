"""Camera view for the preview: the front face and the teeth near the datum end."""


def views(part):
    near = min(part.length, 8 * part.height)
    return [("", {"target": [near / 2, 0, part.height / 2], "yaw": -0.6, "pitch": 0.45, "distance": 2.2 * near})]
