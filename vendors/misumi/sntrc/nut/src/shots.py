"""Camera view for the preview: from above and to one side."""


def views(part):
    size = max(v for v in part.dims.values())
    return [("", {"target": [0, 0, 0], "yaw": -0.6, "pitch": 0.6, "distance": 3.2 * size})]
