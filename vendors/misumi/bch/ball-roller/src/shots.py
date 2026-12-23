"""Camera view for the preview: a roller from the side, the units from above and the side."""


def views(part):
    if part.design.startswith("unit"):
        return [("", {"target": [part.L / 2, 0, 20], "yaw": -0.6, "pitch": 0.6, "distance": 1.4 * part.L})]
    return [("", {"target": [part.top / 2, 0, 0], "yaw": -0.9, "pitch": 0.4, "distance": 2.6 * max(part.top, 40)})]
