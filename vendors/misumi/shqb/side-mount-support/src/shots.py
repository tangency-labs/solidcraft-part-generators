"""Camera views: mostly from the front face (x = T), so that the bore, the slit or gap and the screw holes are seen; and the front view of the page."""


def views(part):
    target = [part.thickness / 2, 0, part.top / 2]
    reach = 3 * max(part.top, part.spec["L"])
    return [("", {"target": target, "yaw": -1.0, "pitch": .4, "distance": reach}),
            ("front", {"target": target, "yaw": -1.5708, "pitch": 0, "distance": reach})]
