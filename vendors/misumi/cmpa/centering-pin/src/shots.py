"""Camera view for the preview: the head with its outer face, and the shank behind it (the axis is X, the head at x = 0)."""


def views(part):
    long = part.shank_l + part.head_b
    return [("", {"target": [-long / 2, 0, 0], "yaw": 0.7, "pitch": 0.45, "distance": 2.8 * max(part.head_d, long)})]
