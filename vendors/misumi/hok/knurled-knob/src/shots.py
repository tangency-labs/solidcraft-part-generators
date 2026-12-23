"""Camera view for the preview: the boss end and the rim (the axis is X)."""


def views(part):
    big = part.size["D"] if part.design.endswith("-knob") else int(part.size["key"])
    long = part.size["H"] + part.length
    return [("", {"target": [long / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.8 * max(big, long)})]
