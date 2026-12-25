"""Views of a plunger for previews and proofs: pin tip at x = 0, body and knob on +X, long side of a flange along Y."""


def views(part):
    v = part.values
    return [("", {"target": [part.overall / 2, 0, 0], "yaw": -0.7, "pitch": 0.45, "distance": 2.8 * max(part.overall, v.get("w", 0))})]
