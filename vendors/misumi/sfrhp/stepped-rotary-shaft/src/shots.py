"""Camera view for the preview: the stepped end toward the viewer (the axis is X, the step at x = 0)."""


def views(part):
    total = part.step_l + part.length
    return [("", {"target": [total / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.2 * max(3 * part.d, total)})]
