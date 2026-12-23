"""Camera view for the preview: from the nut side and a little above (the axis is X, the mounting face at the bottom)."""


def views(part):
    return [("", {"target": [part.L / 2, 0, (part.H - part.h - part.h) / 2], "yaw": 0.7, "pitch": 0.45,
                  "distance": 2.4 * max(part.B, part.H, part.L + part.face + part.reach)})]
