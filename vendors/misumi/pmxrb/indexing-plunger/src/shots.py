"""Views of a plunger for previews and proofs: pin tip at x = 0, body on +X, lever to +Y or knob to +Z."""


def views(part):
    v = part.values
    reach = {"lever": "d", "fine": "d", "switch": "a"}.get(part.family)
    side = v[reach] / 2 if reach else 0
    return [("", {"target": [part.overall / 2, side, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.8 * max(part.overall, 2 * side)})]
