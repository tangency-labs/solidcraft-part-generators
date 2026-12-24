"""Camera view for the preview: the thick end and the side of the tool (the axis is X)."""


def views(part):
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.6 * part.length})]
