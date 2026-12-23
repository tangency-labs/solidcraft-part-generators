"""Camera view for the preview: the free flange face with its holes and flats (the axis is X, the flange face is at x = 0)."""


def views(part):
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -2.4, "pitch": 0.45, "distance": 2.8 * part.flange_d})]
