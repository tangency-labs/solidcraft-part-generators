"""Camera view for the preview: the shaft from the thread side and a little above."""


def views(part):
    return [("", {"target": [(part.start + part.end) / 2, 0, 0], "yaw": -0.9, "pitch": 0.45, "distance": 1.8 * (part.end - part.start)})]
