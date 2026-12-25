"""Camera view for the preview: the plate from the side its bushing flange lies on (the axis is X)."""


def views(part):
    return [("", {"target": [part.thickness / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.4 * part.flange})]
