"""Camera view for the preview: the side of the bolt (the axis is X), tool end at the left, tip at the right."""


def views(part):
    return [("", {"target": [part.length / 2, 0, 0], "yaw": -0.5, "pitch": 0.35, "distance": 2.2 * part.length})]
