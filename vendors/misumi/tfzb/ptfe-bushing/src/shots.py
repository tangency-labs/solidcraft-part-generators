"""Camera view for the preview: end and side of the bushing (the axis is X)."""


def views(part):
    size = part.flange_d if part.shoulder else part.outer
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.8 * max(size, part.length)})]
