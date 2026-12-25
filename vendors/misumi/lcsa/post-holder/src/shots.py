"""Camera view for the preview: the bore, the slit and the head side of the clamping screw."""


def views(part):
    s = part.size
    yaw = 2.2 if part.design == "along" else 0.7
    return [("", {"target": [0, 0, s["length"] / 2], "yaw": yaw, "pitch": 0.45, "distance": 3.0 * s["base_a"]})]
