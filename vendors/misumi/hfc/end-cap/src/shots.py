"""Camera view for the preview: the pin side of the cap."""


def views(part):
    w, h = part.size["width"], part.size["height"] or 24
    middle = 0 if part.size["shape"] == "l" else h / 2
    return [("", {"target": [0, middle, 2], "yaw": -0.6, "pitch": 0.9, "distance": 2.8 * max(w, h)})]
