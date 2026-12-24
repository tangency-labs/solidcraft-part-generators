"""Camera views: from the free end and the lower arm, so that the slit, the counterbores and the mounting holes are seen; and the side view of the page."""


def views(part):
    s = part.spec
    reach, across = s["L"] if part.flanged else s["A"], s["A"] if part.flanged else s["E"]
    target, distance = [0, 0, reach / 2], 3 * max(reach, across, s["B"])
    return [("", {"target": target, "yaw": -1.0, "pitch": .6, "distance": distance}),
            ("side", {"target": target, "yaw": 0, "pitch": 0, "distance": distance})]
