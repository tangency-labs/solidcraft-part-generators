"""Camera view for the preview: the screw lies along X with its seat at the origin, seen from the head side."""


def views(part):
    top = part.E + part.collar_h
    reach = max(part.length + top, 1.5 * part.A)
    return [("", {"target": [(part.length - top) / 2, 0, 0], "yaw": 2.4, "pitch": .5, "distance": 2.6 * reach})]
