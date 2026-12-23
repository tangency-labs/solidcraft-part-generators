"""Camera view for the preview: the shoulder end with both set screws (the axis is Z, the shoulder is at the top)."""


def views(part):
    return [("", {"target": [0, 0, part.width / 2], "yaw": 0.8, "pitch": 0.6, "distance": 3 * part.d1})]
