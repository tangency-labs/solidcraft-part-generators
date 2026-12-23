"""Camera views: from the flange side, a little from the right, so that the bore, the slit, the counterbore and the R1 edges are seen; and the front view."""


def views(part):
    s = part.spec
    target = [s["L"] / 2, -s["W"] / 2, s["H1"] / 2]
    reach = 3 * max(s["H1"], s["L"])
    return [("", {"target": target, "yaw": -1.0, "pitch": .4, "distance": reach}),
            ("front", {"target": target, "yaw": -1.5708, "pitch": 0, "distance": reach})]
