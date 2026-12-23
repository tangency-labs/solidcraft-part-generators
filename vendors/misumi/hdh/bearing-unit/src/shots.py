"""Camera view for the preview: from the set screw side, a little from above (the shaft axis is Z)."""


def views(part):
    size = max(getattr(part, name, 0) for name in ("flange_f", "side_l", "length_l", "height_h1"))
    return [("", {"target": [0, 0, 0], "yaw": -0.6, "pitch": 0.9, "distance": 2.6 * size})]
