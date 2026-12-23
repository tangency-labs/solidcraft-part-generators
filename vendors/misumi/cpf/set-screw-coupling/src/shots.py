"""Camera view for the preview: the coupling from the side, a little above and in front, so the set screws show (the shaft axis is X)."""


def views(part):
    return [("", {"target": [part.L / 2, 0, 0], "yaw": -0.6, "pitch": 0.45, "distance": 2.6 * max(part.D, part.L)})]
