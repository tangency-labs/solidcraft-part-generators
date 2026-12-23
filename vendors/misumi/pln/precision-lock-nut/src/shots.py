"""Camera view for the preview: the raised end face, the slots and the first set-screw hole (the axis is X, the raised face is at x = 0)."""


def views(part):
    return [("", {"target": [part.width / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.6 * part.outer_d})]
