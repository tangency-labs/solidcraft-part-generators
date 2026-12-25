"""Camera view for the preview: the base from above, with the wide side of the tube."""


def views(part):
    s = part.size
    return [("", {"target": [0, 0, s["total_h"] / 3], "yaw": 0.6, "pitch": 0.45, "distance": 2.8 * s["base_a"]})]
