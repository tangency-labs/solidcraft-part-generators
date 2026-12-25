"""Camera view for the preview: the toothed face and the side of the gear (the axis is X)."""


def views(part):
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.4 * max(part.tip_d, part.length)})]
