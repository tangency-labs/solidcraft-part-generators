"""Camera view for the preview: the shaft from the mount side and a little above."""


def views(part):
    start, end = -part.G - part.L, part.end
    return [("", {"target": [(start + end) / 2, 0, 0], "yaw": -0.9, "pitch": 0.45, "distance": 1.8 * (end - start)})]
