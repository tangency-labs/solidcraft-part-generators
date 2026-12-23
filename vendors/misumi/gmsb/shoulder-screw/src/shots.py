"""Camera view for the preview: the screw from the head end and a little above (the axis is X)."""


def views(part):
    start, end = -part.E, part.L + part.F
    return [("", {"target": [(start + end) / 2, 0, 0], "yaw": -0.9, "pitch": 0.45, "distance": 2.4 * max(end - start, part.A)})]
