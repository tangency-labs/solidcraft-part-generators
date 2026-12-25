"""Camera view for the preview: along the bar from above, so the neck, the shoulders and the holes show."""


def views(part):
    size = min(part.length, 120)
    return [("", {"target": [size / 3, 0, 0], "yaw": 0.6, "pitch": 0.6, "distance": 1.6 * size})]
