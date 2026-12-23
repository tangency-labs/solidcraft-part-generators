"""Camera view for the preview: the inside corner and the profile end of the bracket."""
from .catalogue import THICK, ULTRA


def views(part):
    if part.key in ULTRA:
        leg, width = ULTRA[part.key]["leg"], ULTRA[part.key]["width"]
    else:
        leg, width = THICK[part.key]["up_len"], THICK[part.key]["width"]
    return [("", {"target": [0, leg / 3, leg / 3], "yaw": -0.75, "pitch": 0.45, "distance": 3.0 * max(leg, width)})]
