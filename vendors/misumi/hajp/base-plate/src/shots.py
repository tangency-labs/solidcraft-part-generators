"""Camera view for the preview: the drawn face of the plate, from the lower right."""


def views(part):
    a, b = part.size["A"], part.size["B"]
    return [("", {"target": [a / 2, b / 2, 0], "yaw": -0.6, "pitch": 0.9, "distance": 2.2 * max(a, b)})]
