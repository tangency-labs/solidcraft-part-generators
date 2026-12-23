"""Camera view for the preview: the head and the stud or the tapped end (the axis is X)."""


def views(part):
    size = max(part.D, part.H + part.L)
    yaw = 0.7 if part.tapped else -0.7
    return [("", {"target": [(part.L - part.H) / 2, 0, 0], "yaw": yaw, "pitch": 0.45, "distance": 2.6 * size})]
