"""Camera view for the preview: the side that goes into the slot, from one end."""


def views(part):
    s = part.size
    return [("", {"target": [0, 0, s["plate_h"]], "yaw": 0.6, "pitch": 0.6, "distance": 2.4 * s["length"]})]
