"""Camera view for the preview: the screw lies along X and is seen from the clamping end."""


def views(part):
    size = max(part.length, 2 * part.M)
    return [("", {"target": [part.length / 2, 0, 0], "yaw": 0.75, "pitch": 0.5, "distance": 3 * size})]
