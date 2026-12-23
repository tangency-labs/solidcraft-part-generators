"""Views of a sprocket for previews and proofs: it lies along X, the toothed plate at x = 0, the hub, keyway side up, toward +X."""


def views(part):
    target = [part.length / 2, 0, 0]
    reach = 2.4 * max(part.outside_d, part.length)
    return [("", {"target": target, "yaw": 0.8, "pitch": 0.45, "distance": reach}),
            ("plate", {"target": target, "yaw": -0.7, "pitch": 0.45, "distance": reach})]
