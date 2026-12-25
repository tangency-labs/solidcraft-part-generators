"""Camera view for the preview: the side of the pin, toward the end with the counterbore, the tap or the head (the axis is X)."""


def views(part):
    long = part.length + part.head_b
    return [("", {"target": [long / 2, 0, 0], "yaw": -0.7 if part.shape == "tapped" else 0.7, "pitch": 0.45, "distance": 2.8 * max(part.outer, long)})]
