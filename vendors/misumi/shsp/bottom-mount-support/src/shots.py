"""Camera views: mostly from the front face (x = T), so that the bore, the gap or slit and the counterbores are seen; and the front view of the page."""


def views(part):
    top = part.height + part.spec["H1_less_H"]
    target = [part.thickness / 2, 0, top / 2]
    reach = 3 * max(top, part.spec["L"])
    return [("", {"target": target, "yaw": -1.0, "pitch": .4, "distance": reach}),
            ("front", {"target": target, "yaw": -1.5708, "pitch": 0, "distance": reach})]
