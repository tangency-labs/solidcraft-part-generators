"""Camera view for the preview: the foot and the slots from the inside of the corner."""


def views(part):
    s = part.size
    return [("", {"target": [0, s["foot"] / 2, s["height"] / 2], "yaw": 0.75, "pitch": 0.35, "distance": 2.6 * s["height"]})]
