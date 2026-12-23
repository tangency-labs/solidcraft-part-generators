"""Camera view for the preview: from the set screw side, a little from above. The shaft is along X on the pillow blocks and along Z on the flanges."""


def views(part):
    size = max(part.length_l, getattr(part, "height_h1", 0))
    if part.design == "pbt-diamond":
        return [("", {"target": [0, 0, 0], "yaw": -0.6, "pitch": 0.9, "distance": 2.6 * size})]
    return [("", {"target": [0, 0, part.height_h], "yaw": 0.7, "pitch": 0.45, "distance": 2.4 * size})]
