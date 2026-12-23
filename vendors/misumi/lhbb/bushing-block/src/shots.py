"""Camera view for the preview: the mounting face, one end face and the grease fitting side (the bore is X, the mounting face is at z = h)."""


def views(part):
    return [("", {"target": [0, 0, part.h - part.height / 2], "yaw": 0.7, "pitch": 0.6, "distance": 1.9 * max(part.length, part.width)})]
