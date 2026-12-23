"""Camera view for the preview: datum face A with the nut holes, the mounting face and one side (the bore is X)."""


def views(part):
    return [("", {"target": [0, 0, part.H - part.B / 2], "yaw": -2.3, "pitch": 0.5, "distance": 2.2 * max(part.A, part.length, part.B)})]
