"""Camera views of a lead screw: it lies along X, the left end of p.826 at x = 0."""


def views(part):
    target = [part.length / 2, 0, 0]
    reach = max(part.length, 2 * part.d) * 1.6
    return [("", {"target": target, "yaw": -.7, "pitch": .4, "distance": reach}),
            ("side", {"target": target, "yaw": -1.5708, "pitch": 0, "distance": reach})]
