"""Camera view for the preview: the front face (seen from -Y) a little from above and the right."""


def views(part):
    size = 3.2 * max(part.height + 20, 40)
    return [("", {"target": [0, 0, (part.height) / 2], "yaw": -2.2, "pitch": 0.45, "distance": size})]
