"""Camera view for the preview: along the bar from above, so the section and the holes show."""


def views(part):
    size = min(part.length, 3 * max(part.side_a, part.side_b) + 60)
    return [("", {"target": [size / 3, -part.side_a / 2, part.side_b / 2], "yaw": 0.6, "pitch": 0.5, "distance": 1.8 * size})]
