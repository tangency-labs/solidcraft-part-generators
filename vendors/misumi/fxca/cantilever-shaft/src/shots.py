"""Camera view for the preview: the shaft from the side and a little above."""


def views(part):
    length = part.G + part.N + part.Y + part.F + part.n
    return [("", {"target": [(part.Y + part.F + part.n - part.G - part.N) / 2, 0, 0], "yaw": -0.5, "pitch": 0.45, "distance": 1.7 * length})]
