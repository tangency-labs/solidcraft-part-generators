"""Camera view for the preview: the side of the pin, its tip a little toward the viewer (the axis is X)."""


def views(part):
    long = part.length + part.tip_l
    return [("", {"target": [long / 2, 0, 0], "yaw": 0.6, "pitch": 0.4, "distance": 2.6 * max(part.pin_d, long)})]
