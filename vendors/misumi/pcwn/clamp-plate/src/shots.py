"""Camera view for the preview: a plate is seen from its counterbored work face, a set from the side with the tool end in view."""


def views(part):
    if part.T:
        width = part.row["A"]
        return [("", {"target": [part.length / 2, width / 2, part.T / 2], "yaw": -0.7, "pitch": 0.8, "distance": 2.4 * max(part.length, width)})]
    return [("", {"target": [part.length / 2, 0, 0], "yaw": 2.4, "pitch": 0.4, "distance": 2.6 * part.length})]
