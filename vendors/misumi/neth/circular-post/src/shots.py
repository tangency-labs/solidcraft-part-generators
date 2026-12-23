"""Camera view for the preview: a three quarter view from the far end (the axis is X)."""


def views(part):
    low, high = -part.f, part.length + part.tip
    return [("", {"target": [(low + high) / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.2 * max(high - low, 2 * part.d)})]
