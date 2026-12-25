"""Camera view for the preview: the plate above the bushing axis (the axis is X)."""


def views(part):
    middle = part.top - part.side / 2
    return [("", {"target": [part.thickness / 2, 0, middle], "yaw": -0.7, "pitch": 0.35, "distance": 2.8 * part.width})]
