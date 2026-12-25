"""Camera view for the preview: the end with the groove (the axis is X)."""


def views(part):
    near = min(part.length, 6 * part.d)
    return [("", {"target": [near / 2, 0, 0], "yaw": 0.7, "pitch": 0.45, "distance": 1.9 * near})]
