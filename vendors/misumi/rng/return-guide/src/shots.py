"""Camera view for the preview: the rounded side with the groove."""


def views(part):
    return [("", {"target": [part.R / 2, 0, part.R / 2], "yaw": 0.8, "pitch": 0.5, "distance": 3 * part.R})]
