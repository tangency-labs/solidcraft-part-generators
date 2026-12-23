"""Camera view for the preview: the axis is X; a bumper is seen from its counterbore end, a collar from its flange end."""


def views(part):
    bumper = hasattr(part, "counterbore_d")
    length, wide = (part.height, part.outer_d) if bumper else (part.length, part.flange_d)
    return [("", {"target": [length / 2, 0, 0], "yaw": 0.7 if bumper else -0.7, "pitch": 0.45, "distance": 2.6 * max(length, wide)})]
