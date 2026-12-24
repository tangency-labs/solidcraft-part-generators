"""Camera view for the preview: the section end and the side of the bar (the axis is X)."""


def views(part):
    d = part.size
    return [("", {"target": [part.length / 2, 0, 0 if part.family == "door" else d["height"] / 2], "yaw": -0.7, "pitch": 0.45,
                  "distance": 2.6 * max(d["width"], d["height"], part.length)})]
