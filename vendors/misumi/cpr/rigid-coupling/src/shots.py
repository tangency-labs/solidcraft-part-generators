"""Camera view for the preview: from in front and above, so the screws and the slit show (the shaft axis is X)."""


def views(part):
    return [("", {"target": [part.L / 2, 0, 0], "yaw": -0.6, "pitch": 0.55, "distance": 2.8 * max(part.D, part.L)})]
