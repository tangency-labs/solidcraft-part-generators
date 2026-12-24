"""Camera view for the preview: the inside corner of the angle brackets and struts, the bores of the block, the front of the plate."""
from .catalogue import ANGLE


def views(part):
    if part.kind == "angle":
        leg, width = ANGLE[part.shape]["leg"], ANGLE[part.shape]["width"]
        return [("", {"target": [0, leg / 2, leg / 2], "yaw": 0.75, "pitch": 0.45, "distance": 3.0 * max(leg, width)})]
    if part.kind == "block":
        return [("", {"target": [12.5, 0, 10], "yaw": -2.2, "pitch": 0.5, "distance": 75})]
    if part.kind == "strut":
        half = part.length / 2
        return [("", {"target": [0, half, half], "yaw": 0.75, "pitch": 0.45, "distance": 3.0 * part.length})]
    return [("", {"target": [0, 0, 4.5], "yaw": 0.6, "pitch": 0.8, "distance": 200})]
