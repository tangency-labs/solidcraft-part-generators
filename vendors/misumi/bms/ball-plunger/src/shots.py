"""Camera view for the preview: the socket, slot or nut end and the side of the plunger (the axis is X, the ball points to -x)."""


def views(part):
    return [("", {"target": [part.letters["L"] / 2, 0, 0], "yaw": 0.7, "pitch": 0.45, "distance": 2.6 * part.letters["L"]})]
