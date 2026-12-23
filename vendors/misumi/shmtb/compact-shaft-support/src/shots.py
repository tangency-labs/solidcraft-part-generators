"""Camera views: mostly from the front face (x = T), so that the bore and the slit are seen from above the top face; and the front view of the page."""


def views(part):
    top = part.height + part.spec["H1_less_H"]
    target = [part.spec["T"] / 2, 0, top / 2]
    reach = 3 * max(top, part.spec["L"])
    return [("", {"target": target, "yaw": -1.0, "pitch": .4, "distance": reach}),
            ("front", {"target": target, "yaw": -1.5708, "pitch": 0, "distance": reach})]
