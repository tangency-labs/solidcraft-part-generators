"""Views of a bearing cover for previews and proofs: from the side of the bearing, where the pilot stands, and from the outer face."""


def views(part):
    v = part.values
    far = 2.8 * v["flange_d"]
    return [("", {"target": [part.overall / 2, 0, 0], "yaw": 0.7, "pitch": 0.45, "distance": far}),
            ("outer-face", {"target": [part.overall / 2, 0, 0], "yaw": -2.4, "pitch": 0.45, "distance": far})]
