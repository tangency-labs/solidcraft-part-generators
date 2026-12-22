"""Camera view for the preview: the chamfered end face and the slots (the axis is X, the chamfered end is at x = B)."""


def views(part):
    return [("", {"target": [part.thickness / 2, 0, 0], "yaw": 0.7, "pitch": 0.45, "distance": 2.6 * part.outer_d})]
