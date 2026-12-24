"""Camera view for the preview: the end of the cover with its section, and a part of its length (the axis is Z)."""


def views(part):
    size = max(part.printed["width"], part.printed["height"])
    return [("", {"target": [0, -part.printed["height"] / 2, part.length / 2], "yaw": -0.6, "pitch": 0.35, "distance": 2.2 * max(size, part.length)})]
