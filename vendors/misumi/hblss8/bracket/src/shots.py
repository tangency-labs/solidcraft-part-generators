"""Camera view for the preview: the inside corner of the thin brackets, the two bores of the block, the front of the plate."""


def views(part):
    s = part.size
    if part.design == "thin":
        size = max(s["foot"], s["width"])
        return [("", {"target": [0, s["foot"] / 2, s["upright"] / 2], "yaw": 0.75, "pitch": 0.45, "distance": 3.0 * size})]
    if part.design == "block":
        return [("", {"target": [s["length"] / 2, 0, s["height"] / 2], "yaw": -2.2, "pitch": 0.5, "distance": 3.0 * s["length"]})]
    return [("", {"target": [0, 0, s["thick"] / 2], "yaw": 0.6, "pitch": 0.8, "distance": 2.5 * s["length"]})]
